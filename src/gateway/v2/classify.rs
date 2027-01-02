//! Exact schema-based role binding. Rules never consume observed values.
use super::{Failure, Result, Step};
use crate::gateway::schema::Schema;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap as Map, BTreeSet as Set};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Attributes {
    pub identifier: bool,
    pub patient_specific: bool,
    pub quasi_identifier: bool,
}
impl Attributes {
    fn restrict(&mut self, other: Self) {
        self.identifier |= other.identifier;
        self.patient_specific |= other.patient_specific;
        self.quasi_identifier |= other.quasi_identifier;
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Family {
    String,
    Numeric,
    Boolean,
}

impl Family {
    pub fn of(kind: &str) -> Option<Self> {
        Some(match kind {
            "string" | "factor" => Self::String,
            "integer" | "number" => Self::Numeric,
            "boolean" => Self::Boolean,
            _ => return None,
        })
    }
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Rule {
    datasets: Vec<String>,
    variables: Vec<String>,
    #[serde(rename = "type")]
    kind: Option<Family>,
    profile: String,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Assignment {
    datasets: Vec<String>,
    variables: Vec<String>,
    #[serde(rename = "type")]
    kind: Family,
    pub role: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    domain: Option<Domain>,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Domain {
    pub allowed: Vec<String>,
    pub allow_missing: bool,
}

impl Assignment {
    #[cfg(all(
        feature = "private-qualification",
        any(target_os = "linux", target_os = "macos")
    ))]
    pub fn check_domain(&self, dataset: &str, field: &str, kind: Family) -> Option<&Domain> {
        self.domain
            .as_ref()
            .filter(|_| self.eligible(dataset, field, kind))
    }
    fn eligible(&self, dataset: &str, field: &str, kind: Family) -> bool {
        self.kind == kind && applies(&self.datasets, dataset) && applies(&self.variables, field)
    }
    fn valid(&self) -> bool {
        valid(&self.datasets)
            && valid(&self.variables)
            && name(&self.role)
            && self.domain.as_ref().is_none_or(|d| {
                self.kind == Family::String
                    && (1..=64).contains(&d.allowed.len())
                    && unique(&d.allowed)
                    && d.allowed
                        .iter()
                        .all(|v| !v.trim().is_empty() && v.len() <= 256)
            })
    }
}

pub(super) use crate::gateway::config::component as name;

pub(super) fn unique(values: &[String]) -> bool {
    values.iter().collect::<Set<_>>().len() == values.len()
}

fn valid(patterns: &[String]) -> bool {
    !patterns.is_empty()
        && unique(patterns)
        && patterns.iter().all(|s| {
            !s.is_empty()
                && s.len() <= 100
                && s.replace("[0-9]", "?")
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'_' | b'*' | b'?'))
        })
}

// A single most recent star suffices. Retry it one character further after a
// mismatch. Selectors and input lengths are bounded independently.
fn matches(pattern: &str, value: &str) -> bool {
    let p = pattern.as_bytes();
    let v = value.as_bytes();
    if !value.is_ascii() || value.len() > 100 {
        return false;
    }
    let (mut i, mut j) = (0, 0);
    let mut star = None;
    while j < v.len() {
        match p.get(i) {
            Some(b'*') => {
                i += 1;
                star = Some((i, j));
            }
            Some(b'[') if p[i..].starts_with(b"[0-9]") && v[j].is_ascii_digit() => {
                i += 5;
                j += 1;
            }
            Some(&b) if b == b'?' || b == v[j] => {
                i += 1;
                j += 1;
            }
            _ => match star {
                Some((start, at)) => {
                    i = start;
                    j = at + 1;
                    star = Some((i, j));
                }
                None => return false,
            },
        }
    }
    p[i..].iter().all(|&b| b == b'*')
}

fn applies(patterns: &[String], name: &str) -> bool {
    patterns.iter().any(|p| matches(p, name))
}

pub(super) fn validate(
    profiles: &Map<String, Attributes>,
    rules: &[Rule],
    auto: &[Assignment],
) -> Result<()> {
    if profiles.is_empty()
        || !profiles.keys().all(|s| name(s))
        || rules.is_empty()
        || !rules
            .iter()
            .all(|r| valid(&r.datasets) && valid(&r.variables) && profiles.contains_key(&r.profile))
        || !auto.iter().all(Assignment::valid)
    {
        return Err(Failure::Denied);
    }
    let mut seen = Set::new();
    for r in rules {
        let fields = (
            &r.profile,
            r.datasets.iter().collect::<Set<_>>(),
            r.variables.iter().collect::<Set<_>>(),
            r.kind.map(|k| k as u8),
        );
        if !seen.insert(fields) {
            return Err(Failure::Denied);
        }
    }
    Ok(())
}

#[derive(Default)]
pub(super) struct Resolution {
    pub fields: Map<String, Attributes>,
    pub roles: Map<String, String>,
    // For private inspection only. An unclassified field has an empty list.
    pub matches: Map<String, Vec<String>>,
}

pub(super) struct Rules<'a> {
    pub profiles: &'a Map<String, Attributes>,
    pub rules: &'a [Rule],
    pub roles: &'a Map<String, String>,
    pub auto: &'a [Assignment],
}

impl Rules<'_> {
    pub fn resolve(
        &self,
        dataset: &str,
        schema: &Schema,
        declarations: &Map<String, String>,
        restrictions: &Map<String, Attributes>,
    ) -> Result<Resolution> {
        validate(self.profiles, self.rules, self.auto)?;
        let mut result = Resolution::default();
        for field in &schema.fields {
            let n = field.name.as_str();
            if result.matches.contains_key(n) {
                return Err(Failure::Evidence);
            }
            let matches = result.matches.entry(n.to_owned()).or_default();
            let Some(kind) = Family::of(field.data_type) else {
                continue;
            };
            for r in self.rules {
                if r.kind.is_none_or(|k| k == kind)
                    && applies(&r.datasets, dataset)
                    && applies(&r.variables, n)
                {
                    matches.push(r.profile.clone());
                    result
                        .fields
                        .entry(n.to_owned())
                        .or_default()
                        .restrict(self.profiles[&r.profile]);
                }
            }
            if let (Some(attrs), Some(extra)) = (result.fields.get_mut(n), restrictions.get(n)) {
                attrs.restrict(*extra);
            }
            let mut candidates = self
                .auto
                .iter()
                .filter(|a| a.eligible(dataset, n, kind))
                .map(|a| (&a.role, a.domain.is_some()))
                .chain(self.roles.get(n).map(|role| (role, false)));
            // Never authorize based on a private conformance bit. Ambiguous
            // roles restrict their own uses and do not revoke unrelated grants.
            if let Some((role, false)) = candidates.next()
                && candidates.next().is_none()
                && declarations.get(n) == Some(role)
                && !matches.is_empty()
            {
                result.roles.insert(n.to_owned(), role.clone());
            }
        }
        if restrictions
            .keys()
            .any(|key| !result.matches.contains_key(key))
        {
            return Err(Failure::Evidence);
        }
        Ok(result)
    }
}

#[derive(Debug, Default, PartialEq, Eq)]
pub(super) struct Dimensions {
    pub patient: usize,
    pub quasi: usize,
}

impl Resolution {
    pub fn dimensions(&self, steps: &[Step]) -> Result<Dimensions> {
        let mut total = Dimensions::default();
        let mut unknown = false;
        for n in steps.iter().flat_map(Step::names).collect::<Set<_>>() {
            let Some(a) = self.fields.get(n) else {
                unknown = true;
                continue;
            };
            if a.identifier {
                return Err(Failure::Prohibited);
            }
            unknown |= !self.roles.contains_key(n);
            total.patient += usize::from(a.patient_specific);
            total.quasi += usize::from(a.quasi_identifier);
        }
        if unknown {
            return Err(Failure::Evidence);
        }
        Ok(total)
    }
}

impl Dimensions {
    pub fn within(&self, patient: Option<usize>, quasi: Option<usize>) -> bool {
        patient.is_none_or(|n| self.patient <= n) && quasi.is_none_or(|n| self.quasi <= n)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn anchored_case_sensitive_name_selectors() {
        for (p, yes, no) in [
            ("AD*", "ADLB", "XADLB"),
            ("AD*", "AD", "ad"),
            ("ANL??FL", "ANLABFL", "ANL1FL"),
            ("TRT[0-9][0-9]A", "TRT01A", "TRT1A"),
            ("*DTC", "AESTDTC", "AESTDTCX"),
            ("*A*B*F", "AAAABBBBF", "AABBFZ"),
            ("**[0-9]*X", "XX0X", "XX0"),
        ] {
            assert!(valid(&[p.into()]) && matches(p, yes) && !matches(p, no));
        }
        for bad in [
            "", "A[B]", "[A-Z]", "[0-9", "()", "**!", "AD.LB", "A/B", "í",
        ] {
            assert!(!valid(&[bad.to_string()]));
        }
    }
}
