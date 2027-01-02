//! Private evidence for one reservation and its terminal decision. Never
//! serialize this into an operational log, result handle or query response.
use super::{
    Failure,
    policy::{Finding, Summary},
    risk::{self, Action, Check, Facts, Grant, Level, Stage},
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
    definitions: BTreeSet<String>,
    assessments: Vec<Value>,
    failure: Option<&'static str>,
}

impl Receipt {
    // A versioned clinical definition can be an independent level-zero
    // disclosure. It never lowers the floor of the enclosing query.
    pub fn definition(&mut self, column: &str, version: &str, released: bool) -> super::Result<()> {
        let zero = Level::NoNewRisk;
        let (grade, action) = risk::decide(Ok(Facts {
            stage: Stage::Deliver,
            role_floor: zero,
            query_floor: zero,
            grant: released.then_some(Grant {
                floor: zero,
                automatic: Some(zero),
                reviewable: false,
            }),
            confirmed_exposure: false,
            required_checks: Check::Pass,
        }));
        if action != Action::Release || grade != Some(zero) {
            return Err(Failure::Denied);
        }
        self.definitions
            .insert(super::ledger::digest(&(column, version))?);
        self.assessments.push(json!({"stage":Stage::Deliver,"component":"definition","grade":grade,
            "floor":zero,"feasibility":false,"action":action,"evidence":Check::Pass,"exposure":false}));
        Ok(())
    }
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
        if matches!(
            failure,
            Failure::Type(_) | Failure::Unsupported | Failure::Syntax(_) | Failure::InvalidRequest
        ) {
            // Feasibility filters technical hints. An ill-typed plan has no
            // executable risk decision, even when the visibility checks pass.
            self.assessments.clear();
        }
        if failure == Failure::Prohibited && self.assessments.is_empty() {
            self.assessments.push(json!({
                "stage": Stage::Compute, "feasibility":false,
                "floor":Level::Prohibited, "grade":Level::Prohibited,
                "action":Action::Block, "evidence":"confirmed",
            }));
        }
        if matches!(
            failure,
            Failure::Stale | Failure::SourceChanged | Failure::Unavailable | Failure::ReviewClosed
        ) {
            self.check(&["Q09", "R10"]);
        }
    }

    pub fn record(&self) -> Value {
        json!(self)
    }
}
