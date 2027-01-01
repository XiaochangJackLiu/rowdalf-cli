//! Entry point for a separately built synthetic qualification installation.
//! Every command requires an authenticated supervisor. The private build
//! has no fallback to the ordinary workspace, worker or admin interfaces.
mod channel;
mod process;

use super::{
    Failure, Result,
    controller::{Invocation, Session},
    engine::Bounds,
    ledger::{self, Anchor, Approval, Head, Ledger, Ticket},
    policy::{Assurance, Binding, Finding, Summary},
};
use crate::gateway::{
    self, Config, Context, Event, Evidence, Interface, Journal, Principal, component, config_file,
    hash,
    managed::{Guard, Snapshot},
    owned, private_dir, store,
};
use channel::{Channel, Signed};
use nix::{
    sys::resource::{UsageWho, getrusage},
    unistd::Uid,
};
use rusqlite::{Transaction, TransactionBehavior};
use serde::{Deserialize, Serialize};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::{
    ffi::OsString,
    fs::File,
    io::{self, Read},
    path::{Path, PathBuf},
    time::{Instant, SystemTime, UNIX_EPOCH},
};

impl From<io::Error> for Failure {
    fn from(_: io::Error) -> Self {
        Self::Unavailable
    }
}
impl From<gateway::Error> for Failure {
    fn from(e: gateway::Error) -> Self {
        match e {
            gateway::Error::Unavailable => Self::Unavailable,
            _ => Self::Denied,
        }
    }
}

fn now() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(u64::MAX)
}

fn fingerprint(path: &Path, limit: u64) -> Result<String> {
    let file = File::open(path)?;
    let mut h = Sha256::new();
    if io::copy(&mut file.take(limit + 1), &mut h)? > limit {
        return Err(Failure::Limit);
    }
    Ok(format!("{:x}", h.finalize()))
}

fn peak_bytes() -> Result<usize> {
    let peak = getrusage(UsageWho::RUSAGE_SELF)
        .map_err(|_| Failure::Unavailable)?
        .max_rss();
    let unit = if cfg!(target_os = "linux") { 1024 } else { 1 };
    usize::try_from(peak)
        .ok()
        .and_then(|n| n.checked_mul(unit))
        .filter(|n| *n > 0)
        .ok_or(Failure::Unavailable)
}

fn memory(limit: usize) -> Result<()> {
    if peak_bytes()? > limit {
        return Err(Failure::Limit);
    }
    Ok(())
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Deployment {
    uid: u32,
    working_bytes: usize,
    root: PathBuf,
    enrollment: String,
    inventory: String,
    // Optional digest of independently published teaching material.
    // A discrepancy prevents enrollment. No metadata leaves this worker.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    catalog_digest: Option<String>,
    config: String,
    organization: String,
    clinical: String,
    fixture: String,
    content: String,
    binding: Binding,
    assurance: Assurance,
    expires: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    assessment: Option<Assessment>,
}

// A private, supervised synthetic exercise. Its identity is included in
// enrollment and every later authority check. The controller separately
// verifies the independent operator record before signing a challenge.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Assessment {
    protocol: String,
    confirmation: String,
    attempt: String,
    recipient: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "snake_case")]
enum Operation {
    Enroll,
    Submit,
    ExerciseAdverseEvents,
    ExerciseAncestor(u8),
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Dispatch {
    operation: Operation,
    deployment: Deployment,
    head: Head,
    // The external adapter persists this ticket before first dispatch.
    ticket: Option<Ticket>,
    request: Option<String>,
    review: Option<Signed>,
    // Private negative controls can only interrupt or further restrict.
    interrupt: bool,
    #[cfg(target_os = "macos")]
    #[serde(default)]
    allocation_abort: bool,
}

impl Dispatch {
    fn check_assessment(&self, enabled: bool) -> Result<()> {
        let Some(a) = &self.deployment.assessment else {
            return if enabled {
                Err(Failure::Denied)
            } else {
                Ok(())
            };
        };
        let digest = |s: &str| {
            s.len() == 64
                && s.bytes()
                    .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
                && s.bytes().any(|b| b != b'0')
        };
        let id = |s: &str| {
            uuid::Uuid::parse_str(s).is_ok_and(|v| v.get_version_num() == 4 && v.to_string() == s)
        };
        let d = &self.deployment;
        if !enabled
            || !digest(&a.protocol)
            || !digest(&a.confirmation)
            || !id(&a.attempt)
            || !id(&a.recipient)
            || a.attempt == a.recipient
            || d.assurance.review_available
            || d.assurance.prior_terms.is_some()
            || d.binding.dataset != "ADLB"
            || d.fixture != "adlb.json"
            || d.catalog_digest.is_none()
            || self.review.is_some()
            || self.interrupt
        {
            return Err(Failure::Denied);
        }
        #[cfg(target_os = "macos")]
        if self.allocation_abort {
            return Err(Failure::Denied);
        }
        match (&self.operation, &self.ticket, &self.request) {
            (Operation::Enroll, None, None) => Ok(()),
            (Operation::Submit, Some(t), Some(_))
                if t.conversation == a.attempt && t.recipient == a.recipient =>
            {
                Ok(())
            }
            _ => Err(Failure::Denied),
        }
    }
}

impl Deployment {
    fn identity(&self, workspace: &str) -> Result<Principal> {
        let uid = Uid::effective().as_raw();
        if uid != self.uid
            || !self.root.is_absolute()
            || self.root.canonicalize()? != self.root
            || self.binding.workspace != workspace
            || !component(workspace)
            || !component(&self.binding.dataset)
            || !component(&self.binding.collection)
            || self.enrollment.is_empty()
            || self.inventory
                != match &self.assurance.prior_terms {
                    Some(prior) => ledger::digest(&json!(prior))?,
                    None => hash(b"rowdalf-v2/empty-synthetic-inventory"),
                }
            || !channel::admitted(&self.content, self.assessment.is_some())
        {
            return Err(Failure::Denied);
        }
        let uid = Principal::Uid(uid);
        owned(&self.root, uid, true)?;
        Ok(uid)
    }

    fn check(&self, uid: Principal, member_bytes: u64) -> Result<()> {
        if self.expires <= now() {
            return Err(Failure::Stale);
        }
        let b = &self.binding;
        for (name, want) in [
            ("config.toml", &self.config),
            ("organization.toml", &self.organization),
            ("clinical.toml", &self.clinical),
        ] {
            let path = self.root.join(name);
            owned(&path, uid, false)?;
            if fingerprint(&path, 1 << 20)? != *want {
                return Err(Failure::Stale);
            }
        }
        let Some((stem, extension)) = self.fixture.split_once('.') else {
            return Err(Failure::Denied);
        };
        if !stem.eq_ignore_ascii_case(&b.dataset)
            || !matches!(extension, "json" | "xpt" | "rds" | "sas7bdat")
        {
            return Err(Failure::Denied);
        }
        let mut path = self.root.clone();
        for part in ["workspaces", &b.workspace, "collections", &b.collection] {
            path.push(part);
            owned(&path, uid, true)?;
        }
        path.push(&self.fixture);
        owned(&path, uid, false)?;
        if fingerprint(&path, member_bytes)? != self.content {
            return Err(Failure::Stale);
        }
        Ok(())
    }

    fn snapshot(&self, snap: &Snapshot) -> Result<String> {
        let b = &self.binding;
        if &snap.policy.binding != b || self.content != snap.record.source.content {
            return Err(Failure::Stale);
        }
        // Stable across caller names, aliases and process restarts. Match the
        // complete authority separately, including workspace and registration.
        ledger::digest(&(
            &self.inventory,
            &b.family,
            &b.cut,
            &b.catalog,
            &b.schema,
            &b.dataset,
            &self.content,
        ))
    }
}

struct Live<'a> {
    channel: &'a mut Channel,
    deployment: &'a Deployment,
    started: Instant,
    bounds: Bounds,
    guard: &'a Guard,
    ctx: &'a Context<'a>,
    tx: &'a Transaction<'a>,
    journal: Journal,
    interrupt: bool,
    #[cfg(target_os = "macos")]
    allocation_abort: bool,
    restricted_ancestor: Option<u8>,
    recipient: &'a str,
    until: u64,
    handed: bool,
}

impl Anchor for Channel {
    fn advance(&mut self, previous: &Head, next: &Head) -> Result<()> {
        self.confirm(json!({"action":"advance","previous":previous,"next":next}))
    }
}

impl Anchor for Live<'_> {
    fn advance(&mut self, previous: &Head, next: &Head) -> Result<()> {
        self.channel.advance(previous, next)
    }
}

impl Live<'_> {
    fn current(&mut self) -> Result<()> {
        if now() >= self.until {
            return Err(Failure::Stale);
        }
        self.bounds.deadline(self.started)?;
        let valid = self
            .guard
            .finish(self.ctx, self.tx)
            .map_err(Failure::from)
            .and_then(|_| {
                self.deployment
                    .check(self.ctx.uid, self.bounds.source_bytes)
            });
        fence(self.channel, valid)?;
        memory(self.bounds.working_bytes)?;
        self.bounds.deadline(self.started)
    }
}

// A witnessed change invalidates the installation even if old files later
// return. This fence is under the same independent supervisor as the head.
fn fence<T>(channel: &mut Channel, result: Result<T>) -> Result<T> {
    if result.is_err() {
        channel.suspend()?;
    }
    result
}

impl Session for Live<'_> {
    fn restricted_ancestor(&self) -> Option<u8> {
        self.restricted_ancestor
    }
    fn suspend(&mut self) -> Result<()> {
        self.channel.suspend()
    }
    fn now(&self) -> u64 {
        now()
    }
    fn verify(&mut self, head: &Head, phase: &str, payload: Option<&[u8]>) -> Result<()> {
        self.current()?;
        self.channel.confirm(
            json!({"action":"verify","phase":phase,"head":head,"wire":payload.map(hash), "recipient":self.recipient, "until":self.until}),
        )?;
        self.current()
    }
    fn result(&mut self, head: &Head, candidate: Option<Summary>) -> Result<Finding> {
        self.current()?;
        // A new signed finding covers the completed scan, the original
        // recipient and the current anchored history. A delivery continuation
        // binds the exact previously assessed bytes without another scan.
        let finding = self.channel.exchange(json!({
            "action":"assess","head":head,"summary":candidate,
            "recipient":self.recipient, "until":self.until,
        }))?;
        self.current()?;
        Ok(finding)
    }
    fn row_monitor(&self) -> fn(usize) -> Result<()> {
        if self.interrupt {
            #[cfg(target_os = "macos")]
            if self.allocation_abort {
                return process::allocation_abort;
            }
            process::interrupt
        } else {
            memory
        }
    }
    fn audit(&mut self, t: &Ticket, status: u8, bytes: &[u8], _decision: &str) -> Result<()> {
        audit(
            &mut self.journal,
            self.ctx.uid,
            self.deployment,
            t,
            status,
            bytes,
        )
    }
    fn handoff(&mut self, status: u8, bytes: &[u8]) -> Result<()> {
        if self.handed || bytes.len() > self.bounds.response_bytes {
            return Err(Failure::Denied);
        }
        self.handed = true;
        // All output, including refusals, remains on this protected channel.
        // A refusal on a changed authority contains only a fixed public error.
        if status != 3 {
            self.current()?;
        }
        let action =
            if self.deployment.binding.dataset == "ADAE" || self.restricted_ancestor.is_some() {
                "evaluator_only"
            } else {
                "response"
            };
        let header = json!({"action":action,"status":status,"length":bytes.len()});
        self.channel.send(format!("{header}\n").as_bytes())?;
        self.channel.send(bytes)
    }
}

fn audit(
    journal: &mut Journal,
    uid: Principal,
    deployment: &Deployment,
    t: &Ticket,
    status: u8,
    bytes: &[u8],
) -> Result<()> {
    let event = Event {
        event_id: uuid::Uuid::new_v4().to_string(),
        uid,
        workspace: Some(&deployment.binding.workspace),
        op: "protected_query",
        request_hash: Some(hash(t.submission.as_bytes())),
        session_hash: Some(hash(t.conversation.as_bytes())),
        evidence: Evidence {
            dependency_hash: Some(hash(t.authority.as_bytes())),
            ..Default::default()
        },
        scope: "protected_v2",
        transform: "typed_query",
        response_category: if status == 0 { "authorized" } else { "refused" },
        decision: if status == 0 { "allow" } else { "deny" },
        payload_sha256: hash(bytes),
    };
    journal.append(&event, "prepared")?;
    Ok(())
}

pub(in crate::gateway) fn worker(args: &[OsString]) -> u8 {
    match run(args) {
        Ok(()) => 0,
        Err(_) => 1,
    }
}

fn run(args: &[OsString]) -> Result<()> {
    let started = Instant::now();
    process::start()?;
    let [flag, workspace] = args else {
        return Err(Failure::Denied);
    };
    let assessment = match flag.to_str() {
        Some("--workspace") => false,
        Some("--assessment-workspace") => true,
        _ => return Err(Failure::Denied),
    };
    let workspace = workspace
        .to_str()
        .filter(|name| component(name))
        .ok_or(Failure::Denied)?;
    let mut channel = Channel::connect(assessment)?;
    let binary = fingerprint(&std::env::current_exe()?, 256 << 20)?;
    let call: Dispatch =
        channel.exchange(json!({"action":"open","binary":binary,"workspace":workspace}))?;
    call.check_assessment(assessment)?;
    let d = &call.deployment;
    // The signed budget applies even while opening prior history. Bind it to
    // the managed policy below before decoding any clinical member.
    process::restrict(d.working_bytes)?;
    process::usage(d.working_bytes)?;
    let uid = d.identity(workspace)?;
    let root = &d.root;
    let state = root.join("state");
    private_dir(&state, uid)?;
    channel.watch(&state)?;
    private_dir(&root.join("audit"), uid)?;
    let mut log = Ledger::open(&state, &d.enrollment, &call.head)?;
    let revision = log.head().revision;
    let submitted = !matches!(call.operation, Operation::Enroll);
    let result = bound(&call, uid, started, &mut channel, &mut log);
    if let Err(e) = result
        && submitted
        && log.head().revision == revision
        && let Some(t) = &call.ticket
    {
        // Authenticated attempt rejected before reservation. Preserve the
        // denial even if the managed policy no longer loads. An uncertain
        // checkpoint or broken journal permits no fallback delivery.
        log.recover(&mut channel)?;
        log.receipt.fail(e);
        log.deny(&mut channel, t.clone(), e.private(), 3, ledger::DENIED)?;
        let mut journal = Journal::open(&root.join("audit/events.jsonl"))?;
        audit(&mut journal, uid, d, t, 3, ledger::DENIED)?;
        let header = json!({"action":"response","status":3,"length":ledger::DENIED.len()});
        channel.send(format!("{header}\n").as_bytes())?;
        return channel.send(ledger::DENIED);
    }
    result
}

fn bound(
    call: &Dispatch,
    uid: Principal,
    started: Instant,
    channel: &mut Channel,
    log: &mut Ledger,
) -> Result<()> {
    let d = &call.deployment;
    let workspace = d.binding.workspace.as_str();
    let root = &d.root;
    let state = root.join("state");
    let enrolling = matches!(call.operation, Operation::Enroll);
    if !enrolling {
        if matches!(call.operation, Operation::ExerciseAdverseEvents)
            != (d.binding.dataset == "ADAE")
        {
            return Err(Failure::Denied);
        }
        let t = call.ticket.as_ref().ok_or(Failure::Denied)?;
        if !log.enrolled(&ledger::digest(&(d, &t.authority))?) {
            return Err(Failure::Stale);
        }
        // The hard memory budget also bounds the pinned input before we
        // can read the narrower limits from the managed configuration.
        fence(channel, d.check(uid, 128 << 20))?;
    }
    let cfg: Config = config_file(&root.join("config.toml"), uid)?;
    if !cfg.organization || cfg.audit.path.is_some() {
        return Err(Failure::Denied);
    }
    let ctx = Context {
        root,
        uid,
        cfg: &cfg,
        grant: cfg.workspaces.get(workspace).filter(|g| g.uid == uid),
        workspace: root.join("workspaces").join(workspace),
    };
    owned(&root.join("workspaces"), uid, true)?;
    owned(&ctx.workspace, uid, true)?;
    let ws = ctx.workspace.join("state");
    private_dir(&ws, uid)?;
    let mut db = store::open(&state)?;
    store::attach(&db, &ws)?;
    let current = Guard::enter(&ctx, &mut db)
        .map_err(Failure::from)
        .and_then(|v| v.ok_or(Failure::Denied));
    let mut guard = fence(channel, current)?;
    let (bound, working_bytes) = guard.worker_limits()?;
    if working_bytes != d.working_bytes {
        return Err(Failure::Denied);
    }
    let resources = process::usage(working_bytes)?;
    fence(channel, d.check(uid, bound))?;
    if matches!(call.operation, Operation::Enroll) {
        if log.head().revision != 0
            || call.ticket.is_some()
            || call.request.is_some()
            || call.review.is_some()
        {
            return Err(Failure::Denied);
        }
        let request = json!({"version":1,"command":{"op":"initialize","base":0,"epoch":d.binding.epoch,"datasets":[d.binding.dataset]}});
        let mut private = Vec::new();
        enrollment_stage!("initialize");
        let initialized = gateway::process(
            root,
            uid,
            Some(workspace),
            Interface::Data,
            request.to_string().as_bytes(),
            &mut private,
        );
        if !matches!(initialized, Ok(0)) {
            // Only the authenticated supervisor sees this finite diagnostic.
            // It never contains source names, reader errors or a response.
            let event =
                json!({"action":"initialization_failed","stage":gateway::ENROLLMENT_STAGE.get()});
            channel.send(format!("{event}\n").as_bytes())?;
            return Err(Failure::Denied);
        }
        guard = Guard::enter(&ctx, &mut db)?.ok_or(Failure::Denied)?;
    }
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    let snapshot = fence(
        channel,
        guard
            .protected(&ctx, &tx, &d.binding.dataset, enrolling)
            .map_err(Failure::from),
    )?;
    let cut = fence(channel, d.snapshot(&snapshot))?;
    let limits = snapshot.policy.limits;
    memory(limits.working_bytes)?;
    limits.deadline(started)?;
    if matches!(call.operation, Operation::Enroll) {
        d.check(uid, bound)?;
        let b = &d.binding;
        let cohort = ledger::digest(&(&b.audience, &b.family, &b.cut, &cut))?;
        let activation = snapshot.policy.activation(
            &snapshot.record.source,
            &snapshot.record.policy,
            &d.assurance,
            started,
            memory,
        )?;
        if let Some(expected) = &d.catalog_digest {
            let datasets = store::visible_ids(&tx)?;
            if datasets != [b.dataset.as_str()] || b.dataset != "ADLB" {
                return Err(Failure::Denied);
            }
            let catalog = json!({
                "discover": gateway::Approved::Discovery { datasets },
                "describe": gateway::description(&snapshot.record)?,
            });
            if &ledger::digest(&catalog)? != expected {
                return Err(Failure::Denied);
            }
        }
        guard.finish(&ctx, &tx)?;
        d.check(uid, bound)?;
        memory(limits.working_bytes)?;
        limits.deadline(started)?;
        log.enroll(
            channel,
            cohort,
            ledger::digest(&(d, &snapshot.authority))?,
            activation,
        )?;
        memory(limits.working_bytes)?;
        limits.deadline(started)?;
        return channel.send(
            format!(
                "{}\n",
                json!({"action":"enrolled","authority":snapshot.authority,
            "snapshot":cut,"head":log.head(),"resources":resources})
            )
            .as_bytes(),
        );
    }
    let ticket = call.ticket.as_ref().ok_or(Failure::Denied)?;
    let input = call.request.as_ref().ok_or(Failure::Denied)?;
    let review = call
        .review
        .as_ref()
        .map(|proof| channel.review(proof))
        .transpose()?;
    let (revision, path) = store::route(&tx, root)?;
    if revision != 0 || path != root.join("audit/events.jsonl") {
        return Err(Failure::Denied);
    }
    let mut live = Live {
        channel,
        deployment: d,
        started,
        bounds: limits,
        guard: &guard,
        ctx: &ctx,
        tx: &tx,
        journal: Journal::open(&path)?,
        interrupt: call.interrupt,
        #[cfg(target_os = "macos")]
        allocation_abort: call.allocation_abort,
        restricted_ancestor: match call.operation {
            Operation::ExerciseAncestor(d) if review.is_none() && (1..=31).contains(&d) => Some(d),
            Operation::ExerciseAncestor(_) => return Err(Failure::Denied),
            _ => None,
        },
        recipient: &ticket.recipient,
        until: ticket.until,
        handed: false,
    };
    if ticket.authority != snapshot.authority {
        return fence(live.channel, Err(Failure::Stale));
    }
    if ticket.snapshot != cut || ticket.caller != d.binding.principal {
        return Err(Failure::Stale);
    }
    Invocation {
        ticket: ticket.clone(),
        started,
        expires: d.expires,
        approval: review,
        assurance: &d.assurance,
        source: &snapshot.record.source,
        access: &snapshot.record.policy,
        policy: &snapshot.policy,
        input: input.as_bytes(),
    }
    .dispatch(log, &mut live)
}

#[cfg(test)]
mod tests;
