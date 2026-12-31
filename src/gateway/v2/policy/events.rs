//! Synthetic evaluator-only contributor and earlier-cut controls. The
//! supervisor uses a separate command and these scopes cannot match ADLB.
use super::{Answer, Failure, Family, Finding, Input, Policy, Result, Scope, Step};
use crate::Scalar;
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;

pub(super) const FIELDS: [(&str, &str, Family); 4] = [
    ("TRTEMFL", "emergent-flag", Family::String),
    ("AEDECOD", "event-term", Family::String),
    ("TRT01A", "treatment", Family::String),
    ("USUBJID", "private-support-key", Family::String),
];

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Events {
    pub arm: Option<String>,
    pub allow_empty: bool,
}

impl Events {
    pub fn valid(&self, scope: &Scope) -> bool {
        let floor = if self.arm.is_some() { 3 } else { 2 };
        scope.dataset == "ADAE"
            && scope.distinct
            && scope.input == Input::NamedDataset
            && scope.visits.is_none()
            && scope.discovery.is_none()
            && scope.compute_floor >= floor
            && scope.delivery_floor >= floor
            && scope.delivery_ceiling < 2
            && self
                .arm
                .as_ref()
                .is_none_or(|name| super::classify::name(name))
    }

    pub fn covers(&self, step: &Step) -> bool {
        if step.columns != ["AEDECOD"]
            || step.order != step.columns
            || !step.distinct
            || step.predicates.len() != 1 + usize::from(self.arm.is_some())
        {
            return false;
        }
        let equal = |name: &str, expected: &str| {
            step.predicates
                .iter()
                .any(|p| p.column == name && matches!(&p.value, Scalar::Text(v) if v == expected))
        };
        equal("TRTEMFL", "Y") && self.arm.as_ref().is_none_or(|v| equal("TRT01A", v))
    }
}

// Independently attested prior release of the complete unstratified set.
// The overlap witness is a property of the public synthetic experiment.
// Never accept it from a caller or infer it from row membership.
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(in crate::gateway::v2) struct Prior {
    audience: String,
    family: String,
    earlier_cut: String,
    old_events_immutable: bool,
    only_possible_new_contributors: usize,
    released_terms: BTreeSet<String>,
}

impl Prior {
    pub(super) fn verify(&self, policy: &Policy, scope: &Scope) -> Result<()> {
        let b = &policy.binding;
        if !policy.event_control()
            || !scope.events.as_ref().is_some_and(|e| e.arm.is_none())
            || b.audience != self.audience
            || b.family != self.family
            || !super::classify::name(&self.earlier_cut)
            || b.cut == self.earlier_cut
            || !self.old_events_immutable
            || self.only_possible_new_contributors == 0
            || self.released_terms.len() > policy.limits.distinct_tuples
            || self.released_terms.iter().any(|s| s.trim().is_empty())
        {
            return Err(Failure::Evidence);
        }
        Ok(())
    }

    pub fn assess(&self, candidate: &Answer, minimum: usize, finding: &mut Finding) -> Result<()> {
        let (lost, added) = candidate.changes(&self.released_terms)?;
        if lost || (added && self.only_possible_new_contributors != minimum) {
            // This limited witness cannot justify any other change.
            finding.verified = false;
        }
        if added
            && self.only_possible_new_contributors == minimum
            && candidate.minimum_support().is_some_and(|n| n >= minimum)
        {
            // A new term must come exclusively from the known additions.
            // With exactly k possible contributors a successful release
            // would establish the event for every member of that group.
            finding.exposure = true;
        }
        Ok(())
    }
}
