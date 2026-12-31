//! Restricted v2 data protocol. The transport never carries policy, audience,
//! a caller-selected cut, review authority or a submission identifier.
mod classify;
mod controller;
mod engine;
#[cfg(all(
    feature = "private-qualification",
    any(target_os = "linux", target_os = "macos")
))]
pub(super) mod installed;
mod ledger;
pub(super) mod policy;
mod receipt;
mod risk;
mod sql;
mod wire;

use crate::Equality;
use serde::{Deserialize, Deserializer, Serialize};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Failure {
    InvalidRequest,
    Syntax(Hint),
    Unsupported,
    Prohibited,
    Type(&'static str),
    Denied,
    Stale,
    SourceChanged,
    Evidence,
    MissingKey,
    Limit,
    Scan,
    Interrupted,
    Unavailable,
    Duplicate,
    ReviewClosed,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Hint {
    Select,
    Identifier,
    From,
    By,
    Equality,
    Literal,
    Malformed,
}

type Result<T> = std::result::Result<T, Failure>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Envelope {
    version: u32,
    command: Command,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Command {
    op: Op,
    sql: String,
    #[serde(default)]
    output: Output,
    #[serde(default, deserialize_with = "reference")]
    result_ref: Option<String>,
}

fn reference<'de, D: Deserializer<'de>>(de: D) -> std::result::Result<Option<String>, D::Error> {
    // An omitted reference and an explicit null must not mean the same thing.
    String::deserialize(de).map(Some)
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Op {
    Query,
    Validate,
}

#[derive(Clone, Copy, Debug, Default, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
enum Output {
    #[default]
    Reference,
    Values,
}

#[derive(Serialize)]
pub(super) struct Request {
    op: Op,
    output: Output,
    result_ref: Option<String>,
    source: String,
    step: Step,
}

// Store the predicates in request order, including redundant predicates.
// Both adapters must retain all dependencies through authorization.
#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Step {
    columns: Vec<String>,
    predicates: Vec<Equality>,
    distinct: bool,
    order: Vec<String>,
}

impl Request {
    pub(super) fn decode(bytes: &[u8]) -> Result<Self> {
        if bytes.len() > crate::REQUEST_LIMIT as usize {
            return Err(Failure::InvalidRequest);
        }
        let Envelope { version, command } =
            serde_json::from_slice(bytes).map_err(|_| Failure::InvalidRequest)?;
        if version != 2 {
            return Err(Failure::InvalidRequest);
        }
        let (source, step) = sql::parse(&command.sql)?;
        if (source == "RESULT_REF") != command.result_ref.is_some()
            || command
                .result_ref
                .as_ref()
                .is_some_and(|r| r.is_empty() || r.len() > 256)
        {
            return Err(Failure::InvalidRequest);
        }
        Ok(Self {
            op: command.op,
            output: command.output,
            result_ref: command.result_ref,
            source,
            step,
        })
    }
}

#[cfg(test)]
mod tests;
