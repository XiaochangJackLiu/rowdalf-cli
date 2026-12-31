//! Constant-sized diagnostics for private denials, with a separate bounded
//! allowlist of repair messages for independently visible technical failures.
use super::{
    Failure,
    ledger::DENIED,
    risk::{self, Action, Preflight},
};

const ERRORS: &[&[u8]] = &[
    b"{\"error\":\"invalid_request\",\"version\":2}\n",
    b"{\"error\":\"expected_select\",\"version\":2}\n",
    b"{\"error\":\"unsupported_operation\",\"version\":2}\n",
    b"{\"error\":\"expected_text\",\"version\":2}\n",
    b"{\"error\":\"expected_integer\",\"version\":2}\n",
    b"{\"error\":\"expected_number\",\"version\":2}\n",
    b"{\"error\":\"expected_boolean\",\"version\":2}\n",
];

pub(super) fn is_error(status: u8, bytes: &[u8]) -> bool {
    matches!((status, bytes), (3, DENIED)) || status == 2 && ERRORS.contains(&bytes)
}

impl Failure {
    pub(super) fn reply(self) -> (u8, &'static [u8]) {
        let preflight = match self {
            Self::InvalidRequest => return (2, ERRORS[0]),
            Self::Syntax => Preflight::Syntax,
            Self::Unsupported => Preflight::UnsupportedOperator,
            Self::Type(_) => Preflight::TypeMismatch { visible_type: true },
            _ => Preflight::Unbound,
        };
        let n = match risk::decide(Err(preflight)).1 {
            Action::CorrectSyntax => 1,
            Action::Unsupported => 2,
            Action::CorrectType => match self {
                Self::Type("string" | "factor") => 3,
                Self::Type("integer") => 4,
                Self::Type("number") => 5,
                Self::Type("boolean") => 6,
                _ => return (3, DENIED),
            },
            _ => return (3, DENIED),
        };
        (2, ERRORS[n])
    }
}
