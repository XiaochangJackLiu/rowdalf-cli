//! DS-00015 examples only. No SQL, patient files or production authority.
//! Inputs model trusted policy and prior checks. Never accept them from a caller.

use std::collections::{BTreeMap, BTreeSet};
use std::num::NonZeroUsize;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Level {
    NoNewRisk,
    Minimal,
    Medium,
    High,
    Prohibited,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Stage {
    Compute,
    Deliver,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Action {
    CorrectSyntax,
    CorrectType,
    Unsupported,
    Deny,
    Withhold,
    NeedEvidence,
    Review,
    Execute,
    Release,
    Block,
}
#[derive(Clone, Copy)]
enum Preflight {
    Syntax,
    UnsupportedOperator,
    MissingField,
    HiddenField,
    TypeMismatch { visible_type: bool },
}

#[derive(Clone, Copy)]
enum Use {
    Definition,
    ObservedDimension,
    Sensitive { subgroup: bool },
    SubjectTarget,
}
#[derive(Clone, Copy)]
enum Check {
    Pass,
    Fail,
    Unknown,
}

use Action::*;
use Level::*;
use Stage::*;
use Use::*;

// Token stand-ins for complete, protected bindings including exact literals.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Scope {
    stage: Stage,
    plan: u32,
    audience: u32,
    source: u32,
    policy: u32,
    history: u32,
    response: Option<u32>,
}
struct Approval {
    scope: Scope,
    expires: u64,
}
#[derive(Clone, Copy)]
struct Grant {
    floor: Level,
    automatic: Option<Level>,
    reviewable: bool,
}
#[derive(Clone, Copy)]
struct Assessment {
    operation: Use,
    scope: Scope,
    grant: Option<Grant>,
    query_floor: Level,
    required_checks: Check,
    confirmed_exposure: bool,
}

// This example consumes an approval. A real service must also authenticate
// the independent reviewer and durably prevent replay under concurrency.
fn route(
    input: Result<Assessment, Preflight>,
    approval: Option<Approval>,
    now: u64,
) -> (Option<Level>, Action) {
    let a = match input {
        Ok(a) => a,
        Err(error) => {
            let response = match error {
                Preflight::Syntax => CorrectSyntax,
                Preflight::UnsupportedOperator => Unsupported,
                Preflight::TypeMismatch { visible_type: true } => CorrectType,
                Preflight::MissingField
                | Preflight::HiddenField
                | Preflight::TypeMismatch {
                    visible_type: false,
                } => Deny,
            };
            return (None, response);
        }
    };
    let floor = match a.operation {
        Definition => NoNewRisk,
        ObservedDimension => Minimal,
        Sensitive { subgroup: false } => Medium,
        Sensitive { subgroup: true } => High,
        SubjectTarget => Prohibited,
    };
    let floor = floor.max(a.query_floor);
    if floor == Prohibited || a.confirmed_exposure {
        return (Some(Prohibited), Block);
    }
    let stop = if a.scope.stage == Compute {
        Deny
    } else {
        Withhold
    };
    let Some(grant) = a.grant else {
        return (None, stop);
    };
    let level = floor.max(grant.floor);
    if level == Prohibited {
        return (Some(level), Block);
    }
    match a.required_checks {
        Check::Fail => return (Some(level), stop),
        Check::Unknown => return (None, NeedEvidence),
        Check::Pass => {}
    }
    let automatic = level <= Medium && grant.automatic.is_some_and(|ceiling| level <= ceiling);
    let reviewed =
        grant.reviewable && approval.is_some_and(|p| p.scope == a.scope && now < p.expires);
    let action = if automatic || reviewed {
        match a.scope.stage {
            Compute => Execute,
            Deliver => Release,
        }
    } else if grant.reviewable {
        Review
    } else {
        stop
    };
    (Some(level), action)
}

// R02 and R05 on synthetic (tuple, participant) tokens.
fn support(rows: &[(u32, Option<u32>)], minimum: NonZeroUsize, absence_granted: bool) -> Check {
    if rows.is_empty() && !absence_granted {
        return Check::Fail;
    }
    let mut groups = BTreeMap::<u32, BTreeSet<u32>>::new();
    for &(tuple, person) in rows {
        let Some(person) = person else {
            return Check::Unknown;
        };
        groups.entry(tuple).or_default().insert(person);
    }
    if groups.values().any(|people| people.len() < minimum.get()) {
        Check::Fail
    } else {
        Check::Pass
    }
}

fn example(stage: Stage) -> Assessment {
    Assessment {
        operation: Sensitive { subgroup: false },
        scope: Scope {
            stage,
            plan: 1,
            audience: 2,
            source: 3,
            policy: 4,
            history: 5,
            response: (stage == Deliver).then_some(6),
        },
        query_floor: NoNewRisk,
        grant: Some(Grant {
            floor: NoNewRisk,
            automatic: Some(if stage == Compute { Medium } else { Minimal }),
            reviewable: true,
        }),
        required_checks: Check::Pass,
        confirmed_exposure: false,
    }
}

#[test]
fn preflight_failures_need_no_grade_or_review() {
    use Preflight::*;
    for (error, action) in [
        (Syntax, CorrectSyntax),
        (UnsupportedOperator, Unsupported),
        (TypeMismatch { visible_type: true }, CorrectType),
        (
            TypeMismatch {
                visible_type: false,
            },
            Deny,
        ),
        (MissingField, Deny),
        (HiddenField, Deny),
    ] {
        assert_eq!(route(Err(error), None, 0), (None, action));
    }
}

#[test]
fn five_levels_separate_computation_and_delivery() {
    for (operation, level, compute, deliver) in [
        (Definition, NoNewRisk, Execute, Release),
        (ObservedDimension, Minimal, Execute, Release),
        (Sensitive { subgroup: false }, Medium, Execute, Review),
        (Sensitive { subgroup: true }, High, Review, Review),
        (SubjectTarget, Prohibited, Block, Block),
    ] {
        for (stage, expected) in [(Compute, compute), (Deliver, deliver)] {
            let a = Assessment {
                operation,
                ..example(stage)
            };
            assert_eq!(route(Ok(a), None, 0), (Some(level), expected));
        }
    }
}

#[test]
fn tightening_policy_cannot_broaden_access() {
    for stage in [Compute, Deliver] {
        let mut a = example(stage);
        a.grant = Some(Grant {
            floor: High,
            automatic: Some(High),
            reviewable: true,
        });
        assert_eq!(route(Ok(a), None, 0), (Some(High), Review));
        let stop = if stage == Compute { Deny } else { Withhold };
        a.grant.as_mut().unwrap().reviewable = false;
        let approval = Approval {
            scope: a.scope,
            expires: 1,
        };
        assert_eq!(route(Ok(a), Some(approval), 0), (Some(High), stop));
        a.grant = None;
        let approval = Approval {
            scope: a.scope,
            expires: 1,
        };
        assert_eq!(route(Ok(a), Some(approval), 0), (None, stop));
    }
}

#[test]
fn repeated_events_do_not_mask_an_under_supported_term() {
    let k = NonZeroUsize::new(5).unwrap();
    for (n, expected) in [(1, Withhold), (4, Withhold), (5, Release), (6, Release)] {
        let rows: Vec<_> = (0..8)
            .map(|i| (1, Some(i)))
            .chain((0..6).map(|i| (2, Some(i % n))))
            .collect();
        let mut a = example(Deliver);
        a.required_checks = support(&rows, k, false);
        let approval = Approval {
            scope: a.scope,
            expires: 1,
        };
        assert_eq!(route(Ok(a), Some(approval), 0), (Some(Medium), expected));
    }
    let mut a = example(Deliver);
    a.required_checks = support(&[(1, None)], k, false);
    let approval = Approval {
        scope: a.scope,
        expires: 1,
    };
    assert_eq!(route(Ok(a), Some(approval), 0), (None, NeedEvidence));
}

#[test]
fn confirmed_disclosure_overrides_approval_and_grants() {
    for stage in [Compute, Deliver] {
        for check in [Check::Pass, Check::Unknown, Check::Fail] {
            let mut a = example(stage);
            a.required_checks = check;
            a.confirmed_exposure = true;
            let approval = Approval {
                scope: a.scope,
                expires: 1,
            };
            assert_eq!(route(Ok(a), Some(approval), 0), (Some(Prohibited), Block));
        }
    }
}

#[test]
fn approval_is_specific_to_stage_scope_and_time() {
    let s = example(Deliver).scope;
    for scope in [
        example(Compute).scope,
        Scope { plan: 9, ..s },
        Scope { audience: 9, ..s },
        Scope { source: 9, ..s },
        Scope { policy: 9, ..s },
        Scope { history: 9, ..s },
        Scope {
            response: Some(9),
            ..s
        },
    ] {
        let approval = Approval { scope, expires: 10 };
        assert_eq!(route(Ok(example(Deliver)), Some(approval), 1).1, Review);
    }
    let expired = Approval {
        scope: s,
        expires: 1,
    };
    assert_eq!(route(Ok(example(Deliver)), Some(expired), 1).1, Review);
    let mut a = example(Compute);
    a.operation = Sensitive { subgroup: true };
    let approval = Approval {
        scope: a.scope,
        expires: 10,
    };
    assert_eq!(route(Ok(a), Some(approval), 1).1, Execute);
}

#[test]
fn an_empty_answer_needs_independent_authority() {
    for (grant, expected) in [(false, Withhold), (true, Release)] {
        let mut a = example(Deliver);
        a.required_checks = support(&[], NonZeroUsize::new(5).unwrap(), grant);
        let approval = Approval {
            scope: a.scope,
            expires: 10,
        };
        assert_eq!(route(Ok(a), Some(approval), 1).1, expected);
    }
}

#[test]
fn delivery_retains_the_query_floor_even_for_a_narrow_projection() {
    let mut a = example(Deliver);
    a.operation = ObservedDimension;
    a.query_floor = High;
    assert_eq!(route(Ok(a), None, 0), (Some(High), Review));
}

#[test]
fn unknown_evidence_and_mandatory_failures_cannot_be_approved() {
    for stage in [Compute, Deliver] {
        let stop = if stage == Compute { Deny } else { Withhold };
        for (check, expected) in [(Check::Unknown, NeedEvidence), (Check::Fail, stop)] {
            let mut a = example(stage);
            a.required_checks = check;
            let approval = Approval {
                scope: a.scope,
                expires: 10,
            };
            assert_eq!(route(Ok(a), Some(approval), 1).1, expected);
        }
    }
}

#[path = "disclosure_matrix/configuration.rs"]
mod configuration;
