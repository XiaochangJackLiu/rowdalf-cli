//! Operator-only, ephemeral summary. No observed strings survive the scan.
use super::super::{query::Cell, source::Source};
use super::*;
use serde_json::{Value, json};
use std::time::Instant;

#[derive(Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Limits {
    bytes: u64,
    rows: usize,
    keys: usize,
    millis: u64,
}

#[derive(Default)]
struct Column {
    keys: Map<String, usize>,
    missing: usize,
    digits: usize,
    outside: usize,
}

fn key(cell: &Cell) -> Option<String> {
    match cell {
        Cell::Missing => None,
        Cell::Real(v) if !v.is_finite() => None,
        Cell::Text(s) => Some(hash(s.as_bytes())),
        _ => Some(hash(format!("{cell:?}").as_bytes())),
    }
}

fn scan(source: &Source, limits: &Limits, g: &Grant) -> Result<Value> {
    if limits.millis == 0
        || limits.keys == 0
        || limits.rows == 0
        || source.input_bytes()? > limits.bytes
    {
        return Ok(json!({"status":"skipped"}));
    }
    let start = Instant::now();
    let names: Vec<_> = g.fields.keys().collect();
    let indices = names
        .iter()
        .map(|name| {
            source
                .columns
                .iter()
                .position(|s| s == *name)
                .ok_or(Error::Denied)
        })
        .collect::<Result<Vec<_>>>()?;
    let mut columns: Vec<_> = names.iter().map(|_| Column::default()).collect();
    let mut pairs = Vec::new();
    for (i, name) in names.iter().enumerate() {
        let other = match name.as_str() {
            "AVISIT" => "AVISITN",
            "TRT01A" => "TRT01AN",
            "PARAMCD" => "PARAM",
            _ => continue,
        };
        if let Some(j) = names.iter().position(|n| n.as_str() == other) {
            pairs.push((i, j, Map::new(), Map::new(), false, false, 0usize));
        }
    }
    let mut count = 0;
    let mut distinct = 0;
    source.scan(None, indices, |row| {
        if count >= limits.rows || start.elapsed().as_millis() >= limits.millis as u128 {
            return Err(Error::Denied);
        }
        count += 1;
        let values: Vec<_> = row.iter().map(key).collect();
        for (i, v) in values.iter().enumerate() {
            let stats = &mut columns[i];
            if let Some(v) = v {
                let frequency = stats.keys.entry(v.clone()).or_default();
                if *frequency == 0 {
                    distinct += 1;
                    if distinct > limits.keys {
                        return Err(Error::Denied);
                    }
                }
                *frequency += 1;
                if let Cell::Text(s) = &row[i] {
                    stats.digits +=
                        usize::from(!s.is_empty() && s.bytes().all(|b| b.is_ascii_digit()));
                    stats.outside +=
                        usize::from(g.domains.get(names[i]).is_some_and(|d| !d.contains(s)));
                }
            } else {
                stats.missing += 1
            }
        }
        for (i, j, forward, reverse, conflict, tie, missing) in &mut pairs {
            if let (Some(k), Some(v)) = (&values[*i], &values[*j]) {
                *conflict |= forward
                    .insert(k.clone(), v.clone())
                    .is_some_and(|old| old != *v);
                *tie |= reverse
                    .insert(v.clone(), k.clone())
                    .is_some_and(|old| old != *k);
            } else {
                *missing += 1
            }
        }
        Ok(())
    })?;
    if start.elapsed().as_millis() >= limits.millis as u128 {
        return Err(Error::Denied);
    }
    let mut fields = Map::new();
    for (name, c) in names.iter().zip(columns) {
        fields.insert(
            name,
            json!({"distinct":c.keys.len(),"missing":c.missing,
            "duplicates":count-c.missing-c.keys.len(),"digit_strings":c.digits,
            "outside_domain":c.outside,"singletons":c.keys.values().filter(|n|**n==1).count()}),
        );
    }
    let mappings = pairs
        .into_iter()
        .map(|(i, j, _, _, conflict, tie, missing)| {
            json!({
                "from":names[i],"to":names[j],"conflict":conflict,"tie":tie,"incomplete":missing
            })
        })
        .collect::<Vec<_>>();
    Ok(json!({"status":"complete","rows":count,"fields":fields,"mappings":mappings}))
}

pub(super) fn review(
    source: &Source,
    limits: &Limits,
    r: &Registration,
    active: &Active,
    id: &str,
    g: &Grant,
) -> Result<Value> {
    let old = active.assets.get(id);
    let policy = g.policy(source)?;
    let profile = scan(source, limits, g).unwrap_or_else(|_| json!({"status":"incomplete"}));
    Ok(
        json!({"dataset":id,"base":active.revision,"policy":policy,"profile":profile,
        "content_changed":old.is_none_or(|prev|prev.content!=r.content),
        "schema_changed":old.is_none_or(|prev|prev.schema!=r.schema)}),
    )
}
