pub mod gateway;
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use std::io::{Read, Write};

const REQUEST_LIMIT: u64 = 64 * 1024;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Request {
    pub version: u32,
    pub command: Command,
    pub request_id: Option<String>,
    pub session_id: Option<String>,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
pub enum Command {
    Discover {},
    Describe {
        dataset: String,
    },
    Query {
        dataset: String,
        equals: Equality,
        columns: Vec<String>,
    },
    Expose {
        handle: String,
        columns: Vec<String>,
    },
    Audit {
        event: String,
    },
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Equality {
    pub column: String,
    pub value: Scalar,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(untagged)]
pub enum Scalar {
    Text(String),
    Number(serde_json::Number),
    Boolean(bool),
}

#[derive(Serialize)]
pub struct Field {
    pub name: String,
    pub data_type: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub label: Option<String>,
}

#[derive(Serialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Approved {
    Discovery {
        datasets: Vec<String>,
    },
    Description {
        fields: Vec<Field>,
    },
    Handle {
        handle: String,
    },
    Exposure {
        columns: Vec<String>,
        rows: Vec<Vec<Scalar>>,
    },
    Audit {
        decision: String,
    },
}

#[derive(Clone, Copy, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Failure {
    InvalidRequest,
    UnsupportedVersion,
    Denied,
}

#[derive(Serialize)]
#[serde(untagged)]
enum Outcome {
    Success { result: Approved },
    Error { error: Failure },
}

#[derive(Serialize)]
struct Response {
    version: u32,
    #[serde(flatten)]
    outcome: Outcome,
}

fn valid_dataset(id: &str) -> bool {
    !id.contains(['\\', '\0']) && id.split('/').all(|part| !matches!(part, "" | "." | ".."))
}

fn valid_columns(columns: &[String]) -> bool {
    let mut seen = HashSet::new();
    !columns.is_empty() && columns.iter().all(|s| !s.is_empty() && seen.insert(s))
}

fn parse(input: impl Read) -> Result<Request, Failure> {
    let mut bytes = Vec::new();
    input
        .take(REQUEST_LIMIT + 1)
        .read_to_end(&mut bytes)
        .map_err(|_| Failure::InvalidRequest)?;
    if bytes.len() as u64 > REQUEST_LIMIT {
        return Err(Failure::InvalidRequest);
    }
    let request: Request = serde_json::from_slice(&bytes).map_err(|_| Failure::InvalidRequest)?;
    if request.version != 1 {
        return Err(Failure::UnsupportedVersion);
    }
    let valid = match &request.command {
        Command::Discover {} => true,
        Command::Describe { dataset } => valid_dataset(dataset),
        Command::Query {
            dataset,
            equals,
            columns,
        } => valid_dataset(dataset) && !equals.column.is_empty() && valid_columns(columns),
        Command::Expose { handle, columns } => !handle.is_empty() && valid_columns(columns),
        Command::Audit { event } => !event.is_empty(),
    };
    if !valid {
        return Err(Failure::InvalidRequest);
    }
    Ok(request)
}

pub fn serve_once(
    input: impl Read,
    mut output: impl Write,
    handler: impl FnOnce(&Request) -> Result<Approved, Failure>,
) -> std::io::Result<u8> {
    let response = parse(input).and_then(|request| {
        let result = handler(&request)?;
        match (&request.command, &result) {
            (Command::Discover { .. }, Approved::Discovery { .. })
            | (Command::Describe { .. }, Approved::Description { .. })
            | (Command::Query { .. }, Approved::Handle { .. })
            | (Command::Expose { .. }, Approved::Exposure { .. })
            | (Command::Audit { .. }, Approved::Audit { .. }) => Ok(result),
            _ => Err(Failure::Denied),
        }
    });
    let (outcome, code) = match response {
        Ok(result) => (Outcome::Success { result }, 0),
        Err(error) => {
            let code = match error {
                Failure::Denied => 3,
                _ => 2,
            };
            (Outcome::Error { error }, code)
        }
    };
    serde_json::to_writer(
        &mut output,
        &Response {
            version: 1,
            outcome,
        },
    )?;
    output.write_all(b"\n")?;
    output.flush()?;
    Ok(code)
}
