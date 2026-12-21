//! Check the data interface in a disposable workspace, independent of the user's home.
mod validation;

use super::request;
use crate::gateway::{
    Interface, Principal, process,
    query::{Cell, Plan},
    source::{Binding, SCANS},
};
use nix::unistd::Uid;
use serde_json::{Value, json};
use std::{fs, path::Path};
use tempfile::TempDir;

fn fixture(name: &str) -> std::path::PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("tests/fixtures")
        .join(name)
}

struct Study(TempDir);

impl Study {
    fn new() -> Self {
        let root = tempfile::tempdir().unwrap();
        fs::create_dir_all(root.path().join("workspaces/trial/policies")).unwrap();
        Self(root)
    }

    fn admin(&self, op: &str, base: u32, expected: u8) {
        let root = self.0.path();
        let set_grants = |admin| {
            fs::write(
                root.join("config.toml"),
                format!(
                    "[workspaces.trial]\nuid={}\nregister={admin}\npolicy={admin}\n",
                    Uid::effective()
                ),
            )
            .unwrap();
        };
        set_grants(true);
        let cmd = json!({"op":op,"dataset":"DATA","base":base,"reason":"fixture"});
        let status = request(root, cmd).0;
        set_grants(false);
        assert_eq!(status, expected, "{op}");
    }

    fn propose(&self, source: &Path, format: &str, profile: &str, declarations: &str) {
        let ws = self.0.path().join("workspaces/trial");
        let path = serde_json::to_string(source).unwrap();
        fs::write(
            ws.join("workspace.toml"),
            format!(
                "[sources.DATA]\npath={path}\nformat='{format}'\nprofile='{profile}'\n{declarations}"
            ),
        )
        .unwrap();
    }

    fn configure(
        &self,
        source: &Path,
        format: &str,
        profile: &str,
        declarations: &str,
        policy: &str,
    ) {
        self.propose(source, format, profile, declarations);
        fs::write(
            self.0.path().join("workspaces/trial/policies/DATA.toml"),
            policy,
        )
        .unwrap();
        self.admin("register", 0, 0);
        self.admin("activate_policy", 1, 0);
        assert_eq!(
            self.call(json!({"op":"discover"}), 0),
            json!({"version":1,"result":{"kind":"discovery","datasets":["DATA"]}})
        );
    }

    fn call(&self, cmd: Value, expected: u8) -> Value {
        let input = json!({"version":1,"command":cmd}).to_string();
        let mut out = Vec::new();
        let status = process(
            self.0.path(),
            Principal::Uid(Uid::effective().as_raw()),
            Some("trial"),
            Interface::Data,
            input.as_bytes(),
            &mut out,
        )
        .ok()
        .unwrap();
        assert_eq!(status, expected, "unexpected status for {}", cmd["op"]);
        let body: Value = serde_json::from_slice(&out).unwrap();
        if expected == 3 {
            assert_eq!(body, json!({"version":1,"error":"denied"}));
        }
        body
    }

    fn describe(&self) -> Value {
        let before = SCANS.get();
        let response = self.call(json!({"op":"describe","dataset":"DATA"}), 0);
        assert_eq!(SCANS.get(), before, "describe executed a query");
        response["result"].clone()
    }

    // Trusted test oracle only. Exercise the reader directly so a handle for an
    // empty result cannot pass a positive selection check. Never print rows.
    fn verify_selection(&self, plan: &Plan, expected: &[Vec<Cell>]) {
        let workspace = self.0.path().join("workspaces/trial");
        let source = Binding::proposed(
            &workspace,
            Principal::Uid(Uid::effective().as_raw()),
            "DATA",
        )
        .and_then(|b| b.inspect())
        .ok()
        .unwrap();
        let mut actual = Vec::new();
        source.execute(plan, |row| actual.push(row)).ok().unwrap();
        assert!(
            actual == expected,
            "reader disagrees with the fixture reference"
        );
    }

    fn check_filter(&self, field: &str, project: &str, literal: &str, expect_handle: bool) {
        let mut query = json!({
            "op":"query", "dataset":"DATA",
            "equals":{"column":field,"value":literal}, "columns":[project]
        });
        if expect_handle {
            let result = self.call(query.clone(), 0);
            let handle = result["result"]["handle"].as_str().unwrap();
            assert!(!handle.is_empty());
            assert_eq!(
                result,
                json!({"version":1,"result":{"kind":"handle","handle":handle}})
            );
            self.call(
                json!({"op":"expose","handle":handle,"columns":[project]}),
                3,
            );
        } else {
            self.call(query.clone(), 3);
        }
        query["output"] = json!("rows");
        self.call(query, 3);
    }
}

#[test]
fn ongoing_study_distinguishes_declared_terms_from_observations() {
    let check = |flag: &str, declared: bool, disclose: bool, compute: &[&str]| {
        let study = Study::new();
        let source = fixture(&format!("synthetic-rds/adae-{flag}.rds"));
        let dictionary = if declared {
            r#"
[sources.DATA.codelists.TRTEMFL]
source="Study protocol"
id="FLAGS"
version="1"
terms=[{code="Y",meaning="Treatment-emergent"}]
"#
        } else {
            ""
        };
        let mut policy = format!(
            r#"
visible=true
metadata=["TRTEMFL","AEDECOD"]
compute={}
expose=[]
[attributes]
TRTEMFL=["codelist_availability","label_availability","provenance"]
"#,
            serde_json::to_string(compute).unwrap()
        );
        if disclose {
            policy.push_str("[codelists]\nTRTEMFL='1'\n");
        }
        study.configure(&source, "rds", "generic", dictionary, &policy);
        let description = study.describe();
        let mut field = json!({
            "name":"TRTEMFL","data_type":"string","provenance":"rds",
            "label_availability":"present",
            "codelist_availability":if declared {"present"} else {"not_present"}
        });
        if disclose {
            field["codelist"] = json!({"source":"Study protocol","id":"FLAGS","version":"1",
                "terms":[{"code":"Y","meaning":"Treatment-emergent"}]});
        }
        assert_eq!(
            description,
            json!({"kind":"description","fields":[
                field, {"name":"AEDECOD","data_type":"string"}
            ]})
        );
        study.check_filter("TRTEMFL", "AEDECOD", "Y", compute.len() == 2);
        description
    };
    for (declared, disclose) in [(false, false), (true, false), (true, true)] {
        let both = &["TRTEMFL", "AEDECOD"];
        let visible = check("Y", declared, disclose, both);
        assert_eq!(visible, check("N", declared, disclose, both));
        for grant in [&["TRTEMFL"], &["AEDECOD"]] {
            assert_eq!(visible, check("Y", declared, disclose, grant));
        }
    }
}

#[test]
fn ongoing_study_requires_review_after_a_new_cut() {
    let study = Study::new();
    let source = study.0.path().join("adsl.rds");
    fs::copy(fixture("synthetic-rds/adsl-Y.rds"), &source).unwrap();
    study.configure(
        &source,
        "rds",
        "generic",
        "",
        "visible=true\nmetadata=['SAFFL']\ncompute=['SAFFL']\nexpose=[]",
    );
    let before = study.describe();
    let query = json!({
        "op":"query","dataset":"DATA","equals":{"column":"SAFFL","value":"Y"},
        "columns":["SAFFL"]
    });
    let mut refine = query.clone();
    refine.as_object_mut().unwrap().remove("dataset");
    refine["result_ref"] = study.call(query, 0)["result"]["handle"].clone();
    study.call(refine.clone(), 0);

    // The header is unchanged. The registered content fingerprint is stale.
    fs::copy(fixture("synthetic-rds/adsl-N.rds"), &source).unwrap();
    let describe = json!({"op":"describe","dataset":"DATA"});
    study.call(describe.clone(), 3);
    study.check_filter("SAFFL", "SAFFL", "Y", false);
    study.admin("activate_policy", 2, 3);
    study.admin("register", 2, 0);
    study.call(describe, 3);
    study.admin("activate_policy", 3, 0);
    assert_eq!(before, study.describe());
    study.check_filter("SAFFL", "SAFFL", "Y", true);
    study.call(refine, 3);

    // A renamed field needs its own review. A stale policy cannot grant it.
    fs::copy(fixture("synthetic-rds/adsl-renamed.rds"), &source).unwrap();
    study.call(json!({"op":"describe","dataset":"DATA"}), 3);
    study.admin("register", 4, 0);
    study.admin("activate_policy", 5, 3);
    study.call(json!({"op":"describe","dataset":"DATA"}), 3);
    fs::write(
        study.0.path().join("workspaces/trial/policies/DATA.toml"),
        "visible=true\nmetadata=['NEWFL']\ncompute=[]\nexpose=[]",
    )
    .unwrap();
    study.admin("activate_policy", 5, 0);
    assert_eq!(
        study.describe(),
        json!({
            "kind":"description","fields":[{"name":"NEWFL","data_type":"string"}]
        })
    );
    study.check_filter("NEWFL", "NEWFL", "Y", false);
}

#[test]
fn native_readers_distinguish_design_from_subject_data() {
    for (suffix, format) in [
        ("sas7bdat", "sas7bdat"),
        ("v5.xpt", "xpt_v5"),
        ("v8.xpt", "xpt_v8"),
    ] {
        let study = Study::new();
        let rules = "visible=true\nmetadata=['ARMCD','ARM']\ncompute=['ARMCD','ARM']\n";
        study.configure(
            &fixture(&format!("synthetic-sas/dm.{suffix}")),
            format,
            "sdtm_dm",
            "",
            &format!("{rules}expose=[]\n[attributes]\nARMCD=['label','provenance']"),
        );
        assert_eq!(
            study.describe(),
            json!({"kind":"description","fields":[
                {"name":"ARMCD","data_type":"string","label":"Planned Arm Code","provenance":format},
                {"name":"ARM","data_type":"string"}
            ]})
        );
        study.check_filter("ARMCD", "ARM", "01", true);
    }
    for (path, format) in [
        ("synthetic-sas/ta.sas7bdat", "sas7bdat"),
        ("synthetic-sas/ta.v5.xpt", "xpt_v5"),
        ("synthetic-sas/ta.v8.xpt", "xpt_v8"),
        ("synthetic-json/ta.json", "dataset_json"),
    ] {
        let design = Study::new();
        design.configure(&fixture(path),format,"sdtm_ta","",
            "visible=true\nmetadata=['ARMCD','ARM']\ncompute=['ARMCD','ARM']\nexpose=['ARMCD','ARM']\nexpose_cardinality=true");
        assert_eq!(
            design.call(
                json!({
                    "op":"query","dataset":"DATA","output":"rows",
                    "equals":{"column":"ARMCD","value":"01"},"columns":["ARM"]
                }),
                0
            )["result"],
            json!({"kind":"exposure","columns":["ARM"],"rows":[["Design A"]]})
        );
    }
}

fn external_dir() -> std::path::PathBuf {
    std::env::var_os("ROWDALF_FIXTURES")
        .expect("run the external fixture script")
        .into()
}

fn exercise(study: &Study, dataset: &str) {
    let (field, projection, literal) = match dataset {
        "dm" => ("ARMCD", "ARM", "01"),
        "ae" => ("AESEV", "AEDECOD", "MILD"),
        "adsl" => ("SAFFL", "TRT01A", "Y"),
        "adae" => ("TRTEMFL", "AEDECOD", "Y"),
        _ => return,
    };
    let scans = SCANS.get();
    let validation = study.call(
        json!({"op":"validate","dataset":"DATA",
        "equals":{"column":field,"value":literal},"columns":[projection]}),
        0,
    );
    assert_eq!(
        validation["result"],
        json!({"kind":"validation","structure":"valid",
        "compute":"permitted","terminology":"unverified"})
    );
    assert_eq!(scans, SCANS.get());
    study.check_filter(field, projection, literal, true);
}

#[test]
#[ignore = "Run with python3 tests/pharmaverse.py and pinned R workspaces"]
fn pharmaverse_rds() {
    let dir = external_dir();
    let mut paths: Vec<_> = fs::read_dir(&dir)
        .unwrap()
        .map(|entry| entry.unwrap().path())
        .filter(|p| p.extension().is_some_and(|ext| ext == "rds"))
        .collect();
    paths.sort();
    assert_eq!(paths.len(), 98);
    for path in paths {
        let stem = path.file_stem().unwrap().to_str().unwrap();
        println!("Checking {stem}");
        let study = Study::new();
        let reference = fs::read_to_string(path.with_extension("txt")).unwrap();
        let fields: Vec<_> = reference
            .lines()
            .map(|line| line.split_once('=').unwrap())
            .filter(|(name, _)| !matches!(*name, "USUBJID" | "SUBJID"))
            .collect();
        let names: Vec<_> = fields.iter().map(|(n, _)| n).collect();
        let dataset = stem.split_once('_').unwrap().1;
        let grants = serde_json::to_string(&names).unwrap();
        let policy = format!("visible=true\nmetadata={grants}\ncompute={grants}\nexpose=[]");
        study.configure(
            &path,
            "rds",
            if stem == "sdtm_dm" {
                "sdtm_dm"
            } else {
                "generic"
            },
            "",
            &policy,
        );
        let expected: Vec<_> = fields
            .iter()
            .map(|(name, kind)| json!({"name":name,"data_type":kind}))
            .collect();
        assert_eq!(
            study.describe(),
            json!({"kind":"description","fields":expected}),
            "{stem}"
        );
        exercise(&study, dataset);
    }
    fs::write(dir.join("completed"), b"ok").unwrap();
}

#[test]
#[ignore = "Run with python3 tests/cdisc.py and the pinned CDISC fixtures"]
fn cdisc_pairs() {
    let dir = external_dir();
    for (dataset, profile, field, project, literal) in [
        ("dm", "sdtm_dm", "ARMCD", "ARM", "PLACEBO"),
        ("ae", "generic", "AESEV", "AEDECOD", "MILD"),
        ("adsl", "generic", "SAFFL", "TRT01A", "Y"),
        ("adae", "generic", "TRTEMFL", "AEDECOD", "Y"),
        ("ta", "sdtm_ta", "ARMCD", "ARM", "PLACEBO"),
    ] {
        println!("Checking {dataset}");
        let file = dir.join(format!("{dataset}.json"));
        let reference: Value = serde_json::from_slice(&fs::read(&file).unwrap()).unwrap();
        assert_eq!(reference["datasetJSONVersion"], "1.1.0");
        assert_eq!(reference["name"], dataset.to_uppercase());
        let columns = reference["columns"].as_array().unwrap();
        let expected: Vec<_> = columns
            .iter()
            .filter(|c| c["name"] == field || c["name"] == project)
            .map(|c| {
                assert_eq!(c["dataType"], "string");
                json!({"name":c["name"],"label":c["label"],"data_type":"string"})
            })
            .collect();
        assert_eq!(expected.len(), 2);
        let policy = format!(
            "visible=true\nmetadata=['{field}','{project}']\ncompute=['{field}','{project}']\nexpose=[]\n[attributes]\n{field}=['label']\n{project}=['label']"
        );
        let study = Study::new();
        study.configure(
            &dir.join(format!("{dataset}.xpt")),
            "xpt_v5",
            profile,
            "",
            &policy,
        );
        assert_eq!(
            study.describe(),
            json!({"kind":"description","fields":expected})
        );
        let json_study = Study::new();
        json_study.configure(&file, "dataset_json", profile, "", &policy);
        assert_eq!(json_study.describe(), study.describe());
        let position = |name: &str| columns.iter().position(|c| c["name"] == name).unwrap();
        let (filter, output) = (position(field), position(project));
        let mut rows: Vec<_> = reference["rows"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|row| row[filter] == literal)
            .map(|row| vec![Cell::Text(row[output].as_str().unwrap().into())])
            .collect();
        assert!(
            !rows.is_empty(),
            "expected a positive control for {dataset}"
        );
        let plan: Plan = serde_json::from_value(json!({
            "equals":{"column":field,"value":literal},"columns":[project]
        }))
        .unwrap();
        for reader in [&study, &json_study] {
            let validation = reader.call(
                json!({"op":"validate","dataset":"DATA",
                "equals":{"column":field,"value":literal},"columns":[project]}),
                0,
            );
            assert_eq!(
                validation["result"],
                json!({"kind":"validation","structure":"valid",
                "compute":"permitted","terminology":"unverified"})
            );
            reader.check_filter(field, project, literal, true);
        }
        json_study.verify_selection(&plan, &rows);
        // CDISC AE uses empty JSON strings where the transport holds blank
        // character fields. Only SAS treats the latter as missing.
        for row in &mut rows {
            if matches!(&row[0], Cell::Text(s) if s.is_empty()) {
                assert_eq!(dataset, "ae");
                row[0] = Cell::Missing;
            }
        }
        study.verify_selection(&plan, &rows);
    }
    fs::write(dir.join("completed"), b"ok").unwrap();
}

#[test]
fn rds_time_requires_seconds_and_remains_metadata_only() {
    let study = Study::new();
    study.configure(
        &fixture("synthetic-rds/adpc-secs.rds"),
        "rds",
        "generic",
        "",
        "visible=true\nmetadata=['ATM']\ncompute=['ATM']\nexpose=[]",
    );
    assert_eq!(
        study.describe(),
        json!({"kind":"description","fields":[{"name":"ATM","data_type":"time"}]})
    );
    study.check_filter("ATM", "ATM", "01:00:00", false);
    let wrong_units = Study::new();
    wrong_units.propose(
        &fixture("synthetic-rds/adpc-mins.rds"),
        "rds",
        "generic",
        "",
    );
    wrong_units.admin("register", 0, 3);
}

#[test]
fn dataset_json_governs_types_terms_and_row_access() {
    let study = Study::new();
    let path = study.0.path().join("adae.json");
    fs::copy(fixture("synthetic-json/adae.json"), &path).unwrap();
    study.configure(
        &path,
        "dataset_json",
        "generic",
        "",
        r#"
visible=true
metadata=["TRTEMFL","AESEQ","ASTDT"]
compute=["TRTEMFL","AEDECOD","AESEQ","ASTDT"]
expose=[]
[attributes]
TRTEMFL=["label","codelist_availability","provenance"]
ASTDT=["format","physical_type"]
"#,
    );
    assert_eq!(
        study.describe(),
        json!({"kind":"description","fields":[
            {"name":"TRTEMFL","data_type":"string","label":"Treatment Emergent Analysis Flag",
                "codelist_availability":"not_present","provenance":"dataset_json"},
            {"name":"AESEQ","data_type":"integer"},
            {"name":"ASTDT","data_type":"date","format":"DATE9.","physical_type":"string"}
        ]})
    );
    study.check_filter("TRTEMFL", "AEDECOD", "Y", true);
    study.check_filter("TRTEMFL", "AEDECOD", "N", true);
    study.check_filter("TRTEMFL", "USUBJID", "Y", false);
    study.check_filter("AESEQ", "AEDECOD", "1", false);
    study.check_filter("ASTDT", "AEDECOD", "2024-01-10", false);
    let numeric = json!({"op":"query","dataset":"DATA","equals":{"column":"AESEQ","value":2},"columns":["AEDECOD"]});
    assert_eq!(study.call(numeric.clone(), 0)["result"]["kind"], "handle");
    let plan: Plan = serde_json::from_value(json!({"equals":{"column":"AESEQ","value":2},
        "columns":["AEDECOD","AESEQ"]}))
    .unwrap();
    study.verify_selection(&plan, &[vec![Cell::Missing, Cell::Integer(2)]]);
    let mut changed: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    changed["rows"][0][1] = json!("N");
    fs::write(&path, changed.to_string()).unwrap();
    study.call(numeric, 3);
    study.call(json!({"op":"describe","dataset":"DATA"}), 3);
}

#[test]
fn dataset_json_rejects_malformed_or_unsupported_inputs() {
    let study = Study::new();
    let path = study.0.path().join("invalid.json");
    let valid: Value =
        serde_json::from_slice(&fs::read(fixture("synthetic-json/adae.json")).unwrap()).unwrap();
    study.propose(&path, "dataset_json", "generic", "");
    let reject = |doc: &str| {
        fs::write(&path, doc).unwrap();
        study.admin("register", 0, 3);
    };
    reject("[{\"TRTEMFL\":\"Y\"}]");
    reject(
        &valid
            .to_string()
            .replacen('{', "{\"name\":\"duplicate\",", 1),
    );
    for (pointer, bad) in [
        ("/datasetJSONVersion", json!("1.0.0")),
        ("/records", json!(1)),
        ("/columns/1/name", json!("USUBJID")),
        ("/columns/1/itemOID", json!("IT.ADAE.USUBJID")),
        ("/columns/1/dataType", json!("decimal")),
        ("/rows/1", json!(["short"])),
        ("/rows/0/0", json!({"unexpected":"PRIVATE_ID"})),
        ("/rows/0/3", json!("1")),
        ("/rows/1/3", json!(1.5)),
        ("/rows/0/4", json!(15)),
    ] {
        let mut doc = valid.clone();
        *doc.pointer_mut(pointer).unwrap() = bad;
        reject(&doc.to_string());
    }
    study.propose(&path, "dataset_json", "sdtm_ta", "");
    reject(&valid.to_string());
    let mut disguised = valid;
    disguised["name"] = json!("TA");
    disguised["columns"][1]["name"] = json!("ARMCD");
    reject(&disguised.to_string());
}
