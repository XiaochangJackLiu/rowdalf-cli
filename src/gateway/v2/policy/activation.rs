//! Activation is a private enrollment operation. Conformance never enables
//! a query or a reference, and is never returned by a discovery endpoint.
use super::{Access, Assurance, Failure, Family, Map, Policy, Result, Source, classify};
use crate::gateway::{Error, query::Cell};
use serde_json::{Value, json};
use std::time::Instant;

struct Check<'a> {
    index: usize,
    rule: &'a classify::Domain,
    seen: bool,
    valid: bool,
}

impl Policy {
    pub(in crate::gateway::v2) fn activation(
        &self,
        source: &Source,
        access: &Access,
        assurance: &Assurance,
        start: Instant,
        memory: fn(usize) -> Result<()>,
    ) -> Result<Value> {
        let schema = source.current_schema().map_err(|_| Failure::Stale)?;
        let profile = self.source.get(&assurance.profile).ok_or(Failure::Denied)?;
        let binding = classify::Rules {
            profiles: &self.profiles,
            rules: &self.rules,
            roles: &self.roles,
            auto: &self.activate,
        }
        .resolve(
            &self.binding.dataset,
            &schema,
            &assurance.declarations,
            &profile.attributes,
        )?;
        let mut checks = Vec::new();
        for (index, field) in schema.fields.iter().enumerate() {
            let name = &field.name;
            if !access.visible
                || !access.compute.contains(name)
                || !access.metadata.contains(name)
                || !binding.fields.contains_key(name)
                || binding.fields[name].identifier
            {
                continue;
            }
            let Some(kind) = Family::of(field.data_type) else {
                continue;
            };
            for rule in &self.activate {
                if let Some(domain) = rule.check_domain(&self.binding.dataset, name, kind)
                    && assurance.declarations.get(name) == Some(&rule.role)
                {
                    checks.push(Check {
                        index,
                        rule: domain,
                        seen: false,
                        valid: true,
                    });
                }
            }
        }
        // One scan for all applicable checks. Retain neither samples nor the
        // first failing position, and continue after a failed cell.
        let limits = self.limits;
        let guard = || {
            limits
                .deadline(start)
                .and_then(|_| memory(limits.working_bytes))
        };
        guard()?;
        if !checks.is_empty() {
            let mut rows = 0;
            let indices = checks.iter().map(|c| c.index).collect();
            source
                .scan(None, indices, |row| {
                    rows += 1;
                    if row.len() != checks.len() || rows > limits.source_rows || guard().is_err() {
                        return Err(Error::Denied);
                    }
                    for (test, cell) in checks.iter_mut().zip(row) {
                        match cell {
                            Cell::Missing => test.valid &= test.rule.allow_missing,
                            Cell::Text(text) => {
                                test.seen = true;
                                test.valid &= test.rule.allowed.contains(&text);
                            }
                            _ => test.valid = false,
                        }
                    }
                    Ok(())
                })
                .map_err(|_| Failure::Scan)?;
        }
        guard()?;
        let mut conformance: Map<_, bool> = Map::new();
        for c in checks {
            let n = &schema.fields[c.index].name;
            *conformance.entry(n).or_insert(true) &= c.valid && c.seen;
        }
        Ok(
            json!({"policy":self.revision,"roles":binding.roles,"profiles":binding.matches,
            "private_domains":conformance}),
        )
    }
}
