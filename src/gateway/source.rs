use super::principal::Principal;
mod dataset_json;
mod rows;
mod sas;
#[cfg(test)]
pub(super) use rows::SCANS;

use super::schema::{self, Attribute, Availability, Field, Schema};
use super::{Error, Result, config::config_file};
use sas_xport::sas::xport::{XportFileVersion, XportReader};
use sas7bdat::{Dataset, LogicalType};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::File,
    io::{self, Seek},
    path::{Path, PathBuf},
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Workspace {
    sources: BTreeMap<String, Binding>,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Binding {
    path: PathBuf,
    format: Format,
    profile: Profile,
    #[serde(default)]
    catalog: Option<PathBuf>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    codelists: BTreeMap<String, Codelist>,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Codelist {
    source: String,
    id: String,
    version: String,
    terms: Vec<Term>,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Term {
    code: String,
    meaning: String,
}

impl Codelist {
    pub fn version(&self) -> &str {
        &self.version
    }
    pub fn codes(&self) -> BTreeSet<&str> {
        self.terms.iter().map(|t| t.code.as_str()).collect()
    }
    pub fn contains(&self, code: &str) -> bool {
        self.terms.iter().any(|term| term.code == code)
    }

    pub fn is_version(&self, version: &str) -> bool {
        self.version == version
    }

    fn valid(&self) -> bool {
        let mut codes = BTreeSet::new();
        [&self.source, &self.id, &self.version]
            .into_iter()
            .all(|value| !value.trim().is_empty())
            && !self.terms.is_empty()
            && self.terms.iter().all(|term| {
                !term.code.trim().is_empty()
                    && !term.meaning.trim().is_empty()
                    && codes.insert(&term.code)
            })
    }
}

#[derive(Clone, Copy, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub(super) enum Format {
    Sas7bdat,
    XptV5,
    XptV8,
    Csv,
    DatasetJson,
    Parquet,
    Rds,
}

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
enum Profile {
    Generic,
    SdtmTa,
    SdtmDm,
}

#[derive(Clone, Serialize, Deserialize)]
pub(super) struct Source {
    pub binding: Binding,
    pub content: String,
    pub columns: Vec<String>,
}

#[derive(Clone, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Policy {
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub visible: bool,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub dataset_label_availability: bool,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub attributes: BTreeMap<String, BTreeSet<Attribute>>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    pub codelists: BTreeMap<String, String>,
    pub metadata: BTreeSet<String>,
    pub compute: BTreeSet<String>,
    pub expose: BTreeSet<String>,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub expose_cardinality: bool,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub stage_rows: bool,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub audit_decision: bool,
}

impl Policy {
    pub fn releases(&self, column: &str, list: &Codelist) -> bool {
        self.metadata.contains(column)
            && self
                .codelists
                .get(column)
                .is_some_and(|version| list.is_version(version))
    }

    pub fn proposed(workspace: &Path, uid: Principal, id: &str) -> Result<Self> {
        let mut dir = workspace.join("policies");
        super::config::owned(&dir, uid, true)?;
        if let Some((prefix, _)) = id.rsplit_once('/') {
            for component in prefix.split('/') {
                dir.push(component);
                super::config::owned(&dir, uid, true)?;
            }
        }
        let name = id.rsplit('/').next().ok_or(Error::Invalid)?;
        config_file(&dir.join(format!("{name}.toml")), uid)
    }

    pub fn defaults(source: &Source) -> Self {
        let mut policy = Self::default();
        if matches!(source.binding.profile, Profile::SdtmTa | Profile::SdtmDm) {
            policy.metadata = source
                .columns
                .iter()
                .filter(|name| matches!(name.as_str(), "DOMAIN" | "ARMCD" | "ARM"))
                .cloned()
                .collect();
        }
        policy
    }
    pub fn validate(&self, source: &Source) -> Result<()> {
        if self
            .metadata
            .iter()
            .chain(&self.compute)
            .chain(&self.expose)
            .any(|s| !source.columns.contains(s))
            || self
                .attributes
                .keys()
                .any(|name| !self.metadata.contains(name))
            || self.codelists.iter().any(|(name, version)| {
                !self.metadata.contains(name)
                    || source
                        .binding
                        .codelist(name)
                        .is_none_or(|list| !list.is_version(version))
            })
            || self.expose.iter().any(|s| {
                !matches!(source.binding.profile, Profile::SdtmTa)
                    || !matches!(s.as_str(), "ARMCD" | "ARM")
            })
        {
            return Err(Error::Denied);
        }
        Ok(())
    }
}

fn open_source(path: &Path) -> Result<File> {
    if !path.is_absolute() || !std::fs::metadata(path)?.is_file() {
        return Err(Error::Denied);
    }
    Ok(File::open(path)?)
}

fn fingerprint(file: &mut File) -> Result<String> {
    file.rewind()?;
    let mut digest = Sha256::new();
    io::copy(file, &mut digest)?;
    file.rewind()?;
    Ok(format!("{:x}", digest.finalize()))
}

#[cfg(any(target_os = "linux", target_os = "macos"))]
fn descriptor(file: &File) -> Result<PathBuf> {
    use std::os::{fd::AsRawFd, unix::fs::MetadataExt};

    #[cfg(target_os = "linux")]
    const DESCRIPTORS: &str = "/proc/self/fd";
    #[cfg(target_os = "macos")]
    const DESCRIPTORS: &str = "/dev/fd";

    let path = Path::new(DESCRIPTORS).join(file.as_raw_fd().to_string());
    let expected = file.metadata().map_err(|_| Error::Denied)?;
    let opened = File::open(&path)
        .and_then(|f| f.metadata())
        .map_err(|_| Error::Denied)?;
    if !expected.is_file() || expected.dev() != opened.dev() || expected.ino() != opened.ino() {
        return Err(Error::Denied);
    }
    Ok(path)
}

#[cfg(not(any(target_os = "linux", target_os = "macos")))]
fn descriptor(_file: &File) -> Result<PathBuf> {
    Err(Error::Denied)
}

struct Inspected {
    member: Option<String>,
    schema: Schema,
    columns: Vec<String>,
    r_object: Option<rds2rust::RObject>,
    sas: Option<Dataset>,
    json_rows: Option<dataset_json::Rows>,
}

impl Source {
    pub fn input_bytes(&self) -> Result<u64> {
        let mut total = std::fs::metadata(&self.binding.path)?.len();
        if let Some(c) = &self.binding.catalog {
            total = total
                .checked_add(std::fs::metadata(c)?.len())
                .ok_or(Error::Denied)?;
        }
        Ok(total)
    }
    pub fn current_schema(&self) -> Result<Schema> {
        let (_, inspected) = self
            .binding
            .with_inputs(Some(&self.content), |file, catalog, fingerprint| {
                self.binding.read_schema(file, catalog, fingerprint)
            })
            .map_err(|_| Error::Denied)?;
        if inspected.columns != self.columns {
            return Err(Error::Denied);
        }
        Ok(inspected.schema)
    }

    pub fn verify(&self) -> Result<()> {
        self.binding
            .with_inputs(Some(&self.content), |_, _, _| Ok(()))?;
        Ok(())
    }
}

impl Binding {
    pub fn managed(
        path: PathBuf,
        format: Format,
        catalog: Option<PathBuf>,
        codelists: BTreeMap<String, Codelist>,
    ) -> Self {
        Self {
            path,
            format,
            catalog,
            profile: Profile::Generic,
            codelists,
        }
    }
    pub fn inspect_member(self, id: &str) -> Result<(Source, Schema)> {
        self.checked_schema(Some(id))
    }
    pub fn proposed(workspace: &Path, uid: Principal, id: &str) -> Result<Self> {
        let mut cfg: Workspace = config_file(&workspace.join("workspace.toml"), uid)?;
        cfg.sources.remove(id).ok_or(Error::Denied)
    }

    pub fn codelist(&self, column: &str) -> Option<&Codelist> {
        self.codelists.get(column)
    }

    pub fn inspect(self) -> Result<Source> {
        self.inspect_schema().map(|(source, _)| source)
    }

    pub fn inspect_schema(self) -> Result<(Source, Schema)> {
        self.checked_schema(None)
    }

    fn checked_schema(self, member: Option<&str>) -> Result<(Source, Schema)> {
        enrollment_stage!("input");
        let (content, inspected) = self.with_inputs(None, |file, catalog, fingerprint| {
            self.read_schema(file, catalog, fingerprint)
        })?;
        enrollment_stage!("schema");
        if let (Some(expected), Some(actual)) = (member, inspected.member.as_deref())
            && !expected.eq_ignore_ascii_case(actual.trim_end())
        {
            return Err(Error::Denied);
        }
        if self
            .codelists
            .iter()
            .any(|(column, list)| !inspected.columns.contains(column) || !list.valid())
        {
            return Err(Error::Denied);
        }
        Ok((
            Source {
                binding: self,
                content,
                columns: inspected.columns,
            },
            inspected.schema,
        ))
    }

    fn with_inputs<T>(
        &self,
        expected: Option<&str>,
        operation: impl FnOnce(&mut File, Option<&File>, &str) -> Result<T>,
    ) -> Result<(String, T)> {
        let mut file = open_source(&self.path)?;
        let mut catalog = self.catalog.as_deref().map(open_source).transpose()?;
        if catalog.is_some() && self.format != Format::Sas7bdat {
            return Err(Error::Denied);
        }
        let before = fingerprint(&mut file)?;
        let cat_before = catalog.as_mut().map(fingerprint).transpose()?;
        let content = match &cat_before {
            None => before.clone(),
            Some(c) => super::audit::hash(format!("source:{before}\ncatalog:{c}").as_bytes()),
        };
        if expected.is_some_and(|expected| expected != content) {
            return Err(Error::Denied);
        }
        let result = operation(&mut file, catalog.as_ref(), &before)?;
        if before != fingerprint(&mut file)?
            || cat_before != catalog.as_mut().map(fingerprint).transpose()?
        {
            return Err(Error::Denied);
        }
        Ok((content, result))
    }

    fn read_schema(
        &self,
        file: &mut File,
        catalog: Option<&File>,
        fingerprint: &str,
    ) -> Result<Inspected> {
        let mut sas = None;
        enrollment_stage!("schema");
        let mut r_object = None;
        let mut json_rows = None;
        let (schema, member) = match self.format {
            Format::Sas7bdat => {
                let mut table = sas::open(file, fingerprint)?;
                // Keep the raw view. Catalog labels apply only to the inspected metadata.
                sas = Some(table.clone());
                enrollment_stage!("schema");
                if let Some(c) = catalog {
                    table
                        .attach_catalog(descriptor(c)?)
                        .map_err(|_| Error::Denied)?;
                }
                let fields = table
                    .columns()
                    .iter()
                    .map(|column| {
                        let kind = match column.logical_type {
                            LogicalType::Integer => "integer",
                            LogicalType::Float => "number",
                            LogicalType::String => "string",
                            LogicalType::Date => "date",
                            LogicalType::DateTime => "datetime",
                            LogicalType::Time => "time",
                            LogicalType::Bytes => "binary",
                        };
                        let physical = if column.logical_type.is_numeric() {
                            "numeric"
                        } else {
                            "character"
                        };
                        let mut field = Field::new(&column.name, kind, physical, "sas7bdat");
                        field.label = column.label.clone();
                        field.format = column.format_spec();
                        field
                    })
                    .collect();
                (
                    Schema {
                        fields,
                        label_status: Availability::known(table.metadata().file_label.as_deref()),
                    },
                    table.metadata().table_name.clone(),
                )
            }
            Format::XptV5 | Format::XptV8 => {
                let reader =
                    XportReader::from_file(file.try_clone()?).map_err(|_| Error::Denied)?;
                let expected = if self.format == Format::XptV5 {
                    XportFileVersion::V5
                } else {
                    XportFileVersion::V8
                };
                if reader.metadata().file_version() != expected {
                    return Err(Error::Denied);
                }
                let table = reader
                    .next_dataset()
                    .map_err(|_| Error::Denied)?
                    .ok_or(Error::Denied)?;
                let fields = table
                    .schema()
                    .variables()
                    .iter()
                    .map(|var| {
                        let character =
                            var.value_type() == sas_xport::sas::SasVariableType::Character;
                        let kind = if character {
                            "string"
                        } else {
                            match var.full_format() {
                                "DATE" => "date",
                                "DATETIME" => "datetime",
                                "TIME" => "time",
                                _ => "number",
                            }
                        };
                        let provenance = if self.format == Format::XptV5 {
                            "xpt_v5"
                        } else {
                            "xpt_v8"
                        };
                        let mut field = Field::new(
                            var.full_name(),
                            kind,
                            if character { "character" } else { "numeric" },
                            provenance,
                        );
                        field.label = Some(var.full_label())
                            .filter(|s| !s.is_empty())
                            .map(str::to_owned);
                        let mut format = var.full_format().to_owned();
                        if var.format_length() != 0 {
                            format.push_str(&format!("{}.", var.format_length()));
                            if var.format_precision() != 0 {
                                format.push_str(&var.format_precision().to_string());
                            }
                        }
                        field.format = Some(format).filter(|s| !s.is_empty());
                        field
                    })
                    .collect();
                (
                    Schema {
                        fields,
                        label_status: Availability::known(Some(table.schema().dataset_label())),
                    },
                    Some(table.schema().dataset_name().to_owned()),
                )
            }
            Format::DatasetJson => {
                let (schema, name, rows) = dataset_json::read(file)?;
                json_rows = Some(rows);
                (schema, Some(name))
            }
            Format::Csv => {
                let mut csv = csv::Reader::from_reader(file.try_clone()?);
                let fields = csv
                    .headers()
                    .map_err(|_| Error::Denied)?
                    .iter()
                    .map(|s| Field::new(s, "string", "text", "csv"))
                    .collect();
                (
                    Schema {
                        fields,
                        label_status: Availability::NotPresent,
                    },
                    None,
                )
            }
            Format::Parquet => {
                let reader =
                    parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder::try_new(
                        file.try_clone()?,
                    )
                    .map_err(|_| Error::Denied)?;
                let physical = reader.parquet_schema().root_schema().get_fields();
                if physical.len() != reader.schema().fields().len() {
                    return Err(Error::Denied);
                }
                let fields = reader
                    .schema()
                    .fields()
                    .iter()
                    .zip(physical)
                    .map(|(col, raw)| {
                        let physical = if raw.is_primitive() {
                            raw.get_physical_type().to_string()
                        } else {
                            "group".to_owned()
                        };
                        let mut field = Field::new(
                            col.name(),
                            schema::arrow_type(col.data_type()),
                            &physical,
                            "parquet",
                        );
                        field.label = col.metadata().get("label").cloned();
                        if let arrow_schema::DataType::Timestamp(_, Some(zone)) = col.data_type() {
                            field.timezone = Some(zone.to_string());
                        }
                        field
                    })
                    .collect();
                (
                    Schema {
                        fields,
                        label_status: Availability::known(
                            reader.schema().metadata().get("label").map(String::as_str),
                        ),
                    },
                    None,
                )
            }
            Format::Rds => {
                let object = schema::read_r_object(file)?;
                let metadata = schema::rds(&object)?;
                r_object = Some(object);
                (metadata, None)
            }
        };
        let columns: Vec<_> = schema.fields.iter().map(|f| f.name.clone()).collect();
        if columns.is_empty()
            || columns.iter().any(String::is_empty)
            || columns.iter().collect::<BTreeSet<_>>().len() != columns.len()
        {
            return Err(Error::Denied);
        }
        let expected = match self.profile {
            Profile::Generic => None,
            Profile::SdtmTa => Some(("TA", "ARMCD")),
            Profile::SdtmDm => Some(("DM", "USUBJID")),
        };
        if let Some((name, key)) = expected
            && (member.as_deref().is_some_and(|m| m != name)
                || !columns.iter().any(|c| c == key)
                || (name == "TA"
                    && columns
                        .iter()
                        .any(|c| matches!(c.as_str(), "USUBJID" | "SUBJID"))))
        {
            return Err(Error::Denied);
        }
        Ok(Inspected {
            member,
            schema,
            columns,
            r_object,
            sas,
            json_rows,
        })
    }
}

#[cfg(all(test, any(target_os = "linux", target_os = "macos")))]
mod descriptor_tests {
    use super::*;

    fn anonymous_fixture(name: &str) -> File {
        let path = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("tests/fixtures")
            .join(name);
        let mut input = tempfile::tempfile().unwrap();
        io::copy(&mut File::open(path).unwrap(), &mut input).unwrap();
        input.rewind().unwrap();
        input
    }

    fn fixture_descriptor(file: &File) -> PathBuf {
        descriptor(file).unwrap_or_else(|_| panic!("expected a verified fixture descriptor"))
    }

    #[test]
    fn descriptor_refuses_directory() {
        let directory = tempfile::tempdir().unwrap();
        assert!(matches!(
            descriptor(&File::open(directory.path()).unwrap()),
            Err(Error::Denied)
        ));
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn concurrent_sas_metadata_uses_the_bound_file() {
        // Three separate readers commonly have the same descriptor number.
        // A single process (even with many threads) misses the macOS race.
        const CHILD: &str = "ROWDALF_TEST_CONCURRENT_SAS_CHILD";
        if std::env::var_os(CHILD).is_some() {
            let path = Path::new(env!("CARGO_MANIFEST_DIR"))
                .join("tests/fixtures/synthetic-sas/ta.sas7bdat");
            let digest = fingerprint(&mut File::open(&path).unwrap()).ok().unwrap();
            for _ in 0..512 {
                let data = File::open(&path).unwrap();
                let dataset = sas::open(&data, &digest).ok().unwrap();
                assert_eq!(dataset.metadata().table_name.as_deref(), Some("TA"));
            }
            return;
        }
        let children: Vec<_> = (0..3)
            .map(|_| {
                std::process::Command::new(std::env::current_exe().unwrap())
                    .args(["--exact", "gateway::source::descriptor_tests::concurrent_sas_metadata_uses_the_bound_file"])
                    .env(CHILD, "1")
                    .stdout(std::process::Stdio::piped())
                    .spawn()
                    .unwrap()
            })
            .collect();
        let outputs: Vec<_> = children
            .into_iter()
            .map(|c| c.wait_with_output().unwrap())
            .collect();
        for output in outputs {
            let log = String::from_utf8(output.stdout).unwrap();
            assert!(output.status.success() && log.contains("1 passed"), "{log}");
        }
    }

    #[test]
    fn attaching_a_catalog_does_not_change_raw_rows() {
        let fixtures = Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures");
        let catalog = fixtures.join("sas/missing_formats.sas7bcat");
        for name in ["synthetic-sas/ta.sas7bdat", "query/adlb.sas7bdat"] {
            let read = |labels| {
                let binding = Binding::managed(
                    fixtures.join(name),
                    Format::Sas7bdat,
                    labels,
                    BTreeMap::new(),
                );
                let source = binding.inspect().ok().unwrap();
                // The metadata view can gain label sets. The raw projection must not.
                let (_, raw) = source
                    .binding
                    .with_inputs(Some(&source.content), |file, catalog, hash| {
                        let table = source
                            .binding
                            .read_schema(file, catalog, hash)?
                            .sas
                            .ok_or(Error::Denied)?;
                        Ok(table.metadata().label_sets.len())
                    })
                    .ok()
                    .unwrap();
                assert_eq!(raw, 0);
                let mut rows = Vec::new();
                source
                    .scan(None, (0..source.columns.len()).collect(), |cells| {
                        rows.push(cells);
                        Ok(())
                    })
                    .ok()
                    .unwrap();
                assert!(!rows.is_empty());
                (source.content, rows)
            };
            let (plain, expected) = read(None);
            let (labelled, actual) = read(Some(catalog.clone()));
            assert_ne!(plain, labelled);
            assert!(expected == actual);
        }
    }

    #[test]
    fn sas_reader_uses_distinct_open_data_and_catalog() {
        let mut catalog = anonymous_fixture("sas/missing_formats.sas7bcat");
        for (name, expected) in [("ta", "TA"), ("dm", "DM")] {
            let mut data = anonymous_fixture(&format!("synthetic-sas/{name}.sas7bdat"));
            let digest = fingerprint(&mut data).ok().unwrap();
            let mut dataset = sas::open(&data, &digest).ok().unwrap();
            assert_eq!(dataset.metadata().table_name.as_deref(), Some(expected));
            catalog.rewind().unwrap();
            dataset
                .attach_catalog(fixture_descriptor(&catalog))
                .unwrap();
            assert!(!dataset.metadata().label_sets.is_empty());
        }
    }
}
