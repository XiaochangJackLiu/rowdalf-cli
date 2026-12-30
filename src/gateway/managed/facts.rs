//! Resolve suggestions using only granted types and names. Never inspect rows here.
use super::*;
use serde_json::{Value, json};

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Target {
    source: String,
    version: String,
    fields: Map<String, String>,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Link {
    source: String,
    version: String,
    scope: String,
    from: String,
    to: String,
    keys: Vec<String>,
    cardinality: String,
}

#[derive(Clone, Serialize, Deserialize, Default)]
#[serde(deny_unknown_fields)]
pub(super) struct Declarations {
    source: String,
    version: String,
    scope: String,
    #[serde(default)]
    roles: Set<String>,
    label: Option<String>,
    derivation: Option<String>,
    grain: Option<String>,
    companion: Option<String>,
    domain_version: Option<String>,
    order: Option<Vec<String>>,
    reference: Option<String>,
    groups: Option<Map<String, String>>,
}

fn valid(items: &[&str]) -> bool {
    items.iter().all(|v| !v.trim().is_empty())
}

fn suggest(id: &str, name: &str, kind: &str) -> Option<&'static str> {
    if !matches!(kind, "string" | "factor") {
        return None;
    }
    match (id, name) {
        ("ADSL", "SAFFL") => Some("safety_population_flag"),
        ("ADAE", "TRTEMFL") => Some("treatment_emergent_flag"),
        ("ADAE" | "AE", "AEDECOD") => Some("coded_term"),
        ("ADAE" | "AE", "AETERM") => Some("verbatim_term"),
        ("ADAE" | "AE", "AESEV") => Some("severity"),
        (_, "TRT01A") => Some("actual_treatment_period_1"),
        (_, "AVISIT") => Some("analysis_visit"),
        (_, "PARAMCD") => Some("parameter_code"),
        (_, "USUBJID") => Some("subject_identifier"),
        _ => None,
    }
}

fn explain(a: &Assignment, visible: &Set<String>, id: &str, field: &str) -> Result<Value> {
    if !visible.contains(id) {
        if !a.datasets.contains_key(id)
            && let Some(t) = a.planned.get(id)
            && let Some(kind) = t.fields.get(field)
            && valid(&[&t.source, &t.version, kind])
        {
            return Ok(
                json!({"dataset":id,"field":field,"status":"planned","data_type":kind,"source":t.source,"version":t.version}),
            );
        }
        return Err(Error::Denied);
    }
    let g = &a.datasets[id];
    let kind = g.fields.get(field).ok_or(Error::Denied)?;
    let mut fact = json!({"dataset":id,"field":field,"data_type":kind,"status":"physical"});
    let domain = g.domains.get(field);
    if let Some(list) = domain {
        fact["domain"] = json!(list)
    }
    let mut suggest_role = g.suggest.contains(field);
    if let Some(custom) = g.conventions.get(field) {
        fact["role"] = json!({"value":custom.role,"source":custom.source,"version":custom.version,"status":"suggested"});
        suggest_role = false;
    }
    if let Some(d) = g
        .facts
        .get(field)
        .filter(|d| valid(&[&d.source, &d.version, &d.scope]))
    {
        let mut declared = json!({"source":d.source,"version":d.version,"scope":d.scope});
        if !d.roles.is_empty() {
            suggest_role = false;
            if d.roles.len() == 1
                && let Some(role) = d.roles.first().filter(|s| component(s))
            {
                fact["role"] = json!({"status":"declared","value":role,"source":d.source,"version":d.version,"scope":d.scope});
            } else {
                fact["role"] = json!({"status":"unresolved"});
            }
        }
        for (key, item) in [
            ("label", &d.label),
            ("grain", &d.grain),
            ("derivation", &d.derivation),
        ] {
            if let Some(text) = item.as_ref().filter(|s| !s.trim().is_empty()) {
                declared[key] = json!(text)
            }
        }
        if let Some(c) = &d.companion
            && c != field
            && g.fields.contains_key(c)
        {
            declared["companion"] = json!(c)
        }
        if let Some(list) = domain
            && d.domain_version.as_deref() == Some(list.version())
        {
            let codes = list.codes();
            if let Some(order) = &d.order
                && order.len() == codes.len()
                && order.iter().map(String::as_str).collect::<Set<_>>() == codes
            {
                declared["order"] = json!(order)
            }
            if let Some(reference) = &d.reference
                && list.contains(reference)
            {
                declared["reference"] = json!(reference)
            }
            if let Some(groups) = &d.groups
                && groups.keys().map(String::as_str).collect::<Set<_>>() == codes
                && groups.values().all(|s| !s.trim().is_empty())
            {
                declared["groups"] = json!(groups)
            }
        }
        if declared.as_object().is_some_and(|m| m.len() > 3) {
            fact["declared"] = declared
        }
    }
    if suggest_role && let Some(role) = suggest(id, field, kind) {
        fact["role"] =
            json!({"status":"suggested","value":role,"source":"clinical-names","version":"1"});
    }
    // A visible companion may suggest a check, never a realized mapping.
    if g.suggest.contains(field)
        && fact.get("role").is_some_and(|r| r["status"] == "suggested")
        && fact
            .get("declared")
            .and_then(|d| d.get("companion"))
            .is_none()
    {
        let companion = match field {
            "AVISIT" => Some(("AVISITN", true)),
            "TRT01A" => Some(("TRT01AN", true)),
            "PARAMCD" => Some(("PARAM", false)),
            _ => None,
        };
        if let Some((name, numeric)) = companion
            && g.suggest.contains(name)
            && let Some(t) = g.fields.get(name)
            && (if numeric {
                matches!(t.as_str(), "integer" | "number")
            } else {
                matches!(t.as_str(), "string" | "factor")
            })
        {
            fact["candidate_companion"] =
                json!({"field":name,"status":"suggested","source":"clinical-names","version":"1"});
        }
    }
    if a.organization.is_some()
        && domain.is_none()
        && matches!(
            fact["role"]["value"].as_str(),
            Some("safety_population_flag" | "treatment_emergent_flag")
        )
    {
        fact["missing_evidence"] = json!(["approved_code_definition"]);
    }
    let mut links = Vec::new();
    for link in &a.links {
        if (link.from == id || link.to == id)
            && visible.contains(&link.from)
            && visible.contains(&link.to)
            && valid(&[&link.version, &link.source, &link.scope, &link.cardinality])
            && link.keys.iter().any(|k| k == field)
            && link.keys.iter().all(|k| {
                a.datasets[&link.from].fields.contains_key(k)
                    && a.datasets[&link.from].fields.get(k) == a.datasets[&link.to].fields.get(k)
            })
        {
            links.push(link);
        }
    }
    if !links.is_empty() {
        fact["links"] = json!(links)
    }
    Ok(fact)
}

pub(super) fn answer(
    a: &Assignment,
    visible: &Set<String>,
    op: &data::Command,
) -> Result<Approved> {
    match op {
        data::Command::Discover {} => Ok(Approved::Discovery {
            datasets: visible.iter().cloned().collect(),
        }),
        data::Command::Explain { dataset, field } => Ok(Approved::Explanation {
            fact: explain(a, visible, dataset, field)?,
        }),
        data::Command::Lookup { role } => {
            let mut facts = Vec::new();
            for id in visible {
                for field in a.datasets[id].fields.keys() {
                    let fact = explain(a, visible, id, field)?;
                    if fact["role"]["value"].as_str() == Some(role) {
                        facts.push(fact)
                    }
                }
            }
            Ok(Approved::Matches { facts })
        }
        _ => Err(Error::Denied),
    }
}
