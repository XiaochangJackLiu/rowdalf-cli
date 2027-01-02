//! Managed workspaces accept logical proposals only. Authority always comes
//! from a separate operator-owned file, never from the caller's TOML.
mod facts;
mod files;
mod organization;
mod profile;
#[cfg(all(
    feature = "private-qualification",
    any(target_os = "linux", target_os = "macos")
))]
mod protected;
#[cfg(all(
    feature = "private-qualification",
    any(target_os = "linux", target_os = "macos")
))]
pub(super) use protected::Snapshot;

use super::{
    Approved, Command, Config, Context, Error, Event, Result, component, config_file, data, hash,
    owned, query,
    source::{Binding, Codelist, Format, Policy},
    store,
};
use rusqlite::{Connection, OptionalExtension, Transaction, params};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    path::Path,
};

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Assignment {
    #[serde(skip)]
    organization: Option<organization::Organization>,
    workspace: String,
    template: String,
    epoch: u64,
    #[serde(default)]
    expires: Option<u64>,
    datasets: Map<String, Grant>,
    #[serde(default)]
    planned: Map<String, facts::Target>,
    #[serde(default)]
    links: Vec<facts::Link>,
    #[serde(default)]
    limits: profile::Limits,
}

// Only reviewed public definitions belong here. The absence of a property
// is the denial of that property. There is no staging or row grant.
#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Grant {
    #[serde(default, skip_serializing_if = "Map::is_empty")]
    conventions: Map<String, organization::Convention>,
    collection: String,
    format: Format,
    #[serde(default)]
    catalog: bool,
    #[serde(default)]
    refresh: bool,
    fields: Map<String, String>,
    #[serde(default)]
    compute: Set<String>,
    #[serde(default)]
    suggest: Set<String>,
    #[serde(default)]
    domains: Map<String, Codelist>,
    #[serde(default)]
    facts: Map<String, facts::Declarations>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Proposal {
    version: u32,
    workspace: String,
    template: String,
    sources: Vec<Group>,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Group {
    collection: String,
    datasets: Vec<String>,
}

#[derive(Serialize, Deserialize, PartialEq, Eq)]
struct Registration {
    files: files::Identity,
    content: String,
    schema: String,
}

#[derive(Default, Serialize, Deserialize)]
struct Active {
    revision: u64,
    epoch: u64,
    assets: Map<String, Registration>,
    #[serde(default, skip_serializing_if = "Map::is_empty")]
    grants: Map<String, Grant>,
}

fn encode<T: Serialize>(value: &T) -> Result<String> {
    serde_json::to_string(value).map_err(|_| Error::Unavailable)
}

impl Active {
    fn load(tx: &Transaction<'_>) -> Result<Self> {
        let raw: Option<String> = tx
            .query_row(
                "SELECT snapshot FROM ws.activations ORDER BY revision DESC LIMIT 1",
                [],
                |r| r.get(0),
            )
            .optional()?;
        raw.map(|s| serde_json::from_str(&s).map_err(|_| Error::Unavailable))
            .transpose()
            .map(Option::unwrap_or_default)
    }
}

fn read(ctx: &Context<'_>) -> Result<(Assignment, String)> {
    let (a, digest) = if ctx.cfg.organization {
        organization::read(ctx)?
    } else {
        let file = if ctx.grant.ok_or(Error::Denied)?.review {
            "candidate.toml"
        } else {
            "assignment.toml"
        };
        let a: Assignment =
            config_file(&ctx.workspace.join(file), ctx.uid).map_err(|_| Error::Denied)?;
        let digest = hash(encode(&a)?.as_bytes());
        (a, digest)
    };
    if ctx.workspace.file_name().and_then(|s| s.to_str()) != Some(a.workspace.as_str())
        || !component(&a.template)
        || a.epoch == 0
        || a.epoch > i64::MAX as u64
        || a.expires.is_some_and(|e| {
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_or(true, |d| d.as_secs() >= e)
        })
    {
        return Err(Error::Denied);
    }
    let mut ids = Set::new();
    if a.datasets
        .keys()
        .chain(a.planned.keys())
        .any(|id| !component(id) || !ids.insert(id.to_ascii_uppercase()))
    {
        return Err(Error::Denied);
    }

    Ok((a, digest))
}

pub(super) struct Guard {
    assignment: Assignment,
    digest: String,
    // Pin every source used by a response, including both ends of links.
    checked: Set<String>,
    inventory: Option<String>,
    review: Option<(String, Registration)>,
}

impl Guard {
    // The revocation fence is independent of a later proposal transaction.
    // A failed apply cannot resurrect the preceding authority.
    pub fn enter(ctx: &Context<'_>, db: &mut Connection) -> Result<Option<Self>> {
        let Some(g) = ctx.grant else { return Ok(None) };
        let tx = db.transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)?;
        let last: Option<(u64, String)> = tx
            .query_row(
                "SELECT epoch,digest FROM ws.authority ORDER BY epoch DESC LIMIT 1",
                [],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .optional()?;
        if !ctx.cfg.organization
            && tx
                .prepare("SELECT 1 FROM organization_versions LIMIT 1")?
                .exists([])?
        {
            return Err(Error::Denied);
        }
        if !g.managed && !ctx.cfg.organization {
            if last.is_some() || g.review {
                return Err(Error::Denied);
            }
            return Ok(None);
        }
        if g.register || g.policy || g.receipt || ctx.cfg.audit_admin || !cfg!(unix) {
            return Err(Error::Denied);
        }
        let (a, digest) = read(ctx)?;
        if let Some(org) = &a.organization {
            let highest: Option<(u64, String)> = tx
                .query_row(
                    "SELECT epoch,digest FROM organization_versions ORDER BY epoch DESC LIMIT 1",
                    [],
                    |r| Ok((r.get(0)?, r.get(1)?)),
                )
                .optional()?;
            if highest
                .is_some_and(|(n, prior)| n > a.epoch || (n == a.epoch && prior != org.digest))
            {
                return Err(Error::Denied);
            }
            // Persist the global fence even if this individual workspace
            // cannot be activated. Another study must not see a rollback.
            tx.execute(
                "INSERT OR IGNORE INTO organization_versions(epoch,digest) VALUES(?,?)",
                params![a.epoch, org.digest],
            )?;
        }
        let incompatible = match last {
            Some((n, previous)) => n > a.epoch || (n == a.epoch && previous != digest),
            None => tx.prepare("SELECT 1 FROM ws.history LIMIT 1")?.exists([])?,
        };
        if incompatible {
            tx.commit()?;
            return Err(Error::Denied);
        }
        if !g.review {
            tx.execute(
                "INSERT OR IGNORE INTO ws.authority(epoch,digest) VALUES(?,?)",
                params![a.epoch, digest],
            )?;
        }
        tx.commit()?;
        Ok(Some(Self {
            assignment: a,
            digest,
            checked: Set::new(),
            inventory: None,
            review: None,
        }))
    }

    fn verify_policy(&self, ctx: &Context<'_>, tx: &Transaction<'_>) -> Result<()> {
        let cfg: Config =
            config_file(&ctx.root.join("config.toml"), ctx.uid).map_err(|_| Error::Denied)?;
        if &cfg != ctx.cfg || read(ctx)?.1 != self.digest {
            return Err(Error::Denied);
        }
        if let Some(org) = &self.assignment.organization {
            let latest: String = tx.query_row(
                "SELECT digest FROM organization_versions ORDER BY epoch DESC LIMIT 1",
                [],
                |r| r.get(0),
            )?;
            if latest != org.digest {
                return Err(Error::Denied);
            }
        }
        if !ctx.cfg.organization
            && tx
                .prepare("SELECT 1 FROM organization_versions LIMIT 1")?
                .exists([])?
        {
            return Err(Error::Denied);
        }
        if !ctx.grant.ok_or(Error::Denied)?.review {
            let mut latest = tx.prepare(
                "SELECT 1 FROM ws.authority
                WHERE epoch=(SELECT MAX(epoch) FROM ws.authority) AND digest=?",
            )?;
            if !latest.exists([&self.digest])? {
                return Err(Error::Denied);
            }
        }
        Ok(())
    }

    fn available(&self, ctx: &Context<'_>) -> Result<Vec<Group>> {
        if let Some(org) = &self.assignment.organization {
            return Ok(org.available(ctx));
        }
        let mut groups = Map::<String, Vec<String>>::new();
        for (id, g) in &self.assignment.datasets {
            if files::resolve(ctx, id, g).is_ok() {
                groups
                    .entry(g.collection.clone())
                    .or_default()
                    .push(id.clone());
            }
        }
        Ok(groups
            .into_iter()
            .map(|(collection, datasets)| Group {
                collection,
                datasets,
            })
            .collect())
    }

    fn verify_asset(
        &self,
        ctx: &Context<'_>,
        tx: &Transaction<'_>,
        active: &Active,
        id: &str,
    ) -> Result<()> {
        if active.epoch != self.assignment.epoch {
            return Err(Error::Denied);
        }
        let asset = active.assets.get(id).ok_or(Error::Denied)?;
        let g = self.assignment.datasets.get(id).ok_or(Error::Denied)?;
        let record = store::current(tx, id)?.ok_or(Error::Denied)?;
        if files::resolve(ctx, id, g)?.identity != asset.files
            || record.policy_version != active.epoch
            || record.source.content != asset.content
        {
            return Err(Error::Denied);
        }
        record.source.verify().map_err(|_| Error::Denied)
    }

    pub fn finish(&self, ctx: &Context<'_>, tx: &Transaction<'_>) -> Result<()> {
        let active = Active::load(tx)?;
        for id in &self.checked {
            self.verify_asset(ctx, tx, &active, id)?
        }
        if let Some(expected) = &self.inventory
            && &encode(&self.available(ctx)?)? != expected
        {
            return Err(Error::Denied);
        }
        if let Some((id, expected)) = &self.review
            && files::inspect(ctx, id, &self.assignment.datasets[id])?.1 != *expected
        {
            return Err(Error::Denied);
        }
        self.verify_policy(ctx, tx)
    }

    pub fn evaluate(
        &mut self,
        ctx: &Context<'_>,
        tx: &Transaction<'_>,
        cmd: &Command,
        event: &mut Event<'_>,
        route: &Path,
    ) -> Result<Approved> {
        self.verify_policy(ctx, tx)?;
        let active = Active::load(tx)?;
        if let Some(org) = &self.assignment.organization {
            if active.epoch == self.assignment.epoch {
                self.assignment.datasets = active.grants.clone();
            }
            if let Command::Review { dataset } = cmd
                && ctx.grant.ok_or(Error::Denied)?.review
            {
                self.assignment
                    .datasets
                    .insert(dataset.clone(), org.compile(ctx, dataset)?);
            }
        }
        let a = &self.assignment;
        event.evidence.dependency_hash = Some(self.digest.clone());
        event.evidence.policy_version = Some(a.epoch);
        if ctx.grant.ok_or(Error::Denied)?.review {
            return match cmd {
                Command::Review { dataset } => {
                    let g = a.datasets.get(dataset).ok_or(Error::Denied)?;
                    let (source, registration) = files::inspect(ctx, dataset, g)?;
                    let mut report =
                        profile::review(&source, &a.limits, &registration, &active, dataset, g)?;
                    report["previous_policy"] =
                        serde_json::json!(store::current(tx, dataset)?.map(|r| r.policy));
                    report["assignment_digest"] = serde_json::json!(self.digest);
                    report["version_conflicts"] = serde_json::json!(g.conflicts(tx, dataset)?);
                    report["epoch"] = serde_json::json!(a.epoch);
                    report["template"] = serde_json::json!(a.template);
                    report["proposed_definitions"] = serde_json::json!(g.facts);
                    report["proposed_domains"] = serde_json::json!(g.domains);
                    // Reinspect the proposal even when no active revision exists.
                    if files::resolve(ctx, dataset, g)?.identity != registration.files {
                        return Err(Error::Denied);
                    }
                    source.verify().map_err(|_| Error::Denied)?;
                    self.review = Some((dataset.clone(), registration));
                    Ok(Approved::Review { report })
                }
                _ => Err(Error::Denied),
            };
        }
        let Command::Data(op) = cmd else {
            return Err(Error::Denied);
        };
        use data::Command::*;
        let id = match op {
            Inventory {} => {
                let sources = self.available(ctx)?;
                self.inventory = Some(encode(&sources)?);
                return Ok(Approved::Inventory {
                    setup: a.organization.as_ref().map(|_| "initialize"),
                    base: active.revision,
                    epoch: a.epoch,
                    template: a.template.clone(),
                    sources,
                });
            }
            Initialize {
                base,
                epoch,
                datasets,
            }
            | Refresh {
                base,
                epoch,
                datasets,
            } => {
                if *base != active.revision || *epoch != a.epoch {
                    return Err(Error::Denied);
                }
                let org = self.assignment.organization.as_ref().ok_or(Error::Denied)?;
                if matches!(op, Refresh { .. })
                    && (!org.refresh_enabled()
                        || active.epoch != a.epoch
                        || datasets.iter().any(|id| !active.assets.contains_key(id)))
                {
                    return Err(Error::Denied);
                }
                for id in datasets {
                    self.checked.insert(id.clone());
                    self.assignment
                        .datasets
                        .insert(id.clone(), org.compile(ctx, id)?);
                }
                return self.activate(ctx, tx, active, event);
            }
            Apply {
                base,
                epoch,
                project,
            } => {
                if a.organization.is_some() || *base != active.revision || *epoch != a.epoch {
                    return Err(Error::Denied);
                }
                return self.apply(ctx, tx, active, project, event);
            }
            Discover {} | Lookup { .. } | Explain { .. } => {
                if active.epoch != a.epoch {
                    return Err(Error::Denied);
                }
                for name in active.assets.keys() {
                    if self.verify_asset(ctx, tx, &active, name).is_ok() {
                        self.checked.insert(name.clone());
                    }
                }
                return facts::answer(a, &self.checked, op);
            }
            Describe { dataset } | Validate { dataset, .. } => dataset.clone(),
            Query(q) if q.mode == data::Mode::Sync && q.output == data::Output::Reference => {
                let scope = query::Scope {
                    uid: ctx.uid,
                    workspace: &a.workspace,
                };
                query::Candidate::prepare(tx, scope, q)?.dataset
            }
            // Managed assignments never confer staging, polling or audit rights.
            _ => return Err(Error::Denied),
        };
        self.verify_asset(ctx, tx, &active, &id)?;
        self.checked.insert(id);
        ctx.evaluate(tx, cmd, event, route)
    }

    fn apply(
        &mut self,
        ctx: &Context<'_>,
        tx: &Transaction<'_>,
        active: Active,
        text: &str,
        event: &mut Event<'_>,
    ) -> Result<Approved> {
        let a = &self.assignment;
        let p: Proposal = toml::from_str(text).map_err(|_| Error::Invalid)?;
        if p.version != 1
            || p.workspace != a.workspace
            || p.template != a.template
            || p.sources.is_empty()
        {
            return Err(Error::Denied);
        }
        let mut groups = Set::new();
        for group in p.sources {
            if group.datasets.is_empty() || !groups.insert(group.collection.clone()) {
                return Err(Error::Denied);
            }
            for id in group.datasets {
                let g = a.datasets.get(&id).ok_or(Error::Denied)?;
                if g.collection != group.collection || !self.checked.insert(id) {
                    return Err(Error::Denied);
                }
            }
        }
        self.activate(ctx, tx, active, event)
    }

    fn activate(
        &self,
        ctx: &Context<'_>,
        tx: &Transaction<'_>,
        mut active: Active,
        event: &mut Event<'_>,
    ) -> Result<Approved> {
        let a = &self.assignment;
        let new_policy = active.epoch != a.epoch;
        if new_policy {
            active.assets.clear();
            active.grants.clear();
        }
        let mut changed = false;
        for id in &self.checked {
            let g = &a.datasets[id];
            let (source, registration) = files::inspect(ctx, id, g)?;
            if let Some(old) = active.assets.get(id) {
                if old == &registration {
                    continue;
                }
                if !g.refresh || old.schema != registration.schema {
                    return Err(Error::Denied);
                }
            }
            let policy = g.policy(&source)?;
            if !g.conflicts(tx, id)?.is_empty() {
                return Err(Error::Denied);
            }
            for (field, domain) in &g.domains {
                tx.execute("INSERT OR IGNORE INTO ws.released_domains(dataset,field,version,digest) VALUES(?,?,?,?)",
                    params![id,field,domain.version(),hash(encode(domain)?.as_bytes())])?;
            }
            let n = store::current(tx, id)?.map_or(1, |r| r.revision + 1);
            let record = store::Revision {
                source,
                policy,
                registration: n,
                policy_version: a.epoch,
                revision: n,
            };
            store::insert(
                tx,
                id,
                &record,
                ctx.uid,
                &self.digest,
                &format!("{}:{}", event.event_id, id),
            )?;
            active.assets.insert(id.clone(), registration);
            if a.organization.is_some() {
                active.grants.insert(id.clone(), g.clone());
            }
            changed = true;
        }
        if changed {
            active.epoch = a.epoch;
            active.revision += 1;
            tx.execute(
                "INSERT INTO ws.activations(revision,epoch,snapshot,event,uid) VALUES(?,?,?,?,?)",
                params![
                    active.revision,
                    a.epoch,
                    encode(&active)?,
                    event.event_id,
                    ctx.uid
                ],
            )?;
        }
        event.evidence.registration_version = Some(active.revision);
        Ok(Approved::Activation {
            revision: active.revision,
            epoch: a.epoch,
        })
    }
}

impl Grant {
    // Reissuing a different code list under an old version breaks validation
    // provenance, even if another version intervened.
    fn conflicts(&self, tx: &Transaction<'_>, id: &str) -> Result<Vec<&str>> {
        let mut previous = tx.prepare(
            "SELECT 1 FROM ws.released_domains
            WHERE dataset=? AND field=? AND version=? AND digest<>?",
        )?;
        let mut conflicts = Vec::new();
        for (field, domain) in &self.domains {
            if previous.exists(params![
                id,
                field,
                domain.version(),
                hash(encode(domain)?.as_bytes())
            ])? {
                conflicts.push(field.as_str());
            }
        }
        Ok(conflicts)
    }

    fn policy(&self, source: &super::source::Source) -> Result<Policy> {
        let policy = Policy {
            visible: true,
            metadata: self.fields.keys().cloned().collect(),
            compute: self.compute.clone(),
            codelists: self
                .domains
                .iter()
                .map(|(k, d)| (k.clone(), d.version().to_string()))
                .collect(),
            ..Default::default()
        };
        if !policy.compute.is_subset(&policy.metadata) || !self.suggest.is_subset(&policy.metadata)
        {
            return Err(Error::Denied);
        }
        policy.validate(source)?;
        Ok(policy)
    }
}
