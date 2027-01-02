//! Central permissions and clinical conventions have independent inputs.
//! A clinical rule cannot create visibility, computation or release authority.
use super::*;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct PolicyFile {
    #[cfg(all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    ))]
    #[serde(default, skip_serializing_if = "Option::is_none")]
    query: Option<crate::gateway::v2::policy::Policy>,
    epoch: u64,
    template: String,
    expires: Option<u64>,
    collections: Map<String, Vec<String>>,
    formats: Set<String>,
    standard_fields: bool,
    #[serde(default)]
    release_links: Set<String>,
    #[serde(default)]
    release_targets: Set<String>,
    #[serde(default)]
    extra: Set<String>,
    #[serde(default)]
    hide: Set<String>,
    #[serde(default)]
    compute: Set<String>,
    #[serde(default)]
    release: Set<String>,
    #[serde(default)]
    overridable: Set<String>,
    #[serde(default)]
    refresh: bool,
    #[serde(default)]
    limits: profile::Limits,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Convention {
    pub role: String,
    pub source: String,
    pub version: String,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Rule {
    convention: Option<Convention>,
    domain: Option<Codelist>,
    declaration: Option<facts::Declarations>,
}

#[derive(Deserialize, Serialize, Default)]
#[serde(deny_unknown_fields)]
struct Study {
    #[serde(default)]
    hide: Set<String>,
    #[serde(default)]
    deny_compute: Set<String>,
    #[serde(default)]
    overrides: Map<String, Rule>,
    #[serde(default)]
    links: Vec<facts::Link>,
    #[serde(default)]
    planned: Map<String, facts::Target>,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Knowledge {
    epoch: u64,
    #[serde(default)]
    defaults: Map<String, Rule>,
    #[serde(default)]
    studies: Map<String, Study>,
}

pub(super) struct Organization {
    pub digest: String,
    policy: PolicyFile,
    defaults: Map<String, Rule>,
    study: Study,
    members: Map<String, String>,
}

// A deliberately small naming vocabulary. Never infer values, labels or
// membership from a field name or from a private scan.
fn standard(dataset: &str, field: &str) -> bool {
    match field {
        "STUDYID" | "USUBJID" | "DOMAIN" => true,
        "SUBJID" | "AGE" | "AGEU" | "SEX" | "RACE" | "ETHNIC" | "SITEID" | "COUNTRY" => {
            matches!(dataset, "DM" | "ADSL")
        }
        "ARMCD" | "ARM" => matches!(dataset, "DM" | "TA" | "ADSL"),
        "ACTARMCD" | "ACTARM" | "RFSTDTC" | "RFENDTC" => matches!(dataset, "DM" | "ADSL"),
        "AETERM" | "AEDECOD" | "AEBODSYS" | "AESEV" | "AESER" | "AESTDTC" | "AEENDTC" | "AESEQ" => {
            matches!(dataset, "AE" | "ADAE")
        }
        "TRTEMFL" => dataset == "ADAE",
        "SAFFL" | "ITTFL" | "TRT01A" | "TRT01AN" | "TRT01P" | "TRT01PN" | "TRTSDT" | "TRTEDT"
        | "AVISIT" | "AVISITN" | "PARAMCD" | "PARAM" | "AVAL" | "AVALC" | "BASE" | "CHG"
        | "ADT" | "ADY" | "ASTDT" | "AENDT" => dataset.starts_with("AD"),
        "EXTRT" | "EXSTDTC" | "EXENDTC" | "EXDOSE" => dataset == "EX",
        "DSDECOD" | "DSCAT" | "DSSTDTC" => dataset == "DS",
        _ => false,
    }
}

fn qualified(key: &str, members: &Map<String, String>) -> bool {
    key.split_once('.')
        .is_some_and(|(id, f)| members.contains_key(id) && component(f))
}

fn valid_rule(rule: &Rule) -> bool {
    rule.convention.as_ref().is_none_or(|r| {
        component(&r.role) && !r.source.trim().is_empty() && !r.version.trim().is_empty()
    })
}

pub(super) fn read(ctx: &Context<'_>) -> Result<(Assignment, String)> {
    let mut p: PolicyFile =
        config_file(&ctx.root.join("organization.toml"), ctx.uid).map_err(|_| Error::Denied)?;
    let mut k: Knowledge =
        config_file(&ctx.root.join("clinical.toml"), ctx.uid).map_err(|_| Error::Denied)?;
    let workspace = ctx
        .workspace
        .file_name()
        .and_then(|s| s.to_str())
        .ok_or(Error::Denied)?
        .to_owned();
    if p.epoch != k.epoch
        || !component(&p.template)
        || p.formats.is_empty()
        || p.formats.iter().any(|s| {
            !matches!(
                s.as_str(),
                "sas7bdat" | "rds" | "dataset_json" | "xpt_v5" | "xpt_v8"
            )
        })
    {
        return Err(Error::Denied);
    }
    if p.release_links
        .iter()
        .chain(&p.release_targets)
        .any(|ws| !component(ws))
    {
        return Err(Error::Denied);
    }
    let mut members = Map::new();
    for (collection, ids) in &p.collections {
        if !component(collection) {
            return Err(Error::Denied);
        }
        for id in ids {
            if !component(id)
                || id.to_ascii_uppercase() != *id
                || members.insert(id.clone(), collection.clone()).is_some()
            {
                return Err(Error::Denied);
            }
        }
    }
    #[cfg(all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    ))]
    if let Some(q) = &p.query {
        q.check(p.epoch, &members).map_err(|_| Error::Denied)?;
    }
    if p.compute
        .iter()
        .chain(&p.extra)
        .chain(&p.hide)
        .chain(&p.release)
        .chain(&p.overridable)
        .any(|key| !qualified(key, &members))
        || !p.overridable.is_subset(&p.release)
        || k.defaults
            .iter()
            .any(|(key, r)| !qualified(key, &members) || !valid_rule(r))
    {
        return Err(Error::Denied);
    }
    for (name, s) in &k.studies {
        if !component(name)
            || s.hide
                .iter()
                .chain(&s.deny_compute)
                .any(|key| !qualified(key, &members))
            || s.overrides
                .iter()
                .any(|(key, r)| !p.overridable.contains(key) || !valid_rule(r))
            || s.planned
                .keys()
                .any(|id| !component(id) || members.contains_key(&id.to_ascii_uppercase()))
        {
            return Err(Error::Denied);
        }
    }
    // All studies pin the same immutable central release. Source bytes are
    // deliberately absent from the digest and cannot change authorization.
    let digest = hash(encode(&("organization-v1", &p, &k))?.as_bytes());
    let local = hash(encode(&(&workspace, &digest))?.as_bytes());
    let mut study = k.studies.remove(&workspace).unwrap_or_default();
    if !p.release_links.contains(&workspace) {
        study.links.clear()
    }
    if !p.release_targets.contains(&workspace) {
        study.planned.clear()
    }
    Ok((
        Assignment {
            workspace,
            template: p.template.clone(),
            epoch: p.epoch,
            expires: p.expires,
            datasets: Map::new(),
            planned: std::mem::take(&mut study.planned),
            links: std::mem::take(&mut study.links),
            limits: std::mem::take(&mut p.limits),
            organization: Some(Organization {
                digest,
                policy: p,
                defaults: k.defaults,
                study,
                members,
            }),
        },
        local,
    ))
}

impl Organization {
    #[cfg(all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    ))]
    pub fn query(&self) -> Result<&crate::gateway::v2::policy::Policy> {
        self.policy.query.as_ref().ok_or(Error::Denied)
    }
    pub fn refresh_enabled(&self) -> bool {
        self.policy.refresh
    }
    fn format(&self, ctx: &Context<'_>, id: &str, collection: &str) -> Result<Format> {
        let format = files::detect(ctx, id, collection).map_err(|_| Error::Denied)?;
        let name = match format {
            Format::Sas7bdat => "sas7bdat",
            Format::Rds => "rds",
            Format::DatasetJson => "dataset_json",
            Format::XptV5 => "xpt_v5",
            Format::XptV8 => "xpt_v8",
            _ => return Err(Error::Denied),
        };
        if !self.policy.formats.contains(name) {
            return Err(Error::Denied);
        }
        Ok(format)
    }

    pub fn available(&self, ctx: &Context<'_>) -> Vec<Group> {
        let mut groups = Map::<String, Vec<String>>::new();
        for (id, collection) in &self.members {
            if self.format(ctx, id, collection).is_ok() {
                groups
                    .entry(collection.clone())
                    .or_default()
                    .push(id.clone());
            }
        }
        groups
            .into_iter()
            .map(|(collection, datasets)| Group {
                collection,
                datasets,
            })
            .collect()
    }

    pub fn compile(&self, ctx: &Context<'_>, id: &str) -> Result<Grant> {
        enrollment_stage!("resolve");
        let collection = self.members.get(id).ok_or(Error::Denied)?;
        let format = self.format(ctx, id, collection)?;
        let p = &self.policy;
        let mut g = Grant {
            collection: collection.clone(),
            format,
            catalog: false,
            refresh: p.refresh,
            fields: Map::new(),
            compute: Set::new(),
            suggest: Set::new(),
            domains: Map::new(),
            facts: Map::new(),
            conventions: Map::new(),
        };
        let schema = files::schema(ctx, id, &g)?;
        enrollment_stage!("fields");
        for f in schema.fields {
            let name = f.name;
            let key = format!("{id}.{name}");
            if !component(&name)
                || p.hide.contains(&key)
                || self.study.hide.contains(&key)
                || !(p.standard_fields && standard(id, &name) || p.extra.contains(&key))
            {
                continue;
            }
            g.fields.insert(name.clone(), f.data_type.to_owned());
            if p.compute.contains(&key) && !self.study.deny_compute.contains(&key) {
                g.compute.insert(name.clone());
            }
            if !p.release.contains(&key) {
                continue;
            }
            g.suggest.insert(name.clone());
            if let Some(r) = self
                .study
                .overrides
                .get(&key)
                .or_else(|| self.defaults.get(&key))
            {
                if let Some(c) = &r.convention
                    && matches!(f.data_type, "string" | "factor")
                {
                    g.conventions.insert(name.clone(), c.clone());
                }
                if let Some(d) = &r.domain {
                    g.domains.insert(name.clone(), d.clone());
                }
                if let Some(d) = &r.declaration {
                    g.facts.insert(name, d.clone());
                }
            }
        }
        if g.fields.is_empty() {
            return Err(Error::Denied);
        }
        Ok(g)
    }
}
