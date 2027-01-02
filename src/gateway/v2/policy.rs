//! Intersect a managed organization's query section with a protected,
//! independently bound source and the full ancestry of a typed request.
#[cfg(all(
    feature = "private-qualification",
    any(target_os = "linux", target_os = "macos")
))]
mod activation;
mod events;
use super::{
    Failure, Op, Output, Request, Result, Step,
    classify::{self, Attributes, Family},
    engine::{Answer, Bounds, Evidence, Plan, Singleton},
    receipt::Receipt,
    risk::{Action, Check, Facts, Grant, Level, Stage},
};
use crate::gateway::source::{Policy as Access, Source};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    time::Instant,
};

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(in crate::gateway) struct Policy {
    version: u32,
    pub revision: String,
    mode: String,
    default: String,
    pub binding: Binding,
    profiles: Map<String, Attributes>,
    rules: Vec<classify::Rule>,
    roles: Map<String, String>,
    #[serde(default)]
    role_floors: Map<String, u8>,
    #[serde(default)]
    activate: Vec<classify::Assignment>,
    scopes: Map<String, Scope>,
    evidence: Requirements,
    pub(super) limits: Bounds,
    source: Map<String, Restriction>,
}

#[derive(Clone, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub(in crate::gateway) struct Binding {
    pub epoch: u64,
    pub catalog: String,
    pub workspace: String,
    pub collection: String,
    pub dataset: String,
    pub schema: String,
    pub family: String,
    pub cut: String,
    pub principal: String,
    pub audience: String,
    pub controller: String,
    pub history: String,
    pub validity: String,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Requirements {
    trusted_role_declarations: bool,
    complete_scan: bool,
    private_distinct_key: String,
    minimum_per_returned_tuple: usize,
    missing_descriptor: String,
    missing_key: String,
    unverified_content: String,
    authorize_complete_schedule: bool,
    authorize_parameter_absence: bool,
    require_safe_transcript: bool,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Scope {
    dataset: String,
    visible: Vec<String>,
    #[serde(default)]
    selectable: Vec<String>,
    #[serde(default)]
    filterable: Vec<String>,
    #[serde(default)]
    orderable: Vec<String>,
    input: Input,
    output: Output,
    distinct: bool,
    compute: bool,
    deliver: bool,
    compute_floor: u8,
    delivery_floor: u8,
    compute_ceiling: u8,
    delivery_ceiling: u8,
    compute_review: bool,
    delivery_review: bool,
    discovery: Option<Shape>,
    visits: Option<Shape>,
    #[serde(skip_serializing_if = "Option::is_none")]
    events: Option<events::Events>,
}

#[derive(Clone, Copy, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "kebab-case")]
enum Input {
    NamedDataset,
    DatasetOrReference,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Shape {
    projection: Vec<String>,
    predicates: Vec<String>,
    order: Vec<String>,
    allow_empty: bool,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Restriction {
    permitted_shapes: Vec<String>,
    assurance: String,
    #[serde(default)]
    deny_selectable: Vec<String>,
    #[serde(default)]
    deny_filterable: Vec<String>,
    #[serde(default)]
    deny_orderable: Vec<String>,
    #[serde(default)]
    attributes: Map<String, Attributes>,
    max_patient_specific_dimensions: Option<usize>,
    max_quasi_identifier_dimensions: Option<usize>,
    minimum_per_returned_tuple: Option<usize>,
    compute_floor: Option<u8>,
    delivery_floor: Option<u8>,
    compute_ceiling: Option<u8>,
    delivery_ceiling: Option<u8>,
    compute_review: Option<bool>,
    delivery_review: Option<bool>,
}

// These assertions come from the protected deployment, never from query JSON,
// inferred metadata, a profile scan or a user's workspace proposal.
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Assurance {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub prior_terms: Option<events::Prior>,
    pub profile: String,
    pub assertion: String,
    pub declarations: Map<String, String>,
    pub channels_safe: bool,
    pub prior_history: bool,
    pub authorized_schedule: bool,
    pub parameter_absence: bool,
    pub guaranteed_support: usize,
    pub content: bool,
    pub linkage: bool,
    pub review_available: bool,
    pub computation: Finding,
    pub combined: Finding,
}

fn level(n: u8) -> Result<Level> {
    [
        Level::NoNewRisk,
        Level::Minimal,
        Level::Medium,
        Level::High,
        Level::Prohibited,
    ]
    .get(usize::from(n))
    .copied()
    .ok_or(Failure::Denied)
}

fn listed(fields: &[String]) -> bool {
    classify::unique(fields) && fields.iter().all(|f| classify::name(f))
}

impl Scope {
    fn valid(&self) -> bool {
        if ![
            &self.visible,
            &self.selectable,
            &self.filterable,
            &self.orderable,
        ]
        .into_iter()
        .all(|v| listed(v))
            || !(1..=4).contains(&self.compute_floor)
            || !(1..=4).contains(&self.delivery_floor)
            || self.compute_ceiling > 2
            || self.delivery_ceiling > 2
        {
            return false;
        }
        match self.output {
            Output::Reference => {
                self.events.is_none() && self.discovery.is_none() && self.visits.is_none()
            }
            Output::Values if self.events.is_some() => {
                self.events.as_ref().is_some_and(|e| e.valid(self))
            }
            // These are the two approved relationships. A policy cannot
            // substitute a different field, order, predicate or source.
            Output::Values => {
                self.input == Input::NamedDataset
                    && self.distinct
                    && self.dataset == "ADLB"
                    && self.discovery.as_ref().is_some_and(|s| {
                        s.projection == ["PARAMCD", "PARAM"]
                            && s.order == s.projection
                            && s.predicates.is_empty()
                            && !s.allow_empty
                    })
                    && self.visits.as_ref().is_some_and(|s| {
                        s.projection == ["AVISIT", "AVISITN"]
                            && s.order == ["AVISITN", "AVISIT"]
                            && s.predicates == ["PARAMCD = text"]
                    })
            }
        }
    }

    fn covers(&self, steps: &[Step], output: Output, restriction: &Restriction) -> bool {
        self.output == output
            && self
                .events
                .as_ref()
                .is_none_or(|e| matches!(steps, [s] if e.covers(s)))
            && (steps.len() == 1 || self.input == Input::DatasetOrReference)
            && steps.iter().all(|s| {
                (!self.distinct || s.distinct)
                    && s.columns.iter().all(|n| {
                        self.selectable.contains(n) && !restriction.deny_selectable.contains(n)
                    })
                    && s.predicates.iter().all(|p| {
                        self.filterable.contains(&p.column)
                            && !restriction.deny_filterable.contains(&p.column)
                    })
                    && s.order.iter().all(|n| {
                        self.orderable.contains(n) && !restriction.deny_orderable.contains(n)
                    })
            })
    }

    fn shape(&self, step: &Step, restriction: &Restriction) -> Result<bool> {
        let (name, empty) = if self.output == Output::Reference {
            ("reference", false)
        } else if let Some(e) = &self.events {
            (
                if e.arm.is_some() {
                    "event-arm"
                } else {
                    "event-terms"
                },
                e.allow_empty,
            )
        } else if let Some(s) = &self.discovery
            && step.columns == s.projection
            && step.order == s.order
            && step.predicates.is_empty()
        {
            ("discovery", false)
        } else if let Some(s) = &self.visits
            && step.columns == s.projection
            && step.order == s.order
            && let [p] = step.predicates.as_slice()
            && p.column == "PARAMCD"
        {
            ("visits", s.allow_empty)
        } else {
            return Err(Failure::Denied);
        };
        if !restriction.permitted_shapes.iter().any(|s| s == name) {
            return Err(Failure::Denied);
        }
        Ok(empty)
    }

    fn grant(&self, stage: Stage, r: &Restriction, available: bool) -> Result<Option<Grant>> {
        let (allowed, floor, ceiling, review, local_floor, local_ceiling, local_review) =
            match stage {
                Stage::Compute => (
                    self.compute,
                    self.compute_floor,
                    self.compute_ceiling,
                    self.compute_review,
                    r.compute_floor,
                    r.compute_ceiling,
                    r.compute_review,
                ),
                Stage::Deliver => (
                    self.deliver,
                    self.delivery_floor,
                    self.delivery_ceiling,
                    self.delivery_review,
                    r.delivery_floor,
                    r.delivery_ceiling,
                    r.delivery_review,
                ),
            };
        if !allowed {
            return Ok(None);
        }
        Ok(Some(Grant {
            floor: level(floor.max(local_floor.unwrap_or(0)))?,
            automatic: Some(level(ceiling.min(local_ceiling.unwrap_or(2)))?),
            reviewable: available && review && local_review.unwrap_or(true),
        }))
    }
}

impl Policy {
    pub(super) fn event_control(&self) -> bool {
        self.mode == "private-adae-control" && self.binding.dataset == "ADAE"
    }
    #[cfg(all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    ))]
    pub fn source_budget(&self) -> u64 {
        self.limits.source_bytes
    }

    #[cfg(all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    ))]
    pub fn worker_limits(&self) -> (u64, usize) {
        (self.source_budget(), self.limits.working_bytes)
    }

    pub fn check(&self, epoch: u64, members: &Map<String, String>) -> Result<()> {
        let b = &self.binding;
        let e = &self.evidence;
        if self.version != 1
            || !(self.mode == "private-test" && b.dataset == "ADLB"
                || self.event_control()
                    && e.minimum_per_returned_tuple >= 5
                    && self.scopes.values().all(|s| s.events.is_some()))
            || self.default != "deny"
            || b.epoch != epoch
            || members.get(&b.dataset) != Some(&b.collection)
            || ![
                &self.revision,
                &b.catalog,
                &b.workspace,
                &b.dataset,
                &b.collection,
                &b.schema,
                &b.family,
                &b.cut,
                &b.principal,
                &b.audience,
                &b.controller,
                &e.private_distinct_key,
            ]
            .into_iter()
            .all(|s| classify::name(s))
            || b.history != "all-related-outcomes"
            || b.validity != "current-test-run"
            || !e.trusted_role_declarations
            || !e.complete_scan
            || e.minimum_per_returned_tuple == 0
            || ![&e.missing_descriptor, &e.missing_key, &e.unverified_content]
                .into_iter()
                .all(|s| s == "withhold")
            || !e.require_safe_transcript
            || self
                .roles
                .iter()
                .any(|(f, r)| !classify::name(f) || !classify::name(r))
            || self.scopes.is_empty()
            || self
                .scopes
                .iter()
                .any(|(k, s)| !classify::name(k) || s.dataset != b.dataset || !s.valid())
            || self.source.is_empty()
            || self.source.iter().any(|(name, r)| {
                !classify::name(name)
                    || !classify::name(&r.assurance)
                    || ![
                        &r.permitted_shapes,
                        &r.deny_selectable,
                        &r.deny_filterable,
                        &r.deny_orderable,
                    ]
                    .into_iter()
                    .all(|v| listed(v))
                    || r.permitted_shapes.iter().any(|n| {
                        if self.event_control() {
                            !matches!(n.as_str(), "event-terms" | "event-arm")
                        } else {
                            !matches!(n.as_str(), "visits" | "discovery" | "reference")
                        }
                    })
                    || r.compute_floor.is_some_and(|n| n > 4)
                    || r.delivery_floor.is_some_and(|n| n > 4)
                    || r.compute_ceiling.is_some_and(|n| n > 2)
                    || r.delivery_ceiling.is_some_and(|n| n > 2)
            })
        {
            return Err(Failure::Denied);
        }
        if self.role_floors.iter().any(|(k, &v)| {
            !self.roles.values().any(|r| r == k) && !self.activate.iter().any(|r| &r.role == k)
                || !(1..=4).contains(&v)
        }) {
            return Err(Failure::Denied);
        }
        classify::validate(&self.profiles, &self.rules, &self.activate)?;
        self.limits.check()
    }
}

// Keep the first visible pilot separate from the general grammar. These are
// the roles selected by its authorization, not a CDISC dictionary.
const LAB: [(&str, &str, Family); 6] = [
    ("PARAMCD", "test-code", Family::String),
    ("PARAM", "test-label", Family::String),
    ("AVISIT", "visit-label", Family::String),
    ("AVISITN", "visit-position", Family::Numeric),
    ("USUBJID", "private-support-key", Family::String),
    ("AVAL", "private-measurement", Family::Numeric),
];

#[derive(Clone, Copy)]
pub(super) struct Route {
    pub role_floor: Level,
    pub compute: Option<Grant>,
    pub delivery: Option<Grant>,
    pub inherited: Level,
    pub minimum: usize,
    pub empty: bool,
    pub output: Output,
    pub singleton: Singleton,
    pub computation: Finding,
    pub combined: Finding,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) struct Decision {
    pub level: Level,
    pub review: bool,
}

impl Route {
    fn assess(
        &self,
        receipt: &mut Receipt,
        stage: Stage,
        floor: Level,
        check: Check,
        exposure: bool,
        feasibility: bool,
    ) -> Result<Decision> {
        let (level, action) = receipt.assess(
            Facts {
                role_floor: self.role_floor.max(Level::Minimal),
                stage,
                grant: match stage {
                    Stage::Compute => self.compute,
                    Stage::Deliver => self.delivery,
                },
                query_floor: floor,
                required_checks: check,
                confirmed_exposure: exposure,
            },
            feasibility,
        );
        let level = level.ok_or(if action == Action::NeedEvidence {
            Failure::Evidence
        } else {
            Failure::Denied
        })?;
        match action {
            Action::Execute | Action::Release => Ok(Decision {
                level,
                review: false,
            }),
            Action::Review => Ok(Decision {
                level,
                review: true,
            }),
            Action::Block => Err(Failure::Prohibited),
            _ => Err(Failure::Denied),
        }
    }

    pub fn before(&self, receipt: &mut Receipt) -> Result<Decision> {
        let q = self.assess(
            receipt,
            Stage::Compute,
            self.inherited.max(level(self.computation.floor)?),
            self.computation.check(),
            self.computation.exposure,
            false,
        )?;
        // A compute grant does not justify a scan with no possible delivery.
        self.assess(
            receipt,
            Stage::Deliver,
            q.level.max(level(self.combined.floor)?),
            self.combined.check(),
            self.combined.exposure,
            true,
        )?;
        Ok(q)
    }

    pub fn candidate(
        &self,
        receipt: &mut Receipt,
        q: Decision,
        answer: &Answer,
        findings: Finding,
    ) -> Result<Decision> {
        if self.output != Output::Values {
            return Err(Failure::Denied);
        }
        let mut floor = q
            .level
            .max(level(self.combined.floor)?)
            .max(level(findings.floor)?);
        if self.singleton == Singleton::Review && answer.minimum_support() == Some(1) {
            floor = floor.max(Level::High);
        }
        let check = if answer.empty() && !self.empty
            || answer.minimum_support().is_some_and(|n| {
                n < self.minimum || (n == 1 && self.singleton == Singleton::Withhold)
            }) {
            Check::Fail
        } else {
            findings.check()
        };
        self.assess(
            receipt,
            Stage::Deliver,
            floor,
            check,
            findings.exposure || self.combined.exposure,
            false,
        )
    }

    pub fn reference(
        &self,
        receipt: &mut Receipt,
        q: Decision,
        findings: Finding,
    ) -> Result<Decision> {
        if self.output != Output::Reference {
            return Err(Failure::Denied);
        }
        self.assess(
            receipt,
            Stage::Deliver,
            q.level
                .max(level(self.combined.floor)?)
                .max(level(findings.floor)?),
            findings.check(),
            findings.exposure || self.combined.exposure,
            false,
        )
    }
}

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Finding {
    pub floor: u8,
    pub exposure: bool,
    pub verified: bool,
}
impl Finding {
    fn check(self) -> Check {
        if self.verified {
            Check::Pass
        } else {
            Check::Unknown
        }
    }
}

pub(super) struct Prepared<'a> {
    prior_terms: Option<&'a events::Prior>,
    plan: Plan<'a>,
    route: Route,
    pub compute: Decision,
    pub evidence: serde_json::Value,
    operation: Op,
    columns: Vec<String>,
    terminology: Vec<&'static str>,
}

pub(super) enum Candidate {
    Validated(Vec<&'static str>),
    Reference(Decision),
    Values(Decision, Vec<String>, Vec<Vec<serde_json::Value>>),
}

// Only these checks cross the protected assessment channel. No observed
// values, contributors, row totals or identifiers are needed there.
#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Summary {
    pub empty: bool,
    pub support_met: Option<bool>,
}

impl Prepared<'_> {
    pub fn reconsider(
        &self,
        receipt: &mut Receipt,
        previous: Level,
        findings: Finding,
    ) -> Result<()> {
        let d = self.route.assess(
            receipt,
            Stage::Deliver,
            previous.max(level(findings.floor)?),
            findings.check(),
            findings.exposure,
            false,
        )?;
        if !d.review || d.level != previous {
            return Err(Failure::Denied);
        }
        Ok(())
    }
    pub fn validation(&self) -> bool {
        self.operation == Op::Validate
    }
    pub fn perform(
        self,
        permit: super::ledger::Execution<'_>,
        check_row: impl FnMut() -> Result<()>,
        after_scan: impl FnOnce(Summary) -> Result<Finding>,
    ) -> Result<Candidate> {
        let receipt =
            permit.authorize(&self.evidence, self.compute.review && !self.validation())?;
        if self.validation() {
            return Ok(Candidate::Validated(self.terminology));
        }
        receipt.check(&["R08", "R09"]);
        if self.route.output == Output::Values {
            receipt.check(&["R01", "R02", "R03", "R04", "R05"]);
        }
        let answer = self
            .plan
            .execute_checked(&mut receipt.scan_started, check_row)?;
        receipt.complete = true;
        receipt.check(&["R06", "R07"]);
        let summary = Summary {
            empty: answer.empty(),
            support_met: if self.route.output == Output::Values {
                answer.minimum_support().map(|n| n >= self.route.minimum)
            } else {
                None
            },
        };
        receipt.summary = Some(summary);
        let mut finding = after_scan(summary)?;
        if let Some(prior) = self.prior_terms {
            prior.assess(&answer, self.route.minimum, &mut finding)?;
        }
        receipt.finding = Some(finding);
        match self.route.output {
            Output::Reference => Ok(Candidate::Reference(self.route.reference(
                receipt,
                self.compute,
                finding,
            )?)),
            Output::Values => {
                let d = self
                    .route
                    .candidate(receipt, self.compute, &answer, finding)?;
                Ok(Candidate::Values(d, self.columns, answer.rows()?))
            }
        }
    }
}

#[derive(Clone, Serialize)]
pub(super) struct Lineage {
    pub source: String,
    pub keys: Vec<String>,
    pub steps: Vec<Step>,
    pub floor: Level,
}

pub(super) struct Context<'a> {
    pub source: &'a Source,
    pub access: &'a Access,
    pub assurance: &'a Assurance,
    pub request: &'a Request,
    pub parent: Option<&'a Lineage>,
    pub started: Instant,
}

impl Policy {
    pub(super) fn prepare<'a>(
        &self,
        ctx: Context<'a>,
        receipt: &mut Receipt,
    ) -> Result<Prepared<'a>> {
        let Context {
            source,
            access,
            assurance: a,
            request,
            parent,
            started,
        } = ctx;
        let mut expanded = Vec::new();
        let mut inherited = Level::NoNewRisk;
        match (&request.result_ref, parent) {
            (None, None) if request.source == self.binding.dataset => {}
            (Some(token), Some(lineage))
                if request.source == "RESULT_REF"
                    && lineage.source == self.binding.dataset
                    && lineage.keys.len() == lineage.steps.len()
                    && lineage.keys.len() < self.limits.plan_nodes
                    && lineage.keys.last() == Some(&crate::gateway::hash(token.as_bytes())) =>
            {
                expanded.extend_from_slice(&lineage.steps);
                inherited = lineage.floor;
            }
            _ => return Err(Failure::Denied),
        }
        let output = request.output;
        let step = &request.step;
        expanded.push(step.clone());
        let steps = &expanded;
        receipt.check(&["Q09", "Q10"]);
        let e = &self.evidence;
        // A known prohibition takes precedence over a separate policy
        // denial or missing evidence. Only the private receipt differs.
        receipt.check(&["Q03", "Q04"]);
        if steps
            .iter()
            .flat_map(Step::names)
            .any(|n| n == e.private_distinct_key)
        {
            return Err(Failure::Prohibited);
        }
        let r = self.source.get(&a.profile).ok_or(Failure::Denied)?;
        if !a.channels_safe {
            receipt.restricted = Some("unsafe_transcript");
            return Err(Failure::Denied);
        }
        if !a.prior_history {
            receipt.restricted = Some("unknown_history");
            return Err(Failure::Evidence);
        }
        if a.assertion != r.assurance {
            return Err(Failure::Evidence);
        }
        receipt.check(&["Q08"]);
        let values = output == Output::Values;
        if values && !step.distinct {
            return Err(Failure::Denied);
        }
        let minimum = e
            .minimum_per_returned_tuple
            .max(r.minimum_per_returned_tuple.unwrap_or(0))
            .max(if self.limits.singleton_action == Singleton::Withhold {
                2
            } else {
                1
            });
        if values && !a.linkage {
            receipt.restricted = Some("unverified_key");
            return Err(Failure::Evidence);
        }
        let laboratory = self.binding.dataset == "ADLB"
            && a.authorized_schedule
            && a.parameter_absence
            && a.guaranteed_support >= minimum
            && e.authorize_parameter_absence
            && e.authorize_complete_schedule;
        if values
            && (steps.len() != 1
                || e.private_distinct_key != "USUBJID"
                || !a.content
                || !(laboratory || self.event_control()))
        {
            return Err(Failure::Evidence);
        }
        receipt.check(&["Q05", "Q06"]);
        let mut candidates = self
            .scopes
            .iter()
            .filter(|(_, s)| s.covers(steps, output, r));
        let (name, scope) = candidates.next().ok_or(Failure::Denied)?;
        if candidates.next().is_some() {
            return Err(Failure::Denied);
        }
        let empty = scope.shape(step, r)?;
        if let Some(prior) = &a.prior_terms {
            prior.verify(self, scope)?;
        }
        let visible = scope
            .visible
            .iter()
            .filter(|n| {
                access.visible && access.metadata.contains(*n) && access.compute.contains(*n)
            })
            .cloned()
            .collect::<Set<_>>();
        let fields: &[_] = if self.event_control() {
            &events::FIELDS
        } else {
            &LAB
        };
        let required = fields
            .iter()
            .take_while(|(n, _, _)| *n != "USUBJID")
            .map(|&(n, _, _)| n.to_owned())
            .collect::<Vec<_>>();
        let evidence = values.then_some(Evidence {
            key: &e.private_distinct_key,
            required: &required,
        });
        let (plan, (binding, route, compute)) = Plan::bind_under(
            source,
            steps,
            &visible,
            evidence,
            &self.limits,
            started,
            |schema| {
                let binding = classify::Rules {
                    profiles: &self.profiles,
                    rules: &self.rules,
                    roles: &self.roles,
                    auto: &self.activate,
                }
                .resolve(
                    &self.binding.dataset,
                    schema,
                    &a.declarations,
                    &r.attributes,
                )?;
                let dims = binding.dimensions(steps)?;
                if !dims.within(
                    self.limits.max_patient_specific_dimensions,
                    self.limits.max_quasi_identifier_dimensions,
                ) || !dims.within(
                    r.max_patient_specific_dimensions,
                    r.max_quasi_identifier_dimensions,
                ) {
                    return Err(Failure::Denied);
                }
                if values {
                    for &(field, role, family) in fields {
                        if binding.roles.get(field).map(String::as_str) != Some(role)
                            || !schema
                                .fields
                                .iter()
                                .any(|f| f.name == field && Family::of(f.data_type) == Some(family))
                            || field == "USUBJID" && !binding.fields[field].identifier
                            || matches!(field, "AVAL" | "AEDECOD")
                                && !binding.fields[field].patient_specific
                        {
                            return Err(Failure::Evidence);
                        }
                    }
                }
                let floor = steps
                    .iter()
                    .flat_map(Step::names)
                    .filter_map(|n| self.role_floors.get(&binding.roles[n]))
                    .copied()
                    .max()
                    .unwrap_or(1);
                let route = Route {
                    role_floor: level(floor)?,
                    output,
                    singleton: self.limits.singleton_action,
                    computation: a.computation,
                    combined: a.combined,
                    inherited,
                    minimum,
                    empty,
                    compute: scope.grant(Stage::Compute, r, a.review_available)?,
                    delivery: scope.grant(Stage::Deliver, r, a.review_available)?,
                };
                let compute = route.before(receipt)?;
                Ok((binding, route, compute))
            },
        )?;
        let terminology = if request.op == Op::Validate {
            step.predicates
                .iter()
                .map(|p| {
                    let (Some(list), crate::Scalar::Text(text)) =
                        (source.binding.codelist(&p.column), &p.value)
                    else {
                        return Ok("unverified");
                    };
                    let released = access.releases(&p.column, list);
                    if !released {
                        return Ok("unverified");
                    }
                    receipt.definition(&p.column, list.version(), released)?;
                    Ok(if list.contains(text) {
                        "declared"
                    } else {
                        "absent_from_version"
                    })
                })
                .collect::<Result<Vec<_>>>()?
        } else {
            Vec::new()
        };
        Ok(Prepared {
            prior_terms: a.prior_terms.as_ref(),
            plan,
            operation: request.op,
            columns: step.columns.clone(),
            terminology,
            route,
            compute,
            evidence: serde_json::json!({"request":request, "lineage":parent, "scope":name,
                "content":source.content, "revision":self.revision, "roles":binding.roles, "profiles":binding.matches,
                "compute":compute.level,"review":compute.review,"assurance":a, "preflight":receipt.record()}),
        })
    }
}
