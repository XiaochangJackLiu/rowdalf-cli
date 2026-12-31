//! The sole handoff path for protected v2 requests. Session implementations
//! own the independent checkpoint, authority fence and bounded private output.
use super::{
    Failure, Request, Result,
    ledger::{Anchor, Approval, DENIED, Head, Ledger, Outcome, Recipe, Release, Start, Ticket},
    policy::{Assurance, Candidate, Context, Decision, Finding, Policy, Prepared},
};
use crate::gateway::{
    hash,
    source::{Policy as Access, Source},
};
use serde_json::{Value, json};
use std::time::Instant;

pub(super) trait Session: Anchor {
    fn now(&self) -> u64;
    // Recheck the external binding and active workspace before computation,
    // before the final decision, and through handoff of these exact bytes.
    fn verify(&mut self, head: &Head, phase: &str, payload: Option<&[u8]>) -> Result<()>;
    fn result(&mut self, head: &Head, candidate: Option<&super::engine::Answer>)
    -> Result<Finding>;
    fn row_monitor(&self) -> fn() -> Result<()> {
        || Ok(())
    }
    fn audit(&mut self, ticket: &Ticket, status: u8, bytes: &[u8], decision: &str) -> Result<()>;
    fn handoff(&mut self, status: u8, bytes: &[u8]) -> Result<()>;
}

pub(super) struct Invocation<'a> {
    pub ticket: Ticket,
    pub started: Instant,
    pub expires: u64,
    pub approval: Option<Approval>,
    pub assurance: &'a Assurance,
    pub source: &'a Source,
    pub access: &'a Access,
    pub policy: &'a Policy,
    pub input: &'a [u8],
}

impl Failure {
    pub fn private(self) -> &'static str {
        match self {
            Self::InvalidRequest => "invalid_envelope",
            Self::Syntax => "syntax",
            Self::Unsupported => "unsupported",
            Self::Prohibited => "prohibited",
            Self::Type(_) => "type",
            Self::Denied => "denied",
            Self::Stale => "stale",
            Self::Evidence => "evidence",
            Self::Limit => "limit",
            Self::Scan => "scan_failed",
            Self::Interrupted => "interrupted",
            Self::Unavailable => "unavailable",
            Self::Duplicate => "duplicate",
            Self::ReviewClosed => "review_closed",
        }
    }
}

pub(super) fn refuse(
    log: &mut Ledger,
    s: &mut impl Session,
    t: &Ticket,
    err: Failure,
) -> Result<()> {
    let (status, bytes) = err.reply();
    if err != Failure::ReviewClosed {
        log.deny(s, t.clone(), err.private(), status, bytes)?;
    }
    s.audit(t, status, bytes, err.private())?;
    s.handoff(status, bytes)
}

impl Invocation<'_> {
    fn fresh(&self, s: &impl Session) -> Result<()> {
        if s.now() >= self.expires {
            return Err(Failure::Stale);
        }
        self.policy.limits.deadline(self.started)
    }

    fn prepare<'a>(
        &'a self,
        log: &Ledger,
        s: &mut impl Session,
        request: &'a Request,
        parent: Option<&'a super::policy::Lineage>,
    ) -> Result<Prepared<'a>> {
        self.fresh(s)?;
        let b = &self.policy.binding;
        let t = &self.ticket;
        if b.audience != t.audience
            || b.family != t.family
            || b.cut != t.cut
            || t.caller.is_empty()
            || t.conversation.is_empty()
            || t.authority.is_empty()
        {
            return Err(Failure::Denied);
        }
        // The independently authenticated assertion covers the complete
        // transcript class for this cut at this exact history checkpoint.
        s.verify(log.head(), "bind", None)?;
        self.policy.prepare(Context {
            source: self.source,
            access: self.access,
            assurance: self.assurance,
            request,
            parent,
            started: self.started,
        })
    }

    fn release(
        &self,
        decision: Decision,
        result: Value,
        recipe: Option<Recipe>,
    ) -> Result<Release> {
        let payload = json!({"version":2,"result":result});
        let encoded = self.policy.limits.encode(&payload, self.started)?;
        let wire = String::from_utf8(encoded).map_err(|_| Failure::Unavailable)?;
        Ok(Release {
            wire,
            recipe,
            review: decision.review,
            level: decision.level,
        })
    }

    fn run(
        &self,
        log: &mut Ledger,
        s: &mut impl Session,
        req: &Request,
        p: Prepared<'_>,
        start: Start,
    ) -> Result<Outcome> {
        self.fresh(s)?;
        s.verify(log.head(), "compute", None)?;
        if let Start::ResumeDelivery(release) = start {
            // A delivery approval cannot authorize a second scan. The complete
            // scope and original response are pinned by the held revision.
            if !self.assurance.review_available || !release.review {
                return Err(Failure::Denied);
            }
            let assessment = s.result(log.head(), None)?;
            if assessment.exposure || !assessment.verified || assessment.floor > release.level as u8
            {
                return Err(Failure::Denied);
            }
            return Ok(Outcome::Delivered(*release));
        }
        if p.compute.review && matches!(start, Start::Compute) && !p.validation() {
            return Ok(Outcome::HoldCompute);
        }
        let head = log.head().clone();
        let compute = p.compute;
        let check_row = s.row_monitor();
        let candidate = p.perform(log.execution(s.now())?, check_row, |answer| {
            s.result(&head, Some(answer))
        })?;
        let release = match candidate {
            Candidate::Validated(terms) => self.release(
                Decision {
                    level: compute.level,
                    review: false,
                },
                json!({
                    "kind":"validation","structure":"valid",
                    "compute":if compute.review {"restricted"} else {"permitted"},
                    "terminology":terms,
                }),
                None,
            )?,
            Candidate::Reference(decision) => {
                let token = uuid::Uuid::new_v4().to_string();
                let recipe = Recipe {
                    version: 4,
                    key: hash(token.as_bytes()),
                    owner: self.ticket.owner()?,
                    source: self.policy.binding.dataset.clone(),
                    parent: req.result_ref.as_ref().map(|v| hash(v.as_bytes())),
                    step: req.step.clone(),
                    floor: decision.level.max(compute.level),
                    expires: self.expires,
                };
                self.release(
                    decision,
                    json!({"kind":"reference","result_ref":token}),
                    Some(recipe),
                )?
            }
            Candidate::Values(decision, columns, rows) => self.release(
                decision,
                json!({"kind":"values","columns":columns,"rows":rows}),
                None,
            )?,
        };
        Ok(if release.review {
            Outcome::HoldDelivery(release)
        } else {
            Outcome::Delivered(release)
        })
    }

    fn authorize(&self, log: &mut Ledger, s: &mut impl Session) -> Result<Request> {
        self.fresh(s)?;
        let t = &self.ticket;
        if t.request != hash(self.input) || t.submission.is_empty() || t.snapshot.is_empty() {
            return Err(Failure::Denied);
        }
        if self.approval.is_none() {
            log.check_ticket(t)?;
        }
        if self.input.len() > self.policy.limits.request_bytes {
            return Err(Failure::InvalidRequest);
        }
        Request::decode(self.input)
    }

    pub fn dispatch(&self, log: &mut Ledger, s: &mut impl Session) -> Result<()> {
        log.recover(s)?;
        let t = &self.ticket;
        let req = match self.authorize(log, s) {
            Ok(r) => r,
            Err(e) => return refuse(log, s, t, e),
        };
        let parent = match req
            .result_ref
            .as_ref()
            .map(|key| log.lineage(key, t, s.now()))
            .transpose()
        {
            Ok(p) => p,
            Err(e) => return refuse(log, s, t, e),
        };
        let prepared = match self.prepare(log, s, &req, parent.as_ref()) {
            Ok(p) => p,
            Err(e) => return refuse(log, s, t, e),
        };
        let start = match log.reserve(s, t, &prepared.evidence, self.approval.as_ref(), s.now()) {
            Ok(start) => start,
            Err(Failure::Unavailable) => return Err(Failure::Unavailable),
            Err(e) => return refuse(log, s, t, e),
        };
        let outcome = match self.run(log, s, &req, prepared, start) {
            Ok(o) => o,
            Err(
                e @ (Failure::Scan
                | Failure::Interrupted
                | Failure::Limit
                | Failure::Unavailable
                | Failure::Stale),
            ) => Outcome::Failed {
                reason: e.private().into(),
            },
            Err(e) => Outcome::Refused {
                reason: e.private().into(),
            },
        };
        // No successful body may cross this point without a live authority
        // fence and a committed journal plus acknowledged shared history.
        let (status, bytes, category) = match &outcome {
            Outcome::Delivered(r) => (0, r.wire.as_bytes().to_vec(), "allow"),
            Outcome::Failed { .. } => (3, DENIED.to_vec(), "failed"),
            Outcome::Refused { .. } => (3, DENIED.to_vec(), "deny"),
            Outcome::HoldCompute | Outcome::HoldDelivery(_) => (3, DENIED.to_vec(), "hold"),
        };
        self.fresh(s)?;
        if let Some(token) = &req.result_ref {
            log.lineage(token, t, s.now())?;
        }
        s.verify(log.head(), "commit", Some(&bytes))?;
        s.audit(t, status, &bytes, category)?;
        let now = s.now();
        log.finish(s, outcome, status, &bytes, now)?;
        s.verify(log.head(), "handoff", Some(&bytes))?;
        self.fresh(s)?;
        s.handoff(status, &bytes)
    }
}
