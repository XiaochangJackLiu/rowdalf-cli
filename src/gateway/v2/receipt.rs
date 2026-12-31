//! Private evidence for one reservation and its terminal decision. Never
//! serialize this into an operational log, result handle or query response.
use super::{
    Failure,
    policy::{Finding, Summary},
    risk::{self, Action, Facts, Level, Stage},
};
use serde::Serialize;
use serde_json::{Value, json};
use std::collections::BTreeSet;

#[derive(Default, Serialize)]
pub(super) struct Receipt {
    pub policy: Option<String>,
    pub scope: Option<String>,
    catalog: BTreeSet<&'static str>,
    pub scan_started: bool,
    pub complete: bool,
    pub summary: Option<Summary>,
    pub finding: Option<Finding>,
    pub restricted: Option<&'static str>,
    assessments: Vec<Value>,
    failure: Option<&'static str>,
}

impl Receipt {
    pub fn check(&mut self, ids: &[&'static str]) {
        self.catalog.extend(ids.iter().copied());
    }

    // Keep the exact inputs and outcome of the common risk decision. The
    // pre-scan delivery feasibility check is never an actual release grant.
    pub fn assess(&mut self, facts: Facts, feasibility: bool) -> (Option<Level>, Action) {
        let (grade, action) = risk::decide(Ok(facts));
        self.assessments.push(json!({
            "stage":facts.stage, "feasibility":feasibility,
            "floor":facts.floor(), "grade":grade, "action":action,
            "evidence":facts.required_checks, "exposure":facts.confirmed_exposure,
        }));
        (grade, action)
    }

    pub fn fail(&mut self, failure: Failure) {
        self.failure = Some(failure.private());
        if failure == Failure::Prohibited && self.assessments.is_empty() {
            self.assessments.push(json!({
                "stage": Stage::Compute, "feasibility":false,
                "floor":Level::Prohibited, "grade":Level::Prohibited,
                "action":Action::Block, "evidence":"confirmed",
            }));
        }
        if matches!(
            failure,
            Failure::Stale | Failure::Unavailable | Failure::ReviewClosed
        ) {
            self.check(&["Q09", "R10"]);
        }
    }

    pub fn record(&self) -> Value {
        json!(self)
    }
}
