//! Constant diagnostics for private denials and a bounded allowlist of repair
//! messages for independently visible technical failures.
use super::{
    Failure, Hint,
    ledger::DENIED,
    risk::{self, Action, Preflight},
};

macro_rules! diagnostics {
    ($($id:ident = $message:literal),+ $(,)?) => {
        $(const $id: &[u8] = concat!("{\"error\":\"", $message, "\",\"version\":2}\n").as_bytes();)+
        const ERRORS: &[&[u8]] = &[$($id),+];
    };
}

diagnostics! {
    INVALID = "invalid_request",
    UNSUPPORTED = "unsupported_operation",
    SELECT = "expected_select",
    IDENTIFIER = "expected_identifier",
    FROM = "expected_from",
    BY = "expected_by",
    EQUALITY = "expected_equality",
    LITERAL = "expected_literal",
    SYNTAX = "syntax_error",
    TEXT = "expected_text",
    INTEGER = "expected_integer",
    NUMBER = "expected_number",
    BOOLEAN = "expected_boolean",
}

pub(super) fn is_error(status: u8, bytes: &[u8]) -> bool {
    matches!((status, bytes), (3, DENIED)) || status == 2 && ERRORS.contains(&bytes)
}

impl Failure {
    pub(super) fn reply(self) -> (u8, &'static [u8]) {
        let preflight = match self {
            Self::InvalidRequest => return (2, INVALID),
            Self::Syntax(_) => Preflight::Syntax,
            Self::Unsupported => Preflight::UnsupportedOperator,
            Self::Type(_) => Preflight::TypeMismatch { visible_type: true },
            _ => Preflight::Unbound,
        };
        let bytes = match (risk::decide(Err(preflight)).1, self) {
            (Action::CorrectSyntax, Self::Syntax(hint)) => match hint {
                Hint::Select => SELECT,
                Hint::Identifier => IDENTIFIER,
                Hint::From => FROM,
                Hint::By => BY,
                Hint::Equality => EQUALITY,
                Hint::Literal => LITERAL,
                Hint::Malformed => SYNTAX,
            },
            (Action::Unsupported, _) => UNSUPPORTED,
            (Action::CorrectType, Self::Type("string" | "factor")) => TEXT,
            (Action::CorrectType, Self::Type("integer")) => INTEGER,
            (Action::CorrectType, Self::Type("number")) => NUMBER,
            (Action::CorrectType, Self::Type("boolean")) => BOOLEAN,
            _ => return (3, DENIED),
        };
        (2, bytes)
    }
}
