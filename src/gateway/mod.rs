// One authenticated enrollment per private process. Record only a fixed
// checkpoint name. Ordinary builds have no observer or diagnostic output.
#[cfg(all(
    feature = "private-qualification",
    any(target_os = "linux", target_os = "macos")
))]
thread_local! {
    static ENROLLMENT_STAGE: std::cell::Cell<&'static str> = const { std::cell::Cell::new("initialize") };
}
macro_rules! enrollment_stage {
    ($stage:literal) => {
        #[cfg(all(
            feature = "private-qualification",
            any(target_os = "linux", target_os = "macos")
        ))]
        crate::gateway::ENROLLMENT_STAGE.set($stage);
    };
}

mod audit;
mod config;
mod data;
mod managed;
mod principal;
mod query;
mod readable;
mod schema;
mod source;
mod store;
mod tasks;

use audit::{Event, Evidence, Journal, hash};
use config::{Config, Grants, component, config_file, owned, private_dir};
#[cfg(all(test, unix))]
use nix::unistd::User;
use principal::Principal;
use rusqlite::{Transaction, TransactionBehavior};
use serde::{Deserialize, Serialize};
use source::{Binding, Policy};
use std::{
    ffi::OsString,
    io::{Read, Write},
    path::{Path, PathBuf},
};

type Result<T> = std::result::Result<T, Error>;

#[derive(Clone, Copy)]
enum Error {
    Invalid,
    Version,
    Denied,
    Unavailable,
}
impl From<std::io::Error> for Error {
    fn from(_: std::io::Error) -> Self {
        Self::Unavailable
    }
}
impl From<rusqlite::Error> for Error {
    fn from(_: rusqlite::Error) -> Self {
        Self::Unavailable
    }
}

impl Error {
    fn public(self) -> (&'static str, u8) {
        match self {
            Self::Invalid => ("invalid_request", 2),
            Self::Version => ("unsupported_version", 2),
            Self::Denied => ("denied", 3),
            Self::Unavailable => ("unavailable", 1),
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Envelope<C> {
    version: u32,
    command: C,
    request_id: Option<String>,
    session_id: Option<String>,
}

type Request = Envelope<Command>;

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
enum Command {
    #[serde(skip)]
    Data(data::Command),
    Review {
        dataset: String,
    },
    Register {
        dataset: String,
        base: u64,
        reason: String,
    },
    ActivatePolicy {
        dataset: String,
        base: u64,
        reason: String,
    },
    Status {
        dataset: String,
    },
    ActivateAudit {
        base: u64,
        reason: String,
    },
}

impl Command {
    fn name(&self) -> &'static str {
        match self {
            Self::Data(op) => match op {
                data::Command::OpenAsyncSession {} => "open_async_session",
                data::Command::RenewAsyncSession { .. } => "renew_async_session",
                data::Command::EndAsyncSession { .. } => "end_async_session",
                data::Command::Inventory {} => "inventory",
                data::Command::Initialize { .. } => "initialize",
                data::Command::Refresh { .. } => "refresh",
                data::Command::Apply { .. } => "apply",
                data::Command::Explain { .. } => "explain",
                data::Command::Lookup { .. } => "lookup",
                data::Command::Discover {} => "discover",
                data::Command::Describe { .. } => "describe",
                data::Command::Validate { .. } => "validate",
                data::Command::Query(_) => "query",
                data::Command::Expose { .. } => "expose",
                data::Command::Audit { .. } => "audit",
            },
            Self::Review { .. } => "review",
            Self::Register { .. } => "register",
            Self::ActivatePolicy { .. } => "activate_policy",
            Self::Status { .. } => "status",
            Self::ActivateAudit { .. } => "activate_audit",
        }
    }
}

#[derive(Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
enum Approved {
    Inventory {
        #[serde(skip_serializing_if = "Option::is_none")]
        setup: Option<&'static str>,
        base: u64,
        epoch: u64,
        template: String,
        sources: Vec<managed::Group>,
    },
    Activation {
        revision: u64,
        epoch: u64,
    },
    Explanation {
        fact: serde_json::Value,
    },
    Matches {
        facts: Vec<serde_json::Value>,
    },
    Review {
        report: serde_json::Value,
    },
    Validation(query::Validation),
    Exposure {
        columns: Vec<String>,
        rows: Vec<Vec<serde_json::Value>>,
    },
    Session {
        async_session: String,
    },
    Task {
        task_id: String,
    },
    Pending,
    Audit {
        decision: String,
    },
    Handle {
        handle: String,
    },
    Discovery {
        datasets: Vec<String>,
    },
    Description {
        fields: Vec<schema::DisclosedField>,
        #[serde(skip_serializing_if = "Option::is_none")]
        dataset_label_availability: Option<schema::Availability>,
    },
    Acknowledged,
    Revision {
        revision: u64,
        registration_version: u64,
        policy_version: u64,
        source_version: String,
    },
    AuditRoute {
        revision: u64,
    },
}

#[derive(Clone, Copy)]
enum Interface {
    Admin,
    Data,
}

fn parse(input: impl Read, interface: Interface) -> Result<Request> {
    let request = match interface {
        Interface::Admin => parse_envelope(input)?,
        Interface::Data => {
            let r: Envelope<data::Command> = parse_envelope(input)?;
            if !r.command.valid() {
                return Err(Error::Invalid);
            }
            Request {
                version: r.version,
                command: Command::Data(r.command),
                request_id: r.request_id,
                session_id: r.session_id,
            }
        }
    };
    if [&request.request_id, &request.session_id]
        .into_iter()
        .flatten()
        .any(|s| s.len() > 256)
    {
        return Err(Error::Invalid);
    }
    Ok(request)
}

fn parse_envelope<C: serde::de::DeserializeOwned>(input: impl Read) -> Result<Envelope<C>> {
    let mut bytes = Vec::new();
    input
        .take(super::REQUEST_LIMIT + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() as u64 > super::REQUEST_LIMIT {
        return Err(Error::Invalid);
    }
    let request: Envelope<C> = serde_json::from_slice(&bytes).map_err(|_| Error::Invalid)?;
    if request.version != 1 {
        return Err(Error::Version);
    }
    Ok(request)
}

fn reason_ok(reason: &str) -> Result<()> {
    if reason.trim().is_empty() || reason.len() > 2048 {
        return Err(Error::Invalid);
    }
    Ok(())
}

struct Context<'a> {
    root: &'a Path,
    workspace: PathBuf,
    cfg: &'a Config,
    grant: Option<&'a Grants>,
    uid: Principal,
}

impl Context<'_> {
    fn evaluate(
        &self,
        tx: &Transaction<'_>,
        cmd: &Command,
        event: &mut Event<'_>,
        route: &Path,
    ) -> Result<Approved> {
        let grant = self.grant.ok_or(Error::Denied)?;
        if let Command::Data(op) = cmd {
            return match op {
                data::Command::Discover {} => Ok(Approved::Discovery {
                    datasets: store::visible_ids(tx)?,
                }),
                data::Command::Describe { dataset } | data::Command::Validate { dataset, .. } => {
                    event.evidence.dataset_hash = Some(hash(dataset.as_bytes()));
                    let record = store::current(tx, dataset)?
                        .filter(|r| r.policy.visible)
                        .ok_or(Error::Denied)?;
                    event.evidence.record_version(&record);
                    if let data::Command::Validate {
                        equals, columns, ..
                    } = op
                    {
                        let plan = query::Plan {
                            equals: equals.clone(),
                            columns: columns.clone(),
                            inherited: Vec::new(),
                        };
                        return plan.validate(&record).map(Approved::Validation);
                    }
                    description(&record)
                }
                data::Command::Query(q) => tasks::query(self, tx, q, event),
                data::Command::OpenAsyncSession {} => tasks::open(self, tx, event),
                data::Command::RenewAsyncSession { async_session } => {
                    tasks::renew(self, tx, event, async_session)
                }
                data::Command::EndAsyncSession { async_session } => {
                    tasks::end(self, tx, event, async_session)
                }
                data::Command::Expose {
                    task_id: Some(id), ..
                } => tasks::collect(self, tx, event, id),
                data::Command::Audit { event: id } => audit::read(tx, route, self, event, id),
                _ => Err(Error::Denied),
            };
        }
        if let Command::ActivateAudit { base, reason } = cmd {
            if !self.cfg.audit_admin {
                return Err(Error::Denied);
            }
            reason_ok(reason)?;
            let (version, _) = store::route(tx, self.root)?;
            if *base != version {
                return Err(Error::Denied);
            }
            let candidate = self
                .cfg
                .audit
                .path
                .clone()
                .unwrap_or_else(|| self.root.join("audit/events.jsonl"));
            if candidate == route {
                return Err(Error::Denied);
            }
            let mut destination = Journal::open(&candidate)?;
            destination.append(event, "destination_check")?;
            store::set_route(
                tx,
                version + 1,
                route,
                &candidate,
                self.uid,
                reason,
                &event.event_id,
            )?;
            return Ok(Approved::AuditRoute {
                revision: version + 1,
            });
        }
        let id = match cmd {
            Command::Register { dataset, .. } if grant.register => dataset,
            Command::ActivatePolicy { dataset, .. } if grant.policy => dataset,
            Command::Status { dataset } if grant.receipt => dataset,
            _ => return Err(Error::Denied),
        };
        if !super::valid_dataset(id) {
            return Err(Error::Invalid);
        }
        event.evidence.dataset_hash = Some(hash(id.as_bytes()));
        let current = store::current(tx, id)?;
        if let Some(active) = &current {
            event.evidence.record_version(active);
        }
        let revision = current.as_ref().map_or(0, |r| r.revision);
        let registration = current.as_ref().map_or(0, |r| r.registration);
        let policy_version = current.as_ref().map_or(0, |r| r.policy_version);
        let (record, reason) = match cmd {
            Command::Register { base, reason, .. } => {
                reason_ok(reason)?;
                if *base != revision {
                    return Err(Error::Denied);
                }
                let source = Binding::proposed(&self.workspace, self.uid, id)?
                    .inspect()
                    .map_err(|_| Error::Denied)?;
                let policy = if current.is_some() {
                    Policy::default()
                } else {
                    Policy::defaults(&source)
                };
                (
                    store::Revision {
                        source,
                        policy,
                        registration: registration + 1,
                        policy_version: policy_version + 1,
                        revision: revision + 1,
                    },
                    Some(reason),
                )
            }
            Command::ActivatePolicy { base, reason, .. } => {
                reason_ok(reason)?;
                if *base != revision {
                    return Err(Error::Denied);
                }
                let mut r = current.ok_or(Error::Denied)?;
                let fresh = r
                    .source
                    .binding
                    .clone()
                    .inspect()
                    .map_err(|_| Error::Denied)?;
                if fresh.content != r.source.content || fresh.columns != r.source.columns {
                    return Err(Error::Denied);
                }
                let policy = Policy::proposed(&self.workspace, self.uid, id)?;
                policy.validate(&r.source)?;
                r.policy = policy;
                r.revision += 1;
                r.policy_version += 1;
                (r, Some(reason))
            }
            Command::Status { .. } => (current.ok_or(Error::Denied)?, None),
            _ => return Err(Error::Denied),
        };
        if let Some(reason) = reason {
            store::insert(tx, id, &record, self.uid, reason, &event.event_id)?;
        }
        event.evidence.record_version(&record);
        if !grant.receipt {
            return Ok(Approved::Acknowledged);
        }
        Ok(Approved::Revision {
            revision: record.revision,
            registration_version: record.registration,
            policy_version: record.policy_version,
            source_version: record.source.content,
        })
    }
}

fn reply(approved: Result<Approved>) -> (Vec<u8>, u8, &'static str) {
    let (body, status, kind) = match approved {
        Ok(value) => {
            let kind = match value {
                Approved::Session { .. } => "session",
                Approved::Exposure { .. } => "exposure",
                Approved::Task { .. } => "task",
                Approved::Audit { .. } => "audit",
                Approved::Pending => "pending",
                Approved::Handle { .. } => "handle",
                Approved::Discovery { .. } => "discovery",
                Approved::Description { .. } => "description",
                Approved::Inventory { .. } => "inventory",
                Approved::Activation { .. } => "activation",
                Approved::Explanation { .. } => "explanation",
                Approved::Matches { .. } => "matches",
                Approved::Review { .. } => "review",
                Approved::Validation(_) => "validation",
                Approved::Acknowledged => "acknowledged",
                Approved::Revision { .. } => "revision",
                Approved::AuditRoute { .. } => "audit_route",
            };
            (serde_json::json!({"version":1,"result":value}), 0, kind)
        }
        Err(e) => {
            let (code, status) = e.public();
            (serde_json::json!({"version":1,"error":code}), status, code)
        }
    };
    let mut bytes = body.to_string().into_bytes();
    bytes.push(b'\n');
    (bytes, status, kind)
}

fn process(
    root: &Path,
    uid: Principal,
    workspace: Option<&str>,
    interface: Interface,
    input: impl Read,
    out: &mut impl Write,
) -> Result<u8> {
    let request = parse(input, interface);
    owned(root, uid, true)?;
    let cfg: Config = config_file(&root.join("config.toml"), uid)?;
    let configured = workspace.and_then(|w| cfg.workspaces.get(w).filter(|g| g.uid == uid));
    let workspaces = root.join("workspaces");
    let workspace_path = workspaces.join(workspace.unwrap_or_default());
    let context = Context {
        root,
        uid,
        workspace: workspace_path,
        cfg: &cfg,
        grant: configured,
    };
    let control = root.join("state");
    private_dir(&control, uid)?;
    private_dir(&root.join("audit"), uid)?;
    let mut db = store::open(&control)?;
    if configured.is_some() {
        owned(&workspaces, uid, true)?;
        owned(&context.workspace, uid, true)?;
        let state = context.workspace.join("state");
        private_dir(&state, uid)?;
        store::attach(&db, &state)?;
        tasks::sweep(
            &mut db,
            &state,
            query::Scope {
                uid,
                workspace: workspace.ok_or(Error::Denied)?,
            },
        )?;
    }
    // Commit the revocation fence independently, even if the journal is unavailable.
    // Carry policy denials through audited delivery without dispatching the request.
    let mut guard = managed::Guard::enter(&context, &mut db);
    if let Err(e) = guard
        && !matches!(e, Error::Denied)
    {
        return Err(e);
    }
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    if configured.is_some()
        && matches!(guard, Ok(None))
        && tx
            .prepare(
                "SELECT 1 FROM ws.authority UNION ALL SELECT 1 FROM organization_versions LIMIT 1",
            )?
            .exists([])?
    {
        guard = Err(Error::Denied);
    }
    let (_, path) = store::route(&tx, root)?;
    let proposed_path = cfg
        .audit
        .path
        .clone()
        .unwrap_or_else(|| root.join("audit/events.jsonl"));
    if proposed_path != path
        && !matches!(
            &request,
            Ok(Request {
                command: Command::ActivateAudit { .. },
                ..
            })
        )
    {
        return Err(Error::Unavailable);
    }
    let mut journal = Journal::open(&path)?;
    let parsed = request.as_ref().ok();
    let mut event = Event {
        event_id: uuid::Uuid::new_v4().to_string(),
        uid,
        workspace: workspace.filter(|_| configured.is_some()),
        op: parsed.map_or("invalid", |r| r.command.name()),
        request_hash: parsed
            .and_then(|r| r.request_id.as_ref())
            .map(|s| hash(s.as_bytes())),
        session_hash: parsed
            .and_then(|r| r.session_id.as_ref())
            .map(|s| hash(s.as_bytes())),
        evidence: Evidence::default(),
        scope: match interface {
            Interface::Admin => "administrative_metadata",
            Interface::Data => "dataset_metadata",
        },
        transform: "none",
        response_category: "pending",
        decision: "pending",
        payload_sha256: String::new(),
    };
    let ending = matches!(
        &request,
        Ok(Request {
            command: Command::Data(data::Command::EndAsyncSession { .. }),
            ..
        })
    );
    let outcome = match (&mut guard, &request) {
        (Err(e), _) => Err(*e),
        (_, Err(e)) => Err(*e),
        (Ok(Some(g)), Ok(req)) => g.evaluate(&context, &tx, &req.command, &mut event, &path),
        (Ok(None), Ok(req)) => context.evaluate(&tx, &req.command, &mut event, &path),
    };
    let (bytes, status, kind) = reply(outcome);
    event.decision = if status == 0 { "allow" } else { "deny" };
    event.response_category = kind;
    event.payload_sha256 = hash(&bytes);
    let delivery = journal.deliver(&event, &bytes, status, out, || {
        if status == 0 {
            if let Ok(Request {
                command: Command::Data(op),
                ..
            }) = &request
            {
                tasks::before_delivery(&context, &tx, &event, op)?;
            }
            if let Ok(Some(g)) = guard {
                g.finish(&context, &tx)?;
            }
            tx.commit()?;
        } else {
            tx.rollback()?;
        }
        Ok(())
    });
    if ending && status == 0 {
        let _ = tasks::sweep(
            &mut db,
            &context.workspace.join("state"),
            query::Scope {
                uid,
                workspace: workspace.ok_or(Error::Denied)?,
            },
        );
    }
    if matches!(delivery, Err(Error::Denied)) {
        let (bytes, status, kind) = reply(Err(Error::Denied));
        event.event_id = uuid::Uuid::new_v4().to_string();
        event.response_category = kind;
        event.decision = "deny";
        event.payload_sha256 = hash(&bytes);
        return journal.deliver(&event, &bytes, status, out, || Ok(()));
    }
    delivery
}

// Enrollment checks the exact same disclosure projection as a description
// request. Neither route can infer a definition or a grant from observations.
fn description(record: &store::Revision) -> Result<Approved> {
    if !record.policy.visible {
        return Err(Error::Denied);
    }
    let schema = record.source.current_schema()?;
    Ok(Approved::Description {
        fields: schema
            .fields
            .into_iter()
            .filter_map(|field| {
                let codelist = record.source.binding.codelist(&field.name);
                field.disclose(&record.policy, codelist)
            })
            .collect(),
        dataset_label_availability: record
            .policy
            .dataset_label_availability
            .then_some(schema.label_status),
    })
}

pub fn cli(args: Vec<OsString>, input: impl Read, out: impl Write) -> u8 {
    #[cfg(all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    ))]
    if !cfg!(test) {
        return v2::installed::worker(&args);
    }
    ordinary(args, input, out)
}

fn ordinary(args: Vec<OsString>, input: impl Read, mut out: impl Write) -> u8 {
    if let [flag, workspace, verb, key] = args.as_slice()
        && flag == "--workspace"
        && verb == "worker"
    {
        let run = || -> Result<()> {
            let workspace = workspace
                .to_str()
                .filter(|s| component(s))
                .ok_or(Error::Denied)?;
            let key = key.to_str().ok_or(Error::Denied)?;
            let (uid, root) = principal::account()?;
            let scope = query::Scope { uid, workspace };
            let outcome = tasks::worker(&root, scope, key);
            tasks::worker_exit(&root, scope, key)?;
            outcome
        };
        return if run().is_ok() { 0 } else { 1 };
    }
    if let [flag, id, verb, ..] = args.as_slice()
        && flag == "--workspace"
        && verb != "admin"
    {
        let bytes = readable::request(&args[2..], input).unwrap_or_default();
        return cli(vec![flag.clone(), id.clone()], bytes.as_slice(), out);
    }
    let (id, interface) = match args.as_slice() {
        [flag, id, verb] if flag == "--workspace" && verb == "admin" => {
            (id.to_str(), Interface::Admin)
        }
        [flag, id] if flag == "--workspace" => (id.to_str(), Interface::Data),
        _ => (None, Interface::Admin),
    };
    let workspace = id.filter(|id| component(id));
    let result = (|| {
        let (uid, root) = principal::account()?;
        process(&root, uid, workspace, interface, input, &mut out)
    })();
    match result {
        Ok(code) => code,
        Err(e) => {
            let (bytes, code, _) = reply(Err(e));
            if out.write_all(&bytes).and_then(|_| out.flush()).is_ok() {
                code
            } else {
                1
            }
        }
    }
}

#[cfg(test)]
mod tests;

#[cfg(any(
    test,
    all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    )
))]
mod v2;
