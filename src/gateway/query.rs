use super::principal::Principal;
use super::{
    Error, Result,
    audit::{Event, hash},
    schema::Schema,
    store,
};
use crate::{Equality, Scalar};
use rusqlite::{OptionalExtension, Transaction, params};
use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, PartialEq)]
pub(super) enum Cell {
    Missing,
    Text(String),
    Integer(i128),
    Real(f64),
    Boolean(bool),
}

impl Cell {
    pub(super) fn into_json(self) -> Result<serde_json::Value> {
        use serde_json::{Number, Value};
        Ok(match self {
            Self::Missing => Value::Null,
            Self::Text(s) => Value::String(s),
            Self::Integer(n) => Value::Number(Number::from_i128(n).ok_or(Error::Denied)?),
            Self::Real(x) => Value::Number(Number::from_f64(x).ok_or(Error::Denied)?),
            Self::Boolean(v) => Value::Bool(v),
        })
    }

    pub(super) fn literal(value: &Scalar, kind: &str) -> Result<Self> {
        match (kind, value) {
            ("string" | "factor", Scalar::Text(s)) => Ok(Self::Text(s.clone())),
            ("boolean", Scalar::Boolean(b)) => Ok(Self::Boolean(*b)),
            ("integer", Scalar::Number(n)) => n
                .as_i64()
                .map(i128::from)
                .or_else(|| n.as_u64().map(i128::from))
                .map(Self::Integer)
                .ok_or(Error::Denied),
            ("number", Scalar::Number(n)) => {
                let value = n.as_f64().ok_or(Error::Denied)?;
                if value.fract() == 0.0 && value.abs() >= 9_007_199_254_740_992.0 {
                    return Err(Error::Denied);
                }
                Ok(Self::Real(value))
            }
            _ => Err(Error::Denied),
        }
    }
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Plan {
    #[serde(skip)]
    pub inherited: Vec<Equality>,
    pub equals: Equality,
    pub columns: Vec<String>,
}

#[derive(Serialize)]
pub(super) struct Validation {
    structure: Structure,
    compute: Compute,
    terminology: Terminology,
}

#[derive(Serialize)]
#[serde(rename_all = "snake_case")]
enum Structure {
    Valid,
    LiteralTypeMismatch,
    UnsupportedType,
}

#[derive(Serialize)]
#[serde(rename_all = "snake_case")]
enum Compute {
    Permitted,
    Denied,
}

#[derive(Serialize)]
#[serde(rename_all = "snake_case")]
enum Terminology {
    Declared,
    AbsentFromVersion,
    Unverified,
}

enum CompileFailure {
    Missing,
    Unsupported,
    Literal,
}

impl Plan {
    fn authorized(&self, policy: &super::source::Policy) -> bool {
        policy.visible
            && self
                .columns
                .iter()
                .chain([&self.equals.column])
                .all(|c| policy.compute.contains(c))
    }

    fn uses_only(&self, columns: &[String]) -> bool {
        self.columns
            .iter()
            .chain([&self.equals.column])
            .all(|c| columns.contains(c))
    }

    pub fn validate(&self, record: &store::Revision) -> Result<Validation> {
        let policy = &record.policy;
        let column = &self.equals.column;
        if !policy.visible
            || !self
                .columns
                .iter()
                .chain([column])
                .all(|c| policy.metadata.contains(c))
        {
            return Err(Error::Denied);
        }
        let schema = record.source.current_schema()?;
        let structure = match self.check(&schema) {
            Ok(_) => Structure::Valid,
            Err(CompileFailure::Missing) => return Err(Error::Denied),
            Err(CompileFailure::Unsupported) => Structure::UnsupportedType,
            Err(CompileFailure::Literal) => Structure::LiteralTypeMismatch,
        };
        let compute = if self.authorized(policy) {
            Compute::Permitted
        } else {
            Compute::Denied
        };
        // Terminology concerns the predicate alone, even when a projected
        // field cannot be represented by the execution engine.
        let declared = record
            .source
            .binding
            .codelist(column)
            .filter(|list| policy.releases(column, list));
        let predicate = schema
            .fields
            .iter()
            .find(|f| f.name == *column)
            .ok_or(Error::Denied)?;
        let terminology = match (declared, predicate.data_type, &self.equals.value) {
            (Some(list), "string" | "factor", Scalar::Text(code)) => {
                if list.contains(code) {
                    Terminology::Declared
                } else {
                    Terminology::AbsentFromVersion
                }
            }
            _ => Terminology::Unverified,
        };
        Ok(Validation {
            structure,
            compute,
            terminology,
        })
    }

    pub fn compile(&self, schema: &Schema) -> Result<Selection> {
        self.check(schema).map_err(|_| Error::Denied)
    }

    fn check(&self, schema: &Schema) -> std::result::Result<Selection, CompileFailure> {
        let position = |name: &str| {
            let i = schema
                .fields
                .iter()
                .position(|f| f.name == name)
                .ok_or(CompileFailure::Missing)?;
            match schema.fields[i].data_type {
                "string" | "factor" | "integer" | "number" | "boolean" => Ok(i),
                _ => Err(CompileFailure::Unsupported),
            }
        };
        let projection = self
            .columns
            .iter()
            .map(|name| position(name))
            .collect::<std::result::Result<Vec<_>, _>>()?;
        let predicates = self
            .inherited
            .iter()
            .chain([&self.equals])
            .map(|e| {
                let i = position(&e.column)?;
                let cell = Cell::literal(&e.value, schema.fields[i].data_type)
                    .map_err(|_| CompileFailure::Literal)?;
                Ok((i, cell))
            })
            .collect::<std::result::Result<Vec<_>, _>>()?;
        Ok(Selection {
            predicates,
            projection,
        })
    }
}

pub(super) struct Selection {
    predicates: Vec<(usize, Cell)>,
    projection: Vec<usize>,
}

impl Selection {
    pub fn profile(projection: Vec<usize>) -> Self {
        Self {
            predicates: Vec::new(),
            projection,
        }
    }

    pub fn indices(&self) -> Vec<usize> {
        let mut indices = self.projection.clone();
        indices.extend(self.predicates.iter().map(|(i, _)| *i));
        indices.sort_unstable();
        indices.dedup();
        indices
    }

    pub fn visit(
        &self,
        cell: impl Fn(usize) -> Result<Cell>,
        emit: &mut impl FnMut(Vec<Cell>) -> Result<()>,
    ) -> Result<()> {
        let mut matched = true;
        for (index, literal) in &self.predicates {
            matched &= cell(*index)? == *literal;
        }
        let projected = self
            .projection
            .iter()
            .map(|i| cell(*i))
            .collect::<Result<_>>()?;
        if matched {
            emit(projected)?;
        }
        Ok(())
    }
}

#[derive(Clone, Copy)]
pub(super) struct Scope<'a> {
    pub uid: Principal,
    pub workspace: &'a str,
}

pub(super) struct Candidate {
    pub dataset: String,
    pub record: store::Revision,
    pub plan: Plan,
    pub parent: Option<String>,
    pub deadline: i64,
}

struct Node {
    dataset: String,
    revision: u64,
    plan: Plan,
    expires: i64,
    parent: Option<String>,
}

fn load(tx: &Transaction<'_>, scope: Scope<'_>, key: &str) -> Result<Node> {
    let row = tx
        .query_row(
            "SELECT h.dataset,h.revision,h.plan,h.expires,l.parent FROM ws.handles h
         LEFT JOIN ws.lineage l ON l.child=h.key
         WHERE h.key=? AND h.uid=? AND h.workspace=? AND h.created<=unixepoch()
         AND h.expires>unixepoch() AND ((h.recipe_version=1 AND l.child IS NULL)
         OR (h.recipe_version=3 AND (l.parent IS NOT NULL OR l.session IS NOT NULL)))
         AND (l.session IS NULL OR EXISTS(SELECT 1 FROM ws.sessions s WHERE s.id=l.session
           AND s.uid=h.uid AND s.workspace=h.workspace AND s.deadline>unixepoch() AND s.closed=0))",
            params![key, scope.uid, scope.workspace],
            |r| {
                Ok((
                    r.get(0)?,
                    r.get(1)?,
                    r.get::<_, String>(2)?,
                    r.get(3)?,
                    r.get(4)?,
                ))
            },
        )
        .optional()?
        .ok_or(Error::Denied)?;
    Ok(Node {
        dataset: row.0,
        revision: row.1,
        plan: serde_json::from_str(&row.2).map_err(|_| Error::Denied)?,
        expires: row.3,
        parent: row.4,
    })
}

fn lineage(tx: &Transaction<'_>, scope: Scope<'_>, first: &str) -> Result<Vec<Node>> {
    let mut key = Some(first.to_owned());
    let mut nodes: Vec<Node> = Vec::new();
    while let Some(id) = key {
        if nodes.len() >= 32 {
            return Err(Error::Denied);
        }
        let node = load(tx, scope, &id)?;
        if let Some(child) = nodes.last()
            && (child.revision != node.revision
                || child.dataset != node.dataset
                || !child.plan.uses_only(&node.plan.columns))
        {
            return Err(Error::Denied);
        }
        key = node.parent.clone();
        nodes.push(node);
    }
    Ok(nodes)
}

impl Candidate {
    pub fn prepare(tx: &Transaction<'_>, scope: Scope<'_>, q: &super::data::Query) -> Result<Self> {
        let parent = q.result_ref.as_ref().map(|h| hash(h.as_bytes()));
        let nodes = parent
            .as_ref()
            .map(|key| lineage(tx, scope, key))
            .transpose()?
            .unwrap_or_default();
        if nodes.len() >= 32 {
            return Err(Error::Denied);
        }
        let dataset = q
            .dataset
            .as_ref()
            .or_else(|| nodes.first().map(|n| &n.dataset))
            .ok_or(Error::Denied)?
            .clone();
        let record = store::current(tx, &dataset)?.ok_or(Error::Denied)?;
        let mut plan = q.plan();
        if !plan.authorized(&record.policy) {
            return Err(Error::Denied);
        }
        if let Some(node) = nodes.first()
            && !plan.uses_only(&node.plan.columns)
        {
            return Err(Error::Denied);
        }
        let mut deadline = i64::MAX;
        for node in nodes.into_iter().rev() {
            if node.dataset != dataset
                || node.revision != record.revision
                || !node.plan.authorized(&record.policy)
            {
                return Err(Error::Denied);
            }
            deadline = deadline.min(node.expires);
            plan.inherited.push(node.plan.equals);
        }
        Ok(Self {
            dataset,
            record,
            plan,
            parent,
            deadline,
        })
    }

    pub fn evidence(&self, event: &mut Event<'_>) -> Result<()> {
        event.scope = "equality_and_projection";
        event.evidence.dataset_hash = Some(hash(self.dataset.as_bytes()));
        event.evidence.record_version(&self.record);
        let filters: Vec<_> = self
            .plan
            .inherited
            .iter()
            .chain([&self.plan.equals])
            .map(|e| &e.column)
            .collect();
        event.evidence.dependency_hash = Some(hash(
            &serde_json::to_vec(&(filters, &self.plan.columns)).map_err(|_| Error::Unavailable)?,
        ));
        event.evidence.parent_hash = self.parent.clone();
        Ok(())
    }

    pub fn permit_rows(&self) -> Result<()> {
        let policy = &self.record.policy;
        if policy.expose_cardinality
            && self
                .plan
                .columns
                .iter()
                .chain(
                    self.plan
                        .inherited
                        .iter()
                        .chain([&self.plan.equals])
                        .map(|e| &e.column),
                )
                .all(|c| policy.expose.contains(c))
        {
            Ok(())
        } else {
            Err(Error::Denied)
        }
    }

    pub fn rows(&self) -> Result<Vec<Vec<serde_json::Value>>> {
        self.permit_rows()?;
        let mut rows = Vec::new();
        let mut size = 0usize;
        self.record
            .source
            .execute(&self.plan, |row| {
                size = size.saturating_add(
                    row.iter()
                        .map(|cell| match cell {
                            Cell::Text(s) => 32 + s.len(),
                            _ => 32,
                        })
                        .sum::<usize>(),
                );
                if size <= 8 * 1024 * 1024 {
                    rows.push(row);
                }
            })
            .map_err(|_| Error::Denied)?;
        if size > 8 * 1024 * 1024 {
            return Err(Error::Unavailable);
        }
        rows.into_iter()
            .map(|row| row.into_iter().map(Cell::into_json).collect())
            .collect()
    }

    pub fn live(&self, tx: &Transaction<'_>, scope: Scope<'_>) -> Result<()> {
        if let Some(parent) = &self.parent {
            lineage(tx, scope, parent)?;
        }
        Ok(())
    }

    pub fn save(
        &self,
        tx: &Transaction<'_>,
        scope: Scope<'_>,
        session: Option<&str>,
        event: &mut Event<'_>,
    ) -> Result<String> {
        self.live(tx, scope)?;
        let handle = uuid::Uuid::new_v4().to_string();
        let key = hash(handle.as_bytes());
        let linked = session.is_some() || self.parent.is_some();
        let recipe =
            serde_json::json!({"equals":self.plan.equals,"columns":self.plan.columns}).to_string();
        tx.execute("DELETE FROM ws.handles WHERE expires<=unixepoch()", [])?;
        let version = if linked { 3 } else { 1 };
        tx.execute(
            "INSERT INTO ws.handles(key,uid,workspace,dataset,revision,recipe_version,plan,created,expires,event)
                    VALUES(?,?,?,?,?,?,?,unixepoch(),min(?,CASE WHEN ? IS NULL THEN unixepoch()+86400 ELSE 9223372036854775807 END),?)",
            params![key, scope.uid, scope.workspace, self.dataset, self.record.revision,
                    version, recipe, self.deadline, session, event.event_id],
        )?;
        if linked {
            tx.execute(
                "INSERT INTO ws.lineage(child,parent,session) VALUES(?,?,?)",
                params![key, self.parent, session],
            )?;
        }
        event.evidence.handle_hash = Some(key);
        Ok(handle)
    }
}

#[cfg(test)]
pub(super) fn replay(
    tx: &Transaction<'_>,
    scope: Scope<'_>,
    handle: &str,
    emit: impl FnMut(Vec<Cell>),
) -> Result<()> {
    let nodes = lineage(tx, scope, &hash(handle.as_bytes()))?;
    let first = nodes.first().ok_or(Error::Denied)?;
    let record = store::current(tx, &first.dataset)?.ok_or(Error::Denied)?;
    let mut plan = first.plan.clone();
    for n in &nodes {
        if n.dataset != first.dataset
            || record.revision != n.revision
            || !n.plan.authorized(&record.policy)
        {
            return Err(Error::Denied);
        }
    }
    plan.inherited
        .extend(nodes.iter().skip(1).map(|n| n.plan.equals.clone()));
    record.source.execute(&plan, emit)?;
    lineage(tx, scope, &hash(handle.as_bytes()))?;
    Ok(())
}

pub(super) fn check_key(tx: &Transaction<'_>, scope: Scope<'_>, key: &str) -> Result<()> {
    lineage(tx, scope, key).map(|_| ())
}

pub(super) fn check_handle(tx: &Transaction<'_>, scope: Scope<'_>, handle: &str) -> Result<()> {
    check_key(tx, scope, &hash(handle.as_bytes()))
}
