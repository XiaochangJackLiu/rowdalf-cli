//! One bound, single-member plan. The only source of records is the existing
//! verified reader. Keep the private support sets out of serializable types.
use super::{Failure, Result, Step};
use crate::gateway::{Error, query::Cell, schema::Schema, source::Source};
use serde::{Deserialize, Serialize};
use std::io::{self, Write};
use std::{
    cmp::Ordering,
    collections::{BTreeMap, BTreeSet},
    time::{Duration, Instant},
};

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Bounds {
    pub max_patient_specific_dimensions: Option<usize>,
    pub max_quasi_identifier_dimensions: Option<usize>,
    pub singleton_action: Singleton,

    pub request_bytes: usize,
    pub source_bytes: u64,
    pub source_rows: usize,
    pub plan_nodes: usize,
    pub equalities: usize,
    pub projection_fields: usize,
    pub order_keys: usize,
    pub distinct_tuples: usize,
    pub working_bytes: usize,
    pub seconds: u64,
    pub response_bytes: usize,
}

#[derive(Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Singleton {
    Review,
    Withhold,
    Assess,
}

impl Bounds {
    pub fn check(&self) -> Result<()> {
        if self.source_rows == 0
            || self.source_bytes == 0
            || self.seconds == 0
            || self.seconds > 10
            || [
                (self.request_bytes, crate::REQUEST_LIMIT as usize),
                (self.plan_nodes, 32),
                (self.equalities, 32),
                (self.projection_fields, 16),
                (self.order_keys, 16),
                (self.distinct_tuples, 10_000),
                (self.working_bytes, 128 << 20),
                (self.response_bytes, 1 << 20),
            ]
            .iter()
            .any(|&(n, cap)| n == 0 || n > cap)
        {
            return Err(Failure::Denied);
        }
        Ok(())
    }
}

pub(super) struct Evidence<'a> {
    pub key: &'a str,
    pub required: &'a [String],
}

/// Budget the request, decoder and serialized reply alongside the tuples.
/// Process-wide ceilings during native calls require the outer supervisor.
impl Bounds {
    pub fn deadline(&self, started: Instant) -> Result<()> {
        if started.elapsed() >= Duration::from_secs(self.seconds) {
            return Err(Failure::Interrupted);
        }
        Ok(())
    }
    pub fn encode(&self, value: &impl Serialize, started: Instant) -> Result<Vec<u8>> {
        self.deadline(started)?;
        let mut buffer = Buffer {
            bytes: Vec::new(),
            limit: self.response_bytes,
        };
        serde_json::to_writer(&mut buffer, value).map_err(|_| Failure::Limit)?;
        buffer.write_all(b"\n").map_err(|_| Failure::Limit)?;
        self.deadline(started)?;
        Ok(buffer.bytes)
    }
}

struct Buffer {
    bytes: Vec<u8>,
    limit: usize,
}
impl Write for Buffer {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        if bytes.len() > self.limit.saturating_sub(self.bytes.len()) {
            return Err(io::ErrorKind::WriteZero.into());
        }
        self.bytes.extend_from_slice(bytes);
        Ok(bytes.len())
    }
    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

pub(super) struct Plan<'a> {
    source: &'a Source,
    #[cfg(test)]
    pub schema: Schema,
    bounds: Bounds,
    start: Instant,
    remaining: usize,
    indices: Vec<usize>,
    predicates: Vec<(usize, Cell)>,
    group: Option<Vec<usize>>,
    projection: Vec<usize>,
    ordering: Vec<usize>,
    required: Vec<usize>,
    key: Option<usize>,
}

impl Step {
    pub(super) fn names(&self) -> impl Iterator<Item = &str> {
        self.columns
            .iter()
            .chain(self.predicates.iter().map(|p| &p.column))
            .chain(&self.order)
            .map(String::as_str)
    }

    fn well_formed(&self) -> bool {
        let sets = |fields: &[String]| fields.iter().cloned().collect::<BTreeSet<_>>();
        !self.columns.is_empty()
            && self.columns.len() == self.order.len()
            && sets(&self.columns).len() == self.columns.len()
            && sets(&self.columns) == sets(&self.order)
    }
}

impl<'a> Plan<'a> {
    #[cfg(test)]
    pub fn bind(
        source: &'a Source,
        steps: &[Step],
        visible: &BTreeSet<String>,
        evidence: Option<Evidence<'_>>,
        bounds: &Bounds,
        start: Instant,
    ) -> Result<Self> {
        Self::bind_under(source, steps, visible, evidence, bounds, start, |_| Ok(()))
            .map(|(p, ())| p)
    }

    pub fn bind_under<T>(
        source: &'a Source,
        steps: &[Step],
        visible: &BTreeSet<String>,
        evidence: Option<Evidence<'_>>,
        bounds: &Bounds,
        start: Instant,
        authorize: impl FnOnce(&Schema) -> Result<T>,
    ) -> Result<(Self, T)> {
        bounds.check()?;
        bounds.deadline(start)?;
        let last = steps.last().ok_or(Failure::Denied)?;
        if steps.len() > bounds.plan_nodes
            || steps.iter().any(|s| {
                s.columns.len() > bounds.projection_fields
                    || s.order.len() > bounds.order_keys
                    || !s.well_formed()
            })
            || steps.iter().map(|s| s.predicates.len()).sum::<usize>() > bounds.equalities
        {
            return Err(Failure::Denied);
        }
        let bytes = source.input_bytes().map_err(|_| Failure::SourceChanged)?;
        if bytes > bounds.source_bytes {
            // The managed snapshot already proved this member fit the same
            // bound. Do not read an oversized replacement just to hash it.
            return Err(Failure::SourceChanged);
        }
        let reserved = usize::try_from(bytes)
            .ok()
            .and_then(|n| n.checked_mul(16))
            .and_then(|n| n.checked_add(bounds.response_bytes * 2 + bounds.request_bytes * 4))
            .ok_or(Failure::Limit)?;
        let Some(remaining) = bounds.working_bytes.checked_sub(reserved) else {
            // A changed input could also exhaust the allocation estimate
            // before current_schema gets a chance to verify its fingerprint.
            source.verify().map_err(|_| Failure::SourceChanged)?;
            return Err(Failure::Limit);
        };
        let schema = source
            .current_schema()
            .map_err(|_| Failure::SourceChanged)?;
        bounds.deadline(start)?;
        let find = |name: &str| {
            schema
                .fields
                .iter()
                .position(|f| f.name == name)
                .ok_or(Failure::Denied)
        };
        // Visibility and retention across the whole chain precede type feedback.
        let mut selected = BTreeSet::new();
        for (i, step) in steps.iter().enumerate() {
            for name in step.names() {
                if !visible.contains(name)
                    || (i > 0 && !steps[i - 1].columns.iter().any(|n| n == name))
                {
                    return Err(Failure::Denied);
                }
                selected.insert(find(name)?);
            }
        }
        if let Some(ev) = evidence.as_ref() {
            selected.insert(find(ev.key)?);
            for name in ev.required {
                selected.insert(find(name)?);
            }
        }
        let indices: Vec<_> = selected.into_iter().collect();
        // Resolve clinical authority on this exact schema before returning
        // even a type hint. Hidden role bindings must not change diagnostics.
        let authorized = authorize(&schema)?;
        for &i in &indices {
            if !matches!(
                schema.fields[i].data_type,
                "string" | "factor" | "integer" | "number" | "boolean"
            ) {
                return Err(Failure::Unsupported);
            }
        }
        let slot = |name: &str| {
            indices
                .binary_search(&find(name)?)
                .map_err(|_| Failure::Denied)
        };
        let slots = |names: &[String]| names.iter().map(|n| slot(n)).collect::<Result<Vec<_>>>();
        let mut predicates = Vec::new();
        for p in steps.iter().flat_map(|s| &s.predicates) {
            let kind = schema.fields[find(&p.column)?].data_type;
            let value = Cell::literal(&p.value, kind).map_err(|_| Failure::Type(kind))?;
            predicates.push((slot(&p.column)?, value));
        }
        // Descendants can only filter and project retained fields. A later
        // DISTINCT therefore subsumes earlier DISTINCTs. Without a later one,
        // preserve the last distinct parent's tuple as the multiplicity key.
        let group = steps
            .iter()
            .rev()
            .find(|s| s.distinct)
            .map(|s| slots(&s.columns))
            .transpose()?;
        let ordering = last
            .order
            .iter()
            .map(|key| {
                last.columns
                    .iter()
                    .position(|c| c == key)
                    .ok_or(Failure::Denied)
            })
            .collect::<Result<_>>()?;
        let (key, required) = match evidence {
            Some(ev) => (Some(slot(ev.key)?), slots(ev.required)?),
            None => (None, Vec::new()),
        };
        let projection = slots(&last.columns)?;
        bounds.deadline(start)?;
        Ok((
            Self {
                source,
                #[cfg(test)]
                schema,
                start,
                remaining,
                bounds: *bounds,
                indices,
                predicates,
                group,
                projection,
                ordering,
                required,
                key,
            },
            authorized,
        ))
    }

    #[cfg(test)]
    pub fn execute(&self) -> Result<Answer> {
        self.execute_checked(&mut false, || Ok(()))
    }

    pub fn execute_checked(
        &self,
        scan_started: &mut bool,
        mut check: impl FnMut() -> Result<()>,
    ) -> Result<Answer> {
        self.bounds.deadline(self.start)?;
        self.source.verify().map_err(|_| Failure::SourceChanged)?;
        let mut acc = Accumulator::new(self);
        let mut cause = None;
        *scan_started = true;
        let scan = self.source.scan(None, self.indices.clone(), |row| {
            acc.push(&row).and_then(|_| check()).map_err(|e| {
                cause = Some(e);
                Error::Denied
            })
        });
        if let Some(failure) = cause {
            return Err(failure);
        }
        scan.map_err(|_| Failure::Scan)?;
        acc.finish()
    }
}

fn compare(a: &Cell, b: &Cell) -> Ordering {
    use Cell::*;
    // Finite numbers only, with -0 equal to 0. Missing is last in each column.
    match (a, b) {
        (Text(a), Text(b)) => a.cmp(b),
        (Real(a), Real(b)) => a.partial_cmp(b).unwrap_or_else(|| a.total_cmp(b)),
        (Integer(a), Integer(b)) => a.cmp(b),
        (Boolean(a), Boolean(b)) => a.cmp(b),
        _ => {
            let rank = |c: &Cell| match c {
                Text(_) => 0,
                Real(_) => 1,
                Integer(_) => 2,
                Boolean(_) => 3,
                Missing => 4,
            };
            rank(a).cmp(&rank(b))
        }
    }
}

#[derive(PartialEq)]
struct Key(Vec<Cell>);
impl Eq for Key {}
impl PartialOrd for Key {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
impl Ord for Key {
    fn cmp(&self, other: &Self) -> Ordering {
        self.0
            .iter()
            .zip(&other.0)
            .map(|(a, b)| compare(a, b))
            .find(|x| !x.is_eq())
            .unwrap_or_else(|| self.0.len().cmp(&other.0.len()))
    }
}

struct Tuple {
    cells: Vec<Cell>,
    contributors: BTreeSet<String>,
}

pub(super) struct Answer(Vec<Tuple>);

impl Answer {
    pub fn changes(&self, prior: &BTreeSet<String>) -> Result<(bool, bool)> {
        let mut matched = 0;
        let mut added = false;
        for row in &self.0 {
            let [Cell::Text(term)] = row.cells.as_slice() else {
                return Err(Failure::Evidence);
            };
            if prior.contains(term) {
                matched += 1;
            } else {
                added = true;
            }
        }
        Ok((matched != prior.len(), added))
    }
    pub fn empty(&self) -> bool {
        self.0.is_empty()
    }
    pub fn minimum_support(&self) -> Option<usize> {
        self.0.iter().map(|row| row.contributors.len()).min()
    }
    pub fn rows(self) -> Result<Vec<Vec<serde_json::Value>>> {
        self.0
            .into_iter()
            .map(|row| {
                row.cells
                    .into_iter()
                    .map(|cell| match cell {
                        // SAS numeric visit positions and R integer positions must have
                        // identical envelopes when exactly representable as integers.
                        Cell::Real(v) if v.fract() == 0.0 && v.abs() < 9_007_199_254_740_992.0 => {
                            Ok(serde_json::json!(v as i64))
                        }
                        c => c.into_json().map_err(|_| Failure::Denied),
                    })
                    .collect()
            })
            .collect()
    }
}

// Charge retained tuple data, keys, subject support and collection overhead
// conservatively. File and row limits are independent of the matching rows.
struct Accumulator<'a> {
    plan: &'a Plan<'a>,
    bounds: &'a Bounds,
    start: Instant,
    scanned: usize,
    remaining: usize,
    groups: BTreeMap<Key, usize>,
    rows: Vec<Tuple>,
}

impl<'a> Accumulator<'a> {
    fn new(plan: &'a Plan<'a>) -> Self {
        Self {
            plan,
            bounds: &plan.bounds,
            start: plan.start,
            scanned: 0,
            remaining: plan.remaining,
            groups: BTreeMap::new(),
            rows: Vec::new(),
        }
    }
    fn check_time(&self) -> Result<()> {
        self.bounds.deadline(self.start)
    }
    fn charge(&mut self, size: usize) -> Result<()> {
        self.remaining = self.remaining.checked_sub(size).ok_or(Failure::Limit)?;
        Ok(())
    }
    fn push(&mut self, row: &[Cell]) -> Result<()> {
        self.scanned += 1;
        self.check_time()?;
        if self.scanned > self.bounds.source_rows {
            return Err(Failure::Limit);
        }
        if row.len() != self.plan.indices.len()
            || row
                .iter()
                .any(|c| matches!(c,Cell::Real(n) if !n.is_finite()))
        {
            return Err(Failure::Scan);
        }
        let p = self.plan;
        // Whole-input evidence must be checked even on non-matching records.
        for &i in &p.required {
            if matches!(&row[i], Cell::Missing)
                || matches!(&row[i],Cell::Text(s) if s.trim().is_empty())
            {
                return Err(Failure::Evidence);
            }
        }
        let subject = match p.key.map(|i| &row[i]) {
            Some(Cell::Text(s)) if !s.trim().is_empty() => Some(s),
            None => None,
            _ => return Err(Failure::MissingKey),
        };
        if p.predicates.iter().any(|(i, v)| row[*i] != *v) {
            return Ok(());
        }
        let extract = |slots: &[usize]| slots.iter().map(|&i| row[i].clone()).collect::<Vec<_>>();
        let bytes = |slots: &[usize]| {
            slots
                .iter()
                .map(|&i| match &row[i] {
                    Cell::Text(t) => 64 + t.len(),
                    _ => 64,
                })
                .sum::<usize>()
        };
        let index = if let Some(group) = p.group.as_ref() {
            let size = bytes(group);
            if size > self.bounds.working_bytes {
                return Err(Failure::Limit);
            }
            let key = Key(extract(group));
            if let Some(index) = self.groups.get(&key) {
                *index
            } else {
                if self.groups.len() >= self.bounds.distinct_tuples {
                    return Err(Failure::Limit);
                }
                self.charge(192 + size)?;
                self.groups.insert(key, self.rows.len());
                self.rows.len()
            }
        } else {
            self.rows.len()
        };
        if index == self.rows.len() {
            self.charge(192 + bytes(&p.projection))?;
            self.rows.push(Tuple {
                cells: extract(&p.projection),
                contributors: BTreeSet::new(),
            });
        }
        if let Some(key) = subject
            && !self.rows[index].contributors.contains(key)
        {
            self.charge(128 + key.len())?;
            self.rows[index].contributors.insert(key.clone());
        }
        Ok(())
    }
    fn finish(mut self) -> Result<Answer> {
        self.check_time()?;
        self.rows.sort_unstable_by(|a, b| {
            self.plan
                .ordering
                .iter()
                .map(|&i| compare(&a.cells[i], &b.cells[i]))
                .find(|o| !o.is_eq())
                .unwrap_or(Ordering::Equal)
        });
        self.check_time()?;
        Ok(Answer(self.rows))
    }
}
