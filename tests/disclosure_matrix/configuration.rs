//! Test-only policy calculation for the worked group in docs/defining-risk.md.
//! The group and every use of a role must already be authorized by the caller's
//! trusted resolver. This fixture cannot establish that trust.

use super::*;
use serde::Deserialize;

const GUIDE: &str = include_str!("../../docs/defining-risk.md");
const GROUP: &str = "teae_terms";
const ROLES: &[&str] = &["preferred_term", "treatment_emergent_flag"];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Central {
    policy: CentralPolicy,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct CentralPolicy {
    risk: Risk,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Risk {
    role_floor: BTreeMap<String, u8>,
    group: BTreeMap<String, Rule>,
}
#[derive(Deserialize, Clone, Copy)]
#[serde(deny_unknown_fields)]
struct Rule {
    compute_floor: u8,
    delivery_floor: u8,
    auto_compute_through: u8,
    auto_deliver_through: u8,
    review_compute: bool,
    review_delivery: bool,
    minimum_subjects: NonZeroUsize,
    high_risk_below: NonZeroUsize,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Local {
    risk: Restrictions,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Restrictions {
    group: BTreeMap<String, Restriction>,
}
#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
struct Restriction {
    compute_floor: Option<u8>,
    delivery_floor: Option<u8>,
    auto_compute_through: Option<u8>,
    auto_deliver_through: Option<u8>,
    review_compute: Option<bool>,
    review_delivery: Option<bool>,
    minimum_subjects: Option<NonZeroUsize>,
    high_risk_below: Option<NonZeroUsize>,
}

fn fragments() -> (&'static str, &'static str) {
    let blocks: Vec<_> = GUIDE
        .split("```toml\n")
        .skip(1)
        .map(|s| s.split_once("\n```").unwrap().0)
        .collect();
    assert_eq!(blocks.len(), 2);
    (blocks[0], blocks[1])
}

fn parse(global: &str, source: Option<&str>) -> Result<Risk, &'static str> {
    let mut risk = toml::from_str::<Central>(global)
        .map_err(|_| "invalid central TOML")?
        .policy
        .risk;
    if risk.group.is_empty()
        || risk.role_floor.is_empty()
        || risk.role_floor.values().any(|n| !(1..=4).contains(n))
        || risk.group.values().any(|r| !r.valid())
    {
        return Err("invalid observed policy");
    }
    if let Some(source) = source {
        let local = toml::from_str::<Local>(source).map_err(|_| "invalid source TOML")?;
        for (id, restriction) in local.risk.group {
            risk.group
                .get_mut(&id)
                .ok_or("unknown group")?
                .tighten(restriction)?;
        }
    }
    Ok(risk)
}

impl Rule {
    fn valid(&self) -> bool {
        (1..=4).contains(&self.compute_floor)
            && (1..=4).contains(&self.delivery_floor)
            && self.auto_compute_through <= 2
            && self.auto_deliver_through <= 2
            && self.minimum_subjects <= self.high_risk_below
    }

    fn tighten(&mut self, s: Restriction) -> Result<(), &'static str> {
        let next = Self {
            compute_floor: s.compute_floor.unwrap_or(self.compute_floor),
            delivery_floor: s.delivery_floor.unwrap_or(self.delivery_floor),
            auto_compute_through: s.auto_compute_through.unwrap_or(self.auto_compute_through),
            auto_deliver_through: s.auto_deliver_through.unwrap_or(self.auto_deliver_through),
            review_compute: s.review_compute.unwrap_or(self.review_compute),
            review_delivery: s.review_delivery.unwrap_or(self.review_delivery),
            minimum_subjects: s.minimum_subjects.unwrap_or(self.minimum_subjects),
            high_risk_below: s.high_risk_below.unwrap_or(self.high_risk_below),
        };
        if !next.valid()
            || next.compute_floor < self.compute_floor
            || next.delivery_floor < self.delivery_floor
            || next.auto_compute_through > self.auto_compute_through
            || next.auto_deliver_through > self.auto_deliver_through
            || next.review_compute && !self.review_compute
            || next.review_delivery && !self.review_delivery
            || next.minimum_subjects < self.minimum_subjects
            || next.high_risk_below < self.high_risk_below
        {
            return Err("invalid or weaker source rule");
        }
        *self = next;
        Ok(())
    }
}

fn level(value: u8) -> Level {
    [NoNewRisk, Minimal, Medium, High, Prohibited][value as usize]
}

// Exact observed list only. Empty results are outside this example's grant.
// 'history' is the inherited floor from the authorized plan and its context.
fn assess(
    risk: &Risk,
    group: &str,
    roles: &[&str],
    history: Level,
    stage: Stage,
    contributors: Option<usize>,
) -> (Option<Level>, Action) {
    let Some(rule) = risk.group.get(group) else {
        return (None, Deny);
    };
    if roles.is_empty() {
        return (None, NeedEvidence);
    }
    let mut q = history.max(level(rule.compute_floor)).max(Minimal);
    for role in roles {
        let Some(&floor) = risk.role_floor.get(*role) else {
            return (None, NeedEvidence);
        };
        q = q.max(level(floor));
    }
    let mut a = example(stage);
    a.operation = ObservedDimension;
    a.query_floor = q;
    let r = q.max(level(rule.delivery_floor));
    a.grant = Some(match stage {
        Compute => Grant {
            floor: q,
            automatic: Some(level(rule.auto_compute_through)),
            reviewable: rule.review_compute,
        },
        Deliver => Grant {
            floor: r,
            automatic: Some(level(rule.auto_deliver_through)),
            reviewable: rule.review_delivery,
        },
    });
    if stage == Deliver {
        match contributors {
            None => a.required_checks = Check::Unknown,
            Some(n) if n < rule.minimum_subjects.get() => a.required_checks = Check::Fail,
            Some(n) if n < rule.high_risk_below.get() => {
                a.grant.as_mut().unwrap().floor = r.max(High)
            }
            _ => {}
        }
    }
    route(Ok(a), None, 0)
}

fn worked(policy: &Risk, stage: Stage, n: Option<usize>) -> (Option<Level>, Action) {
    assess(policy, GROUP, ROLES, Minimal, stage, n)
}

// A request for values has to have a possible path to release before we
// authorize its scan. This uses only policy and the plan, never actual counts.
fn visible_request(risk: &Risk) -> (Option<Level>, Action) {
    let decision = worked(risk, Compute, None);
    let (Some(query_level), Execute | Review) = decision else {
        return decision;
    };
    let rule = risk.group[GROUP];
    let lower_bound = query_level.max(level(rule.delivery_floor));
    if lower_bound == Prohibited {
        return (Some(Prohibited), Block);
    }
    if lower_bound > level(rule.auto_deliver_through) && !rule.review_delivery {
        return (Some(query_level), Deny);
    }
    decision
}

#[test]
fn impossible_visible_delivery_stops_before_computation() {
    let (global, source) = fragments();
    let standard = parse(global, None).unwrap();
    assert_eq!(visible_request(&standard), (Some(Medium), Execute));
    let restricted = parse(global, Some(source)).unwrap();
    assert_eq!(visible_request(&restricted), (Some(High), Deny));
    let prohibited = parse(
        &global.replace("delivery_floor = 2", "delivery_floor = 4"),
        None,
    )
    .unwrap();
    assert_eq!(visible_request(&prohibited), (Some(Prohibited), Block));
    let sensitive = parse(
        &global.replace("preferred_term = 2", "preferred_term = 3"),
        None,
    )
    .unwrap();
    assert_eq!(visible_request(&sensitive), (Some(High), Review));
}

#[test]
fn documented_global_calculation_and_boundaries() {
    let (global, _) = fragments();
    let risk = parse(global, None).unwrap();
    assert_eq!(worked(&risk, Compute, None), (Some(Medium), Execute));
    for (n, grade, action) in [
        (0, Medium, Withhold),
        (4, Medium, Withhold),
        (5, High, Review),
        (6, High, Review),
        (9, High, Review),
        (10, Medium, Review),
        (12, Medium, Review),
    ] {
        assert_eq!(worked(&risk, Deliver, Some(n)), (Some(grade), action));
    }
    assert_eq!(worked(&risk, Deliver, None), (None, NeedEvidence));
}

#[test]
fn ceiling_changes_automation_without_regrading() {
    let (global, _) = fragments();
    let risk = parse(
        &global.replace("auto_deliver_through = 1", "auto_deliver_through = 2"),
        None,
    )
    .unwrap();
    assert_eq!(worked(&risk, Deliver, Some(10)), (Some(Medium), Release));
    assert_eq!(worked(&risk, Deliver, Some(6)), (Some(High), Review));
    assert_eq!(worked(&risk, Deliver, Some(4)), (Some(Medium), Withhold));
}

#[test]
fn highest_role_and_inherited_floor_win_regardless_of_order() {
    let (global, _) = fragments();
    let risk = parse(
        &global.replace("treatment_emergent_flag = 1", "treatment_emergent_flag = 3"),
        None,
    )
    .unwrap();
    for roles in [ROLES, &["treatment_emergent_flag", "preferred_term"]] {
        assert_eq!(
            assess(&risk, GROUP, roles, Minimal, Compute, None),
            (Some(High), Review)
        );
    }
    let risk = parse(global, None).unwrap();
    assert_eq!(
        assess(&risk, GROUP, ROLES, High, Deliver, Some(12)),
        (Some(High), Review)
    );
    assert_eq!(
        assess(&risk, GROUP, ROLES, Prohibited, Compute, None),
        (Some(Prohibited), Block)
    );
    assert_eq!(
        assess(&risk, GROUP, &["unknown"], Minimal, Compute, None),
        (None, NeedEvidence)
    );
    assert_eq!(
        assess(&risk, "unmatched", ROLES, Minimal, Compute, None),
        (None, Deny)
    );
}

#[test]
fn source_preserves_restrictions_and_cannot_release() {
    let (global, source) = fragments();
    let risk = parse(global, Some(source)).unwrap();
    let rule = risk.group[GROUP];
    assert_eq!(rule.minimum_subjects.get(), 8);
    assert_eq!(rule.high_risk_below.get(), 10);
    assert_eq!(worked(&risk, Compute, None), (Some(High), Review));
    assert_eq!(worked(&risk, Deliver, Some(12)), (Some(High), Withhold));
}

#[test]
fn reject_unsafe_or_malformed_settings() {
    let (global, source) = fragments();
    for setting in [
        "delivery_floor = 1",
        "auto_deliver_through = 2",
        "minimum_subjects = 4",
        "high_risk_below = 9",
        "typo = 1",
    ] {
        let weaker = format!("[risk.group.teae_terms]\n{setting}");
        assert!(parse(global, Some(&weaker)).is_err(), "{setting}");
    }
    assert!(parse(global, Some(&source.replace(GROUP, "unknown"))).is_err());
    let no_review = global.replace("review_compute = true", "review_compute = false");
    assert!(
        parse(
            &no_review,
            Some("[risk.group.teae_terms]\nreview_compute = true")
        )
        .is_err()
    );
    for (key, value) in [
        ("preferred_term = 2", "preferred_term = 0"),
        ("compute_floor = 1", "compute_floor = 5"),
        ("auto_deliver_through = 1", "auto_deliver_through = 3"),
        ("minimum_subjects = 5", "minimum_subjects = 0"),
        ("minimum_subjects = 5", "minimum_subjects = 11"),
    ] {
        assert!(parse(&global.replace(key, value), None).is_err(), "{value}");
    }
}
