//! One audience, one serialized history. A workspace journal cannot answer
//! whether another principal has already seen this result. The ledger lives
//! outside workspace state and an independent authority anchors each append.
use super::{
    Failure, Result, Step,
    policy::Lineage,
    receipt::Receipt,
    risk::{Level, Stage},
};
use crate::gateway::hash;
use rusqlite::{Connection, TransactionBehavior, params};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fs::File,
    path::Path,
};

impl From<rusqlite::Error> for Failure {
    fn from(_: rusqlite::Error) -> Self {
        Self::Unavailable
    }
}

pub(super) fn digest(data: &impl Serialize) -> Result<String> {
    serde_json::to_vec(data)
        .map(|v| hash(&v))
        .map_err(|_| Failure::Unavailable)
}

#[derive(Clone, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Head {
    pub revision: u64,
    pub chain: String,
}

impl Head {
    pub fn genesis(enrollment: &str) -> Self {
        Self {
            revision: 0,
            chain: hash(format!("rowdalf-ledger-v1/{enrollment}").as_bytes()),
        }
    }
    fn next(&self, bytes: &[u8]) -> Result<Self> {
        let revision = self.revision.checked_add(1).ok_or(Failure::Unavailable)?;
        Ok(Self {
            revision,
            chain: digest(&(&self.chain, revision, hash(bytes)))?,
        })
    }
}

pub(super) trait Anchor {
    // Acknowledgement requires a durable compare-and-swap outside this store.
    fn advance(&mut self, previous: &Head, next: &Head) -> Result<()>;
}

#[derive(Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Ticket {
    pub submission: String,
    pub caller: String,
    pub conversation: String,
    // Ephemeral recipient connection, distinct from the conversation.
    // A reconnect can submit new questions but cannot continue a hold.
    pub recipient: String,
    pub until: u64,
    pub audience: String,
    pub family: String,
    pub cut: String,
    pub authority: String,
    pub snapshot: String,
    pub request: String,
}

impl Ticket {
    // One study family and one cut in the first pilot. A different caller,
    // alias, workspace or session can never start a new history.
    fn cohort(&self) -> Result<String> {
        digest(&(&self.audience, &self.family, &self.cut, &self.snapshot))
    }
    pub fn owner(&self) -> Result<String> {
        digest(&(
            &self.caller,
            &self.conversation,
            &self.authority,
            self.cohort()?,
        ))
    }
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Approval {
    pub authorization: String,
    pub reviewer: String,
    pub reason: String,
    pub stage: Stage,
    pub submission: String,
    pub head: Head,
    pub expires: u64,
    pub approve: bool,
}

#[derive(Clone, Serialize, Deserialize)]
pub(super) struct Recipe {
    pub version: u8,
    pub key: String,
    pub owner: String,
    pub source: String,
    pub parent: Option<String>,
    pub step: Step,
    pub floor: Level,
    pub expires: u64,
}

#[derive(Clone, Serialize, Deserialize)]
pub(super) struct Release {
    pub wire: String,
    pub review: bool,
    pub recipe: Option<Recipe>,
    pub level: Level,
}

#[derive(Clone, Serialize, Deserialize)]
pub(super) enum Outcome {
    Refused { reason: String },
    Failed { reason: String },
    HoldCompute,
    HoldDelivery(Release),
    Delivered(Release),
}

impl Outcome {
    pub fn stage(&self) -> Option<Stage> {
        match self {
            Self::HoldCompute => Some(Stage::Compute),
            Self::HoldDelivery(_) => Some(Stage::Deliver),
            _ => None,
        }
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct Reservation {
    ticket: Ticket,
    // Private, normalized plan including exact predicates and ancestry.
    evidence: Value,
    continuation: Option<Stage>,
    // Record an authenticated delivery decision even when release is
    // interrupted. Only Finish can consume it.
    delivery_request: Option<Approval>,
    spent: Option<Approval>,
}

#[derive(Clone, Serialize, Deserialize)]
enum Record {
    Enroll {
        cohort: String,
        deployment: String,
        activation: Value,
    },
    Reserve(Reservation),
    Finish {
        outcome: Outcome,
        receipt: Value,
        status: u8,
        response_digest: String,
        spent: Option<Approval>,
    },
    Denial {
        ticket: Ticket,
        receipt: Value,
        trusted_binding: bool,
        approval: Option<Approval>,
        reason: String,
        status: u8,
        response_digest: String,
    },
    Interrupted,
    Connected,
}

struct Hold {
    reservation: Reservation,
    outcome: Outcome,
    connected: bool,
}

#[derive(Default)]
struct History {
    cohort: Option<String>,
    deployment: Option<String>,
    seen: Set<String>,
    conversations: Map<String, String>,
    spent: Set<String>,
    handles: Map<String, Recipe>,
    pending: Option<Reservation>,
    held: Option<Hold>,
}

impl History {
    fn retain(&mut self, t: &Ticket) -> Result<()> {
        self.seen.insert(t.submission.clone());
        self.cohort.get_or_insert(t.cohort()?);
        self.conversations
            .entry(t.conversation.clone())
            .or_insert(t.owner()?);
        Ok(())
    }

    fn spend(&mut self, approval: Option<Approval>) -> Result<()> {
        if let Some(a) = approval
            && !self.spent.insert(a.authorization)
        {
            return Err(Failure::Unavailable);
        }
        Ok(())
    }

    fn apply(&mut self, event: Record) -> Result<()> {
        if matches!(event, Record::Connected) {
            let hold = self
                .held
                .as_mut()
                .filter(|h| !h.connected)
                .ok_or(Failure::Unavailable)?;
            hold.connected = true;
            return Ok(());
        }
        self.held = None;
        match event {
            Record::Enroll {
                cohort, deployment, ..
            } if self.cohort.is_none() && self.seen.is_empty() && self.pending.is_none() => {
                self.cohort = Some(cohort);
                self.deployment = Some(deployment);
            }
            Record::Reserve(r) if self.pending.is_none() => {
                self.retain(&r.ticket)?;
                self.spend(r.spent.clone())?;
                self.pending = Some(r);
            }
            Record::Finish { outcome, spent, .. } => {
                let r = self.pending.take().ok_or(Failure::Unavailable)?;
                self.spend(spent)?;
                match outcome {
                    Outcome::HoldCompute | Outcome::HoldDelivery(_) => {
                        self.held = Some(Hold {
                            reservation: r,
                            outcome,
                            connected: false,
                        })
                    }
                    Outcome::Delivered(Release {
                        recipe: Some(h), ..
                    }) => {
                        if self.handles.insert(h.key.clone(), h).is_some() {
                            return Err(Failure::Unavailable);
                        }
                    }
                    _ => {}
                }
            }
            Record::Denial {
                ticket,
                trusted_binding,
                ..
            } if self.pending.is_none() => {
                self.seen.insert(ticket.submission.clone());
                if trusted_binding {
                    self.retain(&ticket)?;
                }
            }
            Record::Interrupted if self.pending.take().is_some() => {}
            _ => return Err(Failure::Unavailable),
        }
        Ok(())
    }
}

pub(super) struct Ledger {
    pub receipt: Receipt,
    // Keep this lock alive after commit, checkpoint acknowledgement and
    // through the last byte of the protected handoff.
    _fence: File,
    db: Connection,
    head: Head,
    history: History,
    continuation: Option<(Head, Approval, Release)>,
    suspended: bool,
    recovery_required: bool,
    executed: bool,
}

pub(super) const DENIED: &[u8] = b"{\"error\":\"denied\",\"version\":2}\n";

// Only an acknowledged execution reservation can yield this capability.
// Borrowing the writer prevents another decision until the scan finishes.
pub(super) struct Execution<'a> {
    evidence: &'a Value,
    receipt: &'a mut Receipt,
    reviewed: bool,
}

impl<'a> Execution<'a> {
    pub fn authorize(self, expected: &Value, needs_review: bool) -> Result<&'a mut Receipt> {
        if self.evidence != expected || self.reviewed != needs_review {
            return Err(Failure::Denied);
        }
        Ok(self.receipt)
    }
}

pub(super) enum Start {
    Compute,
    ResumeCompute,
    ResumeDelivery(Box<Release>),
}

impl Ledger {
    pub fn open(dir: &Path, enrollment: &str, expected: &Head) -> Result<Self> {
        let _fence = File::options()
            .create(true)
            .truncate(false)
            .read(true)
            .write(true)
            .open(dir.join("audience.lock"))
            .map_err(|_| Failure::Unavailable)?;
        _fence.lock().map_err(|_| Failure::Unavailable)?;
        let path = dir.join("audience.sqlite3");
        let mut head = Head::genesis(enrollment);
        if !path.exists() && expected != &head {
            return Err(Failure::Stale);
        }
        let db = Connection::open(path)?;
        db.execute_batch("PRAGMA locking_mode=EXCLUSIVE; PRAGMA journal_mode=DELETE;
            PRAGMA synchronous=FULL; PRAGMA fullfsync=ON; PRAGMA temp_store=MEMORY;
            CREATE TABLE IF NOT EXISTS history(revision INTEGER PRIMARY KEY, record BLOB NOT NULL);")?;
        let mut history = History::default();
        {
            let mut stmt = db.prepare("SELECT revision,record FROM history ORDER BY revision")?;
            let mut rows = stmt.query([])?;
            while let Some(row) = rows.next()? {
                let bytes: Vec<u8> = row.get(1)?;
                head = head.next(&bytes)?;
                if row.get::<_, u64>(0)? != head.revision {
                    return Err(Failure::Stale);
                }
                history.apply(serde_json::from_slice(&bytes).map_err(|_| Failure::Stale)?)?;
            }
        }
        if &head != expected {
            return Err(Failure::Stale);
        }
        Ok(Self {
            _fence,
            receipt: Receipt::default(),
            db,
            head,
            recovery_required: history.pending.is_some(),
            executed: false,
            history,
            continuation: None,
            suspended: false,
        })
    }

    pub fn head(&self) -> &Head {
        &self.head
    }

    // Only signed deployment state may initialize the installed audience.
    // Never derive its identity from an unverified first request.
    #[cfg(any(feature = "private-qualification", test))]
    pub fn enroll(
        &mut self,
        anchor: &mut impl Anchor,
        cohort: String,
        deployment: String,
        activation: Value,
    ) -> Result<()> {
        if self.head.revision != 0 || cohort.is_empty() || deployment.is_empty() {
            return Err(Failure::Denied);
        }
        self.append(
            anchor,
            Record::Enroll {
                cohort,
                deployment,
                activation,
            },
        )
    }

    #[cfg(any(feature = "private-qualification", test))]
    pub fn enrolled(&self, deployment: &str) -> bool {
        self.history.deployment.as_deref() == Some(deployment)
    }

    fn append(&mut self, anchor: &mut impl Anchor, record: Record) -> Result<()> {
        if self.suspended || self.recovery_required && !matches!(record, Record::Interrupted) {
            return Err(Failure::Unavailable);
        }
        self.suspended = true;
        let data = serde_json::to_vec(&record).map_err(|_| Failure::Unavailable)?;
        let next = self.head.next(&data)?;
        self.history.apply(record)?;
        let tx = self
            .db
            .transaction_with_behavior(TransactionBehavior::Immediate)?;
        tx.execute(
            "INSERT INTO history(revision,record) VALUES(?,?)",
            params![next.revision, data],
        )?;
        tx.commit()?;
        anchor.advance(&self.head, &next)?;
        self.head = next;
        self.suspended = false;
        Ok(())
    }

    pub fn recover(&mut self, anchor: &mut impl Anchor) -> Result<()> {
        // Only reached after an independent continuity check in open().
        if self.recovery_required {
            self.append(anchor, Record::Interrupted)?;
            self.recovery_required = false;
            self.continuation = None;
        }
        Ok(())
    }

    // A committed hold is inert until the supervisor has authenticated
    // receipt over the original connection. No recovery path sets this bit.
    pub fn connected(&mut self, anchor: &mut impl Anchor) -> Result<()> {
        if !self.history.held.as_ref().is_some_and(|h| !h.connected) {
            return Err(Failure::Denied);
        }
        self.append(anchor, Record::Connected)
    }

    pub fn lineage(&self, token: &str, t: &Ticket, now: u64) -> Result<Lineage> {
        if self.suspended || self.recovery_required {
            return Err(Failure::Unavailable);
        }
        let owner = t.owner()?;
        let mut key = Some(hash(token.as_bytes()));
        let mut source = None;
        let mut keys = Vec::new();
        let mut steps = Vec::new();
        let mut floor = Level::NoNewRisk;
        while let Some(k) = key {
            let h = self.history.handles.get(&k).ok_or(Failure::Denied)?;
            if h.version != 4
                || h.owner != owner
                || h.expires <= now
                || keys.len() >= 31
                || keys.contains(&k)
                || source.get_or_insert(&h.source) != &&h.source
            {
                return Err(Failure::Denied);
            }
            keys.push(k);
            steps.push(h.step.clone());
            floor = floor.max(h.floor);
            key = h.parent.clone();
        }
        keys.reverse();
        steps.reverse();
        Ok(Lineage {
            source: source.ok_or(Failure::Denied)?.clone(),
            keys,
            steps,
            floor,
        })
    }

    pub fn deny(
        &mut self,
        anchor: &mut impl Anchor,
        ticket: Ticket,
        reason: &str,
        status: u8,
        bytes: &[u8],
    ) -> Result<()> {
        self.deny_review(anchor, ticket, reason, (status, bytes), false, None)
    }

    pub fn deny_review(
        &mut self,
        anchor: &mut impl Anchor,
        ticket: Ticket,
        reason: &str,
        (status, bytes): (u8, &[u8]),
        trusted_binding: bool,
        approval: Option<&Approval>,
    ) -> Result<()> {
        if !super::wire::is_error(status, bytes) {
            return Err(Failure::Denied);
        }
        self.append(
            anchor,
            Record::Denial {
                ticket,
                receipt: self.receipt.record(),
                trusted_binding,
                approval: approval.cloned(),
                reason: reason.into(),
                status,
                response_digest: hash(bytes),
            },
        )
    }

    pub fn check_ticket(&self, ticket: &Ticket) -> Result<()> {
        if self.history.pending.is_some() || self.suspended || self.recovery_required {
            return Err(Failure::Unavailable);
        }
        if self.history.seen.contains(&ticket.submission) {
            return Err(Failure::Duplicate);
        }
        if let Some(cohort) = &self.history.cohort
            && cohort != &ticket.cohort()?
        {
            return Err(Failure::Stale);
        }
        if let Some(owner) = self.history.conversations.get(&ticket.conversation)
            && owner != &ticket.owner()?
        {
            return Err(Failure::Stale);
        }
        Ok(())
    }

    pub fn reserve(
        &mut self,
        anchor: &mut impl Anchor,
        ticket: &Ticket,
        evidence: &Value,
        approval: Option<&Approval>,
        now: u64,
    ) -> Result<Start> {
        if self.history.pending.is_some() || self.suspended {
            return Err(Failure::Unavailable);
        }
        if let Some(a) = approval
            && !self.approval_matches(ticket, evidence, a, now)
        {
            // An authenticated negative, expired or invalid continuation is terminal.
            self.receipt.fail(Failure::ReviewClosed);
            self.deny_review(
                anchor,
                ticket.clone(),
                "review_closed",
                (3, DENIED),
                false,
                Some(a),
            )?;
            return Err(Failure::ReviewClosed);
        }
        if approval.is_none() {
            self.check_ticket(ticket)?;
        }
        let mut record = Reservation {
            ticket: ticket.clone(),
            evidence: evidence.clone(),
            delivery_request: None,
            spent: None,
            continuation: None,
        };
        let start = if let Some(a) = approval {
            let h = self.history.held.as_ref().ok_or(Failure::Denied)?;
            record.continuation = Some(a.stage);
            match &h.outcome {
                Outcome::HoldCompute => {
                    record.spent = Some(a.clone());
                    Start::ResumeCompute
                }
                Outcome::HoldDelivery(release) => {
                    record.delivery_request = Some(a.clone());
                    self.continuation = Some((self.head.clone(), a.clone(), release.clone()));
                    Start::ResumeDelivery(Box::new(release.clone()))
                }
                _ => return Err(Failure::Denied),
            }
        } else {
            Start::Compute
        };
        self.append(anchor, Record::Reserve(record))?;
        self.executed = false;
        Ok(start)
    }

    fn approval_matches(&self, ticket: &Ticket, evidence: &Value, a: &Approval, now: u64) -> bool {
        let Some(h) = self.history.held.as_ref() else {
            return false;
        };
        !(!h.connected
            || h.reservation.ticket != *ticket
            || h.reservation.evidence != *evidence
            || h.outcome.stage() != Some(a.stage)
            || a.head != self.head
            || a.submission != ticket.submission
            || a.expires <= now
            || ticket.until <= now
            || ticket.recipient.is_empty()
            || a.reviewer.is_empty()
            || a.reviewer == ticket.caller
            || a.reason.trim().is_empty()
            || !a.approve
            || a.authorization.is_empty()
            || self.history.spent.contains(&a.authorization))
    }

    pub fn execution(&mut self, now: u64) -> Result<Execution<'_>> {
        if self.suspended || self.recovery_required || self.executed {
            return Err(Failure::Unavailable);
        }
        let r = self.history.pending.as_ref().ok_or(Failure::Unavailable)?;
        if r.continuation == Some(Stage::Deliver)
            || r.spent.as_ref().is_some_and(|a| now >= a.expires)
        {
            return Err(Failure::Denied);
        }
        self.executed = true;
        Ok(Execution {
            evidence: &r.evidence,
            receipt: &mut self.receipt,
            reviewed: r.spent.is_some(),
        })
    }

    pub fn finish(
        &mut self,
        anchor: &mut impl Anchor,
        outcome: Outcome,
        status: u8,
        bytes: &[u8],
        now: u64,
    ) -> Result<()> {
        if self.suspended || self.recovery_required {
            return Err(Failure::Unavailable);
        }
        let r = self.history.pending.as_ref().ok_or(Failure::Unavailable)?;
        let spent = if let Outcome::Delivered(release) = &outcome {
            if release.review != (r.continuation == Some(Stage::Deliver))
                || status != 0
                || release.wire.as_bytes() != bytes
                || !self.executed && !release.review
            {
                return Err(Failure::Denied);
            }
            if r.continuation == Some(Stage::Deliver) {
                let (head, a, held) = self.continuation.take().ok_or(Failure::Denied)?;
                if a.expires <= now
                    || head != a.head
                    || a.stage != Stage::Deliver
                    || head.revision + 1 != self.head.revision
                    || digest(&held)? != digest(release)?
                {
                    return Err(Failure::Denied);
                }
                Some(a)
            } else {
                None
            }
        } else {
            if status != 3
                || bytes != DENIED
                || matches!(&outcome,Outcome::HoldDelivery(release) if !release.review || !self.executed)
                || matches!(&outcome, Outcome::HoldCompute) && r.continuation.is_some()
            {
                return Err(Failure::Denied);
            }
            None
        };
        self.append(
            anchor,
            Record::Finish {
                outcome,
                receipt: self.receipt.record(),
                status,
                response_digest: hash(bytes),
                spent,
            },
        )
    }
}

#[cfg(test)]
pub(super) mod tests;
