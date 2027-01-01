use super::*;
use crate::gateway::{
    schema::Schema,
    source::{Binding, Format, SCANS, Source},
    tests::query_inputs::FORMATS,
};
use engine::{Bounds, Evidence, Plan};
use std::{
    collections::BTreeSet,
    path::{Path, PathBuf},
    process::Command,
    time::Instant,
};

fn bounds() -> Bounds {
    Bounds {
        max_patient_specific_dimensions: Some(0),
        max_quasi_identifier_dimensions: Some(0),
        singleton_action: engine::Singleton::Withhold,
        request_bytes: 65536,
        source_bytes: 1048576,
        source_rows: 100,
        plan_nodes: 32,
        equalities: 32,
        projection_fields: 16,
        order_keys: 16,
        distinct_tuples: 100,
        working_bytes: 128 << 20,
        seconds: 10,
        response_bytes: 1048576,
    }
}

fn fixture(name: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("tests/fixtures/query")
        .join(name)
}

fn source(path: PathBuf, format: Format, name: &str) -> (Source, Schema) {
    Binding::managed(path, format, None, Default::default())
        .inspect_member(name)
        .unwrap_or_else(|_| panic!("source binding failed"))
}

fn oracle(args: &[&str]) -> Value {
    let p = Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/query_oracle/oracle.py");
    let res = Command::new("python3")
        .args(["-IB"])
        .arg(p)
        .args(args)
        .output()
        .expect("python3");
    assert!(res.status.success());
    serde_json::from_slice(&res.stdout).unwrap()
}

fn document(name: &str, columns: &Value, rows: &Value) -> Value {
    let columns: Vec<_> = columns
        .as_array()
        .unwrap()
        .iter()
        .map(|n| {
            let col = n.as_str().unwrap();
            let kind = match col {
                "AVISITN" | "TRT01AN" => "integer",
                "AVAL" => "double",
                _ => "string",
            };
            json!({"itemOID":format!("IT.{name}.{col}"),"label":col,"name":col,"dataType":kind})
        })
        .collect();
    json!({"datasetJSONVersion":"1.1.0","datasetJSONCreationDateTime":"2026-12-31T00:00:00Z","itemGroupOID":format!("IG.{name}"),"name":name,"label":name,
        "records":rows.as_array().unwrap().len(),"columns":columns,"rows":rows})
}

fn run_engine(req: &Request, source: &Source) -> Result<Value> {
    let limits = bounds();
    let visible = source.columns.iter().cloned().collect();
    let plan = Plan::bind(
        source,
        std::slice::from_ref(&req.step),
        &visible,
        None,
        &limits,
        Instant::now(),
    )?;
    let answer = plan.execute()?;
    Ok(json!({"columns":req.step.columns,"rows":answer.rows()?,"status":"ok"}))
}

#[test]
fn private_engine_matches_independent_examples_and_rejects_all_joins() {
    let book = oracle(&["requests"]);
    let key = oracle(&["expected", "--suite", "engine"]);
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("data.json");
    let mut checked = 0;
    let mut joins = 0;
    for (id, case) in book["cases"].as_object().unwrap() {
        if id.starts_with("join.") {
            let before = SCANS.get();
            assert_eq!(
                parse(case["sql"].as_str().unwrap()).err(),
                Some(Failure::Unsupported),
                "{id}"
            );
            assert_eq!(SCANS.get(), before);
            joins += 1;
        }
        if !id.starts_with("engine.") {
            continue;
        }
        let f = &case["fixture"];
        let (name, columns, rows) = match f.as_str() {
            Some("decoded") => ("ADLB", &book["decoded_columns"], &book["decoded"]),
            Some("routine") => ("ADLB", &book["ADLB_columns"], &book["ADLB"]["routine"]),
            _ => (f["table"].as_str().unwrap(), &f["columns"], &f["rows"]),
        };
        std::fs::write(&path, document(name, columns, rows).to_string()).unwrap();
        let (source, _) = source(path.clone(), Format::DatasetJson, name);
        let before = SCANS.get();
        let actual = parse(case["sql"].as_str().unwrap())
            .and_then(|req| {
                assert_eq!(req.source, name);
                run_engine(&req, &source)
            })
            .unwrap_or_else(|e| {
                let expected = match id.as_str() {
                    "engine.numeric" => Failure::Type("string"),
                    "engine.null" | "engine.hidden_key" | "engine.count" => Failure::Unsupported,
                    _ => panic!("unexpected error {e:?} for {id}"),
                };
                assert_eq!(e, expected, "{id}");
                assert_eq!(SCANS.get(), before);
                json!({"status":"reject"})
            });
        assert_eq!(actual, key[id], "{id}");
        checked += 1;
    }
    assert_eq!(checked, 14);
    assert_eq!(joins, 8);
}

const VISITS: &str =
    "SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD='ALT' ORDER BY AVISITN";
const DISCOVERY: &str = "SELECT DISTINCT PARAMCD, PARAM FROM ADLB";
fn evidence(required: &[String]) -> Evidence<'_> {
    Evidence {
        key: "USUBJID",
        required,
    }
}

#[test]
fn ordered_tuple_support_survives_native_decoding_and_distinct_ancestry() {
    let limits = bounds();
    let descriptor = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"].map(String::from);
    let visible = descriptor.iter().cloned().collect::<BTreeSet<_>>();
    for (suffix, format) in FORMATS {
        let (source, _) = source(fixture(&format!("adlb.{suffix}")), format, "ADLB");
        for (sql, want) in [
            (DISCOVERY, json!([["ALT", "Alanine"], ["ZX", "Example"]])),
            (VISITS, json!([["Week 2", 2], ["Week 10", 10]])),
        ] {
            let step = parse(sql).unwrap().step;
            let ans = Plan::bind(
                &source,
                &[step],
                &visible,
                Some(evidence(&descriptor)),
                &limits,
                Instant::now(),
            )
            .unwrap()
            .execute()
            .unwrap();
            assert!(!ans.empty());
            assert_eq!(ans.minimum_support(), Some(2));
            assert_eq!(json!(ans.rows().unwrap()), want);
        }
        let parent = parse("SELECT DISTINCT PARAMCD, AVISIT FROM ADLB")
            .unwrap()
            .step;
        let child = parse("SELECT PARAMCD FROM T WHERE PARAMCD='ALT'")
            .unwrap()
            .step;
        let mut steps = vec![parent, child];
        let rows = Plan::bind(&source, &steps, &visible, None, &limits, Instant::now())
            .unwrap()
            .execute()
            .unwrap()
            .rows()
            .unwrap();
        assert_eq!(json!(rows), json!([["ALT"], ["ALT"]]));
        steps.push(parse("SELECT DISTINCT PARAMCD FROM T").unwrap().step);
        let ans = Plan::bind(
            &source,
            &steps,
            &visible,
            Some(evidence(&descriptor)),
            &limits,
            Instant::now(),
        )
        .unwrap()
        .execute()
        .unwrap();
        assert_eq!(ans.minimum_support(), Some(2));
        assert_eq!(json!(ans.rows().unwrap()), json!([["ALT"]]));
        steps.push(
            parse("SELECT PARAMCD FROM T WHERE AVISIT='Week 2'")
                .unwrap()
                .step,
        );
        assert!(Plan::bind(&source, &steps, &visible, None, &limits, Instant::now()).is_err());
    }
}

#[test]
fn bounds_include_unmatched_rows_sort_keys_and_ancestors() {
    let (source, _) = source(fixture("adlb.json"), Format::DatasetJson, "ADLB");
    let visible = source.columns.iter().cloned().collect();
    let q = parse(VISITS).unwrap();
    let step = q.step;
    let mut b = bounds();
    b.source_bytes = source.input_bytes().ok().unwrap();
    b.source_rows = 7;
    b.distinct_tuples = 2;
    let run = |b: &Bounds| {
        Plan::bind(
            &source,
            std::slice::from_ref(&step),
            &visible,
            None,
            b,
            Instant::now(),
        )?
        .execute()
    };
    assert!(run(&b).is_ok());
    for bad in [
        Bounds {
            source_bytes: b.source_bytes - 1,
            ..b
        },
        Bounds {
            source_rows: 6,
            ..b
        },
        Bounds {
            distinct_tuples: 1,
            ..b
        },
        Bounds {
            working_bytes: 1,
            ..b
        },
        Bounds {
            projection_fields: 1,
            ..b
        },
        Bounds { order_keys: 1, ..b },
    ] {
        assert!(run(&bad).is_err());
    }
    let expired = Instant::now() - std::time::Duration::from_secs(11);
    assert_eq!(
        Plan::bind(&source, &[step], &visible, None, &b, expired).err(),
        Some(Failure::Interrupted)
    );
    let mut chain = vec![
        parse("SELECT PARAMCD FROM T WHERE PARAMCD='ALT'")
            .unwrap()
            .step;
        32
    ];
    assert!(Plan::bind(&source, &chain, &visible, None, &b, Instant::now()).is_ok());
    let repeated = chain[1].predicates[0].clone();
    chain[0].predicates.push(repeated);
    assert!(Plan::bind(&source, &chain, &visible, None, &b, Instant::now()).is_err());
    chain[0].predicates.pop();
    chain.push(chain[0].clone());
    assert!(Plan::bind(&source, &chain, &visible, None, &b, Instant::now()).is_err());
}

#[test]
fn changed_member_and_incomplete_results_keep_private_failure_causes() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("member.json");
    let input = std::fs::read(fixture("adlb.json")).unwrap();
    std::fs::write(&path, &input).unwrap();
    let (member, _) = source(path.clone(), Format::DatasetJson, "ADLB");
    let visible = member.columns.iter().cloned().collect();
    let step = parse(VISITS).unwrap().step;
    let mut b = bounds();
    b.source_rows = 6;
    let plan = Plan::bind(&member, &[step], &visible, None, &b, Instant::now()).unwrap();
    assert_eq!(plan.schema.fields.len(), member.columns.len());
    assert_eq!(plan.execute().err(), Some(Failure::Limit));
    let mut v: Value = serde_json::from_slice(&input).unwrap();
    v["columns"].as_array_mut().unwrap().swap(1, 2);
    for row in v["rows"].as_array_mut().unwrap() {
        row.as_array_mut().unwrap().swap(1, 2);
    }
    std::fs::write(&path, v.to_string()).unwrap();
    assert_eq!(plan.execute().err(), Some(Failure::SourceChanged));
    let mut v: Value = serde_json::from_slice(&input).unwrap();
    let i = member.columns.iter().position(|n| n == "USUBJID").unwrap();
    v["rows"][0][i] = Value::Null;
    std::fs::write(&path, v.to_string()).unwrap();
    let (member, _) = source(path, Format::DatasetJson, "ADLB");
    let absent = parse("SELECT DISTINCT AVISIT FROM ADLB WHERE PARAMCD='OTHER'")
        .unwrap()
        .step;
    let plan = Plan::bind(
        &member,
        &[absent],
        &visible,
        Some(evidence(&[])),
        &bounds(),
        Instant::now(),
    )
    .unwrap();
    assert_eq!(plan.execute().err(), Some(Failure::MissingKey));
}

#[test]
fn output_cap_counts_escape_sequences_and_final_newline() {
    let mut b = bounds();
    let value = json!({"text":"\n\"测"});
    let expected = format!("{value}\n");
    b.response_bytes = expected.len();
    assert_eq!(
        b.encode(&value, Instant::now()).unwrap(),
        expected.as_bytes()
    );
    b.response_bytes -= 1;
    assert_eq!(b.encode(&value, Instant::now()), Err(Failure::Limit));
    let expired = Instant::now() - std::time::Duration::from_secs(11);
    assert_eq!(b.encode(&value, expired), Err(Failure::Interrupted));
}

mod rules;

mod dispatch;

mod budgets;

#[cfg(feature = "private-qualification")]
pub(in crate::gateway::v2) fn lab_assignment() -> (policy::Binding, policy::Assurance) {
    (
        rules::load(rules::definition()).unwrap().binding,
        rules::assurance(),
    )
}
