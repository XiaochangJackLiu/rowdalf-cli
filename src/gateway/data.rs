use super::query::Plan;
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Default, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub(super) enum Mode {
    #[default]
    Sync,
    Async,
}

#[derive(Clone, Copy, Default, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub(super) enum Output {
    #[default]
    Reference,
    Rows,
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Query {
    pub dataset: Option<String>,
    pub result_ref: Option<String>,
    pub equals: crate::Equality,
    pub columns: Vec<String>,
    #[serde(default)]
    pub mode: Mode,
    #[serde(default)]
    pub output: Output,
    pub async_session: Option<String>,
}

impl Query {
    pub fn plan(&self) -> Plan {
        Plan {
            equals: self.equals.clone(),
            columns: self.columns.clone(),
            inherited: Vec::new(),
        }
    }
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]
pub(super) enum Command {
    Inventory {},
    Initialize {
        base: u64,
        epoch: u64,
        datasets: Vec<String>,
    },
    Refresh {
        base: u64,
        epoch: u64,
        datasets: Vec<String>,
    },
    Apply {
        base: u64,
        epoch: u64,
        project: String,
    },
    Lookup {
        role: String,
    },
    Explain {
        dataset: String,
        field: String,
    },
    Discover {},
    Describe {
        dataset: String,
    },
    Validate {
        dataset: String,
        equals: crate::Equality,
        columns: Vec<String>,
    },
    Query(Query),
    Expose {
        task_id: Option<String>,
        handle: Option<String>,
        columns: Option<Vec<String>>,
    },
    Audit {
        event: String,
    },
    OpenAsyncSession {},
    RenewAsyncSession {
        async_session: String,
    },
    EndAsyncSession {
        async_session: String,
    },
}

impl Command {
    pub fn valid(&self) -> bool {
        match self {
            Self::Inventory {} => true,
            Self::Initialize { datasets, .. } | Self::Refresh { datasets, .. } => {
                crate::valid_columns(datasets) && datasets.iter().all(|id| super::component(id))
            }
            Self::Apply { project, .. } => !project.is_empty(),
            Self::Lookup { role } => super::component(role),
            Self::Explain { dataset, field } => {
                super::component(dataset) && super::component(field)
            }
            Self::Discover {} | Self::OpenAsyncSession {} => true,
            Self::Describe { dataset } => crate::valid_dataset(dataset),
            Self::Validate {
                dataset,
                equals,
                columns,
            } => {
                crate::valid_dataset(dataset)
                    && !equals.column.is_empty()
                    && crate::valid_columns(columns)
            }
            Self::Query(q) => {
                let input = match (&q.dataset, &q.result_ref) {
                    (Some(id), None) => crate::valid_dataset(id),
                    (None, Some(id)) => !id.is_empty(),
                    _ => false,
                };
                input
                    && !q.equals.column.is_empty()
                    && crate::valid_columns(&q.columns)
                    && match (q.mode, &q.async_session) {
                        (Mode::Sync, None) => true,
                        (Mode::Async, Some(s)) => !s.is_empty(),
                        _ => false,
                    }
            }
            Self::Expose {
                task_id,
                handle,
                columns,
            } => match (task_id, handle, columns) {
                (Some(task), None, None) => !task.is_empty(),
                (None, Some(h), Some(c)) => !h.is_empty() && crate::valid_columns(c),
                _ => false,
            },
            Self::Audit { event } => !event.is_empty(),
            Self::EndAsyncSession { async_session } | Self::RenewAsyncSession { async_session } => {
                !async_session.is_empty()
            }
        }
    }
}
