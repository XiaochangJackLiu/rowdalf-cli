//! The two-stage decision matrix. A review decision here means hold only.
//! A durable controller must verify authority and consume it before resumption.
use Action::*;
use Level::*;
use Stage::*;

#[derive(
    Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, serde::Serialize, serde::Deserialize,
)]
pub(super) enum Level {
    NoNewRisk,
    Minimal,
    Medium,
    High,
    Prohibited,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Stage {
    Compute,
    Deliver,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Action {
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
pub(super) enum Preflight {
    Syntax,
    UnsupportedOperator,
    Unbound,
    TypeMismatch { visible_type: bool },
}

#[derive(Clone, Copy)]
pub(super) enum Check {
    Pass,
    Fail,
    Unknown,
}

#[derive(Clone, Copy)]
pub(super) struct Grant {
    pub floor: Level,
    pub automatic: Option<Level>,
    pub reviewable: bool,
}

#[derive(Clone, Copy)]
pub(super) struct Facts {
    pub role_floor: Level,
    pub stage: Stage,
    pub grant: Option<Grant>,
    pub query_floor: Level,
    pub required_checks: Check,
    pub confirmed_exposure: bool,
}

pub(super) fn decide(input: Result<Facts, Preflight>) -> (Option<Level>, Action) {
    let a = match input {
        Ok(a) => a,
        Err(error) => {
            let response = match error {
                Preflight::Syntax => CorrectSyntax,
                Preflight::UnsupportedOperator => Unsupported,
                Preflight::TypeMismatch { visible_type: true } => CorrectType,
                Preflight::Unbound
                | Preflight::TypeMismatch {
                    visible_type: false,
                } => Deny,
            };
            return (None, response);
        }
    };
    let floor = a.role_floor.max(a.query_floor);
    if floor == Prohibited || a.confirmed_exposure {
        return (Some(Prohibited), Block);
    }
    let stop = if a.stage == Compute { Deny } else { Withhold };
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
    let action = if automatic {
        a.stage.proceed()
    } else if grant.reviewable {
        Review
    } else {
        stop
    };
    (Some(level), action)
}

impl Stage {
    pub fn proceed(self) -> Action {
        match self {
            Compute => Execute,
            Deliver => Release,
        }
    }
}
