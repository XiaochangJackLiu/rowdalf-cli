use super::*;
use crate::gateway::source::Policy as Access;
use policy::{Assurance, Context, Policy, Route};
use risk::{Grant, Level};
use std::collections::BTreeMap as Map;

pub(super) fn definition() -> &'static str {
    include_str!("../../../../../docs/design/DS-00016-variable-classification.md")
        .split("## Synthetic ADLB policy v1")
        .nth(1)
        .unwrap()
        .split("```toml\n")
        .nth(1)
        .unwrap()
        .split("```")
        .next()
        .unwrap()
}

pub(super) fn load(text: &str) -> Result<Policy> {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Root {
        query: Policy,
    }
    let root: Root = toml::from_str(text).map_err(|_| Failure::InvalidRequest)?;
    root.query
        .check(1, &Map::from([("ADLB".into(), "labs".into())]))?;
    Ok(root.query)
}

pub(super) fn access() -> Access {
    let fields = ["PARAMCD", "PARAM", "AVISIT", "AVISITN"].map(String::from);
    Access {
        visible: true,
        metadata: fields.clone().into(),
        compute: fields.into(),
        ..Default::default()
    }
}

pub(super) fn clean() -> policy::Finding {
    policy::Finding {
        floor: 0,
        exposure: false,
        verified: true,
    }
}

pub(super) fn assurance() -> Assurance {
    Assurance {
        prior_terms: None,
        profile: "routine".into(),
        assertion: "routine-schedule".into(),
        declarations: [
            ("PARAMCD", "test-code"),
            ("PARAM", "test-label"),
            ("AVISIT", "visit-label"),
            ("AVISITN", "visit-position"),
            ("USUBJID", "private-support-key"),
            ("AVAL", "private-measurement"),
        ]
        .into_iter()
        .map(|(n, r)| (n.into(), r.into()))
        .collect(),
        channels_safe: true,
        prior_history: true,
        authorized_schedule: true,
        parameter_absence: true,
        guaranteed_support: 2,
        content: true,
        linkage: true,
        review_available: false,
        computation: clean(),
        combined: clean(),
    }
}

fn prepare(
    policy: &Policy,
    source: &Source,
    sql: &str,
    access: &Access,
    a: &Assurance,
) -> Result<policy::Decision> {
    let mut req = parse(sql)?;
    req.output = Output::Values;
    let p = policy.prepare(
        Context {
            source,
            access,
            assurance: a,
            request: &req,
            parent: None,
            started: Instant::now(),
        },
        &mut Default::default(),
    )?;
    assert_eq!(p.evidence["scope"], "lab_visits");
    assert!(!p.validation());
    Ok(p.compute)
}

#[test]
fn validate_the_documented_policy_and_intersect_permissions_before_a_scan() {
    let base = definition();
    let policy = load(base).unwrap();
    let (s, _) = source(fixture("adlb.json"), Format::DatasetJson, "ADLB");
    let fields = access();
    let mut proof = assurance();
    let before = SCANS.get();
    for sql in [DISCOVERY, VISITS] {
        let d = prepare(&policy, &s, sql, &fields, &proof).unwrap();
        assert_eq!(d.level, Level::Minimal);
        assert!(!d.review);
    }
    let bad = [
        ("ADLB", "ADSL"),
        ("version = 1", "version = 2"),
        ("epoch = 1", "epoch = 2"),
        ("query.profiles", "query.profile"),
        (
            "participant_key =",
            "participant_key = {}\nparticipant_key =",
        ),
        ("variables = [\"PARAMCD\"", "variables = [\"[A-Z]\""),
        ("type = \"numeric\"", "type = \"numberish\""),
        ("profile = \"descriptor\"", "profile = \"unknown\""),
        (
            "profile = \"descriptor\"",
            "unknown = 1\nprofile = \"descriptor\"",
        ),
        ("compute_ceiling = 1", "compute_ceiling = 3"),
        ("seconds = 10", "seconds = 11"),
        ("request_bytes = 65536", "request_bytes = 65537"),
        ("plan_nodes = 32", "plan_nodes = 33"),
        ("response_bytes = 1048576", "response_bytes = 1048577"),
        ("distinct_tuples = 100", "distinct_tuples = 10001"),
        ("source_rows = 100", ""),
        ("working_bytes = 134217728", "working_bytes = 134217729"),
        (
            "projection = [\"PARAMCD\", \"PARAM\"]",
            "projection = [\"PARAMCD\", \"AVAL\"]",
        ),
        (
            "order = [\"AVISITN\", \"AVISIT\"]",
            "order = [\"AVISIT\", \"AVISITN\"]",
        ),
    ];
    for (from, to) in bad {
        let changed = base.replace(from, to);
        assert_ne!(base, changed);
        assert!(load(&changed).is_err(), "{from}");
    }
    let mut denied = fields.clone();
    denied.compute.remove("PARAMCD");
    assert_eq!(
        prepare(&policy, &s, VISITS, &denied, &proof),
        Err(Failure::Denied)
    );
    for edit in [
        "deny_filterable = [\"PARAMCD\"]",
        "deny_selectable = [\"AVISIT\"]",
        "deny_orderable = [\"AVISITN\"]",
        "compute_ceiling = 0",
        "delivery_ceiling = 0",
        "delivery_floor = 3",
        "minimum_per_returned_tuple = 3",
        "attributes.AVISIT = { identifier=false, patient_specific=true, quasi_identifier=false }",
    ] {
        let m = load(&base.replace(
            "[query.source.routine]",
            &format!("[query.source.routine]\n{edit}"),
        ))
        .unwrap();
        assert!(prepare(&m, &s, VISITS, &fields, &proof).is_err(), "{edit}");
    }
    let typed = "SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD=1 ORDER BY AVISITN";
    assert_eq!(
        prepare(&policy, &s, typed, &fields, &proof),
        Err(Failure::Type("string"))
    );
    denied.metadata.remove("PARAMCD");
    assert_eq!(
        prepare(&policy, &s, typed, &denied, &proof),
        Err(Failure::Denied)
    );
    proof.declarations.remove("PARAM");
    assert_eq!(
        prepare(&policy, &s, VISITS, &fields, &proof),
        Err(Failure::Evidence)
    );
    assert_eq!(SCANS.get(), before);
}

#[test]
fn role_assignment_is_schema_bound_and_cannot_create_a_grant() {
    let base = definition().replace("PARAMCD = \"test-code\"", "");
    let rule = "\n[[query.activate]]\ndatasets=[\"AD*\"]\nvariables=[\"PARAM??\"]\ntype=\"string\"\nrole=\"test-code\"\n";
    let cfg = load(&(base.clone() + rule)).unwrap();
    let (s, _) = source(fixture("adlb.json"), Format::DatasetJson, "ADLB");
    let mut grant = access();
    let mut proof = assurance();
    assert!(prepare(&cfg, &s, VISITS, &grant, &proof).is_ok());
    for text in [
        base.clone(),
        base.clone() + rule + rule,
        base + &rule.replace("string", "numeric"),
    ] {
        let r = load(&text).and_then(|p| prepare(&p, &s, VISITS, &grant, &proof));
        assert!(r.is_err());
    }
    proof.declarations.remove("PARAMCD");
    assert!(prepare(&cfg, &s, VISITS, &grant, &proof).is_err());
    let invalid = VISITS.replace("'ALT'", "7");
    assert_eq!(
        prepare(&cfg, &s, &invalid, &grant, &proof).err(),
        Some(Failure::Evidence)
    );
    assert!(matches!(
        prepare(&cfg, &s, &invalid, &grant, &assurance()),
        Err(Failure::Type(_))
    ));
    grant.compute.remove("PARAMCD");
    assert!(prepare(&cfg, &s, VISITS, &grant, &assurance()).is_err());
}

#[cfg(feature = "private-qualification")]
#[test]
fn private_domain_conformance_never_grants_a_query_or_reports_samples() {
    let base = definition().replace("PARAMCD = \"test-code\"", "");
    let policy = load(
        &(base
            + r#"
[[query.activate]]
datasets = ["ADLB"]
variables = ["PARAMCD"]
type = "string"
role = "test-code"
domain = { allowed = ["ALT", "ZX"], allow_missing = true }
"#),
    )
    .unwrap();
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("adlb.json");
    let columns = json!(["USUBJID", "PARAMCD", "PARAM", "AVISIT", "AVISITN", "AVAL"]);
    for (code, expected) in [
        (json!("ALT"), true),
        (json!("OTHER"), false),
        (Value::Null, false),
    ] {
        let rows = json!([
            ["S1", code, "Test", "Day 2", 2, 1.0],
            ["S2", null, "Test", "Day 2", 2, 1.0]
        ]);
        std::fs::write(&path, document("ADLB", &columns, &rows).to_string()).unwrap();
        let (member, _) = source(path.clone(), Format::DatasetJson, "ADLB");
        let mut proof = assurance();
        let fields = access();
        let before = SCANS.get();
        let evidence = policy
            .activation(&member, &fields, &proof, Instant::now(), |_| Ok(()))
            .unwrap();
        let mut expected_record = json!({
            "policy":"adlb-synthetic-1",
            "roles":{"USUBJID":"private-support-key", "PARAM":"test-label",
                     "AVISIT":"visit-label", "AVISITN":"visit-position", "AVAL":"private-measurement"},
            "profiles":{"USUBJID":["participant_key"], "PARAMCD":["descriptor"],
                        "PARAM":["descriptor"], "AVISIT":["descriptor"],
                        "AVISITN":["descriptor"], "AVAL":["observation"]},
            "private_domains":{"PARAMCD":expected}
        });
        assert_eq!(evidence, expected_record);
        assert_eq!(
            prepare(&policy, &member, VISITS, &fields, &proof),
            Err(Failure::Evidence)
        );
        assert_eq!(SCANS.get(), before + 1);

        // A prefix cannot establish conformance, even when its first code
        // would already decide the answer for a complete scan.
        let mut limited = policy.clone();
        limited.limits.source_rows = 1;
        assert_eq!(
            limited.activation(&member, &fields, &proof, Instant::now(), |_| Ok(())),
            Err(Failure::Scan)
        );
        assert_eq!(SCANS.get(), before + 2);

        // Without a trusted declaration the worker should not even run the check.
        proof.declarations.remove("PARAMCD");
        let skipped = policy
            .activation(&member, &fields, &proof, Instant::now(), |_| Ok(()))
            .unwrap();
        expected_record["private_domains"] = json!({});
        assert_eq!(skipped, expected_record);
        assert_eq!(SCANS.get(), before + 2);
    }
}

#[test]
fn independent_dimension_and_review_routes() {
    let book = oracle(&["requests"]);
    let key = oracle(&["expected", "--suite", "policy"]);
    let mut count = 0;
    for (id, c) in book["cases"]
        .as_object()
        .unwrap()
        .iter()
        .filter(|(id, _)| id.starts_with("policy."))
    {
        count += 1;
        let actual = if let Some(review) = c["review_route"].as_str() {
            let mut route = Route {
                role_floor: Level::Minimal,
                output: Output::Reference,
                singleton: engine::Singleton::Withhold,
                computation: clean(),
                combined: clean(),
                inherited: Level::Minimal,
                compute: Some(Grant {
                    floor: Level::Medium,
                    automatic: Some(Level::Medium),
                    reviewable: false,
                }),
                delivery: Some(Grant {
                    floor: Level::Minimal,
                    automatic: Some(Level::Minimal),
                    reviewable: review != "unavailable",
                }),
                minimum: 2,
                empty: false,
            };
            let action = match route.before(&mut Default::default()) {
                Err(Failure::Denied) => "deny_before_scan",
                Ok(q) => {
                    if review == "lost_after_scan" {
                        route.delivery.as_mut().unwrap().reviewable = false;
                    }
                    match route.reference(&mut Default::default(), q, clean()) {
                        Ok(decision) if decision.review => "hold_for_delivery",
                        Err(Failure::Denied) => "withhold_after_scan_started",
                        _ => panic!("unexpected delivery"),
                    }
                }
                _ => panic!("unexpected computation"),
            };
            json!({"action":action})
        } else {
            let mut res = classify::Resolution::default();
            let fields: Vec<String> = serde_json::from_value(c["field_uses"].clone()).unwrap();
            for n in &fields {
                let patient = matches!(n.as_str(), "SEX" | "RACE" | "AGE" | "TRT01A" | "AVAL");
                let quasi = matches!(n.as_str(), "SEX" | "RACE" | "AGE" | "SITEID");
                res.fields.insert(
                    n.clone(),
                    classify::Attributes {
                        identifier: false,
                        patient_specific: patient,
                        quasi_identifier: quasi,
                    },
                );
                res.roles.insert(n.clone(), n.clone());
            }
            let step = Step {
                columns: fields.clone(),
                predicates: vec![],
                distinct: true,
                order: fields,
            };
            let dims = res.dimensions(&[step]).unwrap();
            json!({"counts":[dims.patient,dims.quasi],"within_caps":dims.within(Some(3),Some(2))})
        };
        assert_eq!(actual, key[id], "{id}");
    }
    assert_eq!(count, 9);
}

#[test]
fn operation_source_result_and_combined_floors_stay_bound() {
    let p = load(definition()).unwrap();
    let (member, _) = source(fixture("adlb.json"), Format::DatasetJson, "ADLB");
    let access = access();
    let mut proof = assurance();
    let mut req = parse(VISITS).unwrap();
    req.output = Output::Values;
    let run = |request: &Request, assurance: &Assurance, finding: policy::Finding| {
        let permit = p.prepare(
            Context {
                source: &member,
                access: &access,
                assurance,
                request,
                parent: None,
                started: Instant::now(),
            },
            &mut Default::default(),
        )?;
        let (dir, mut a, ticket) = ledger::tests::setup();
        let mut log = ledger::tests::open(&dir, &a);
        log.reserve(&mut a, &ticket, &permit.evidence, None, 1)?;
        permit.perform(log.execution(1)?, || Ok(()), |_| Ok(finding))
    };
    let start = SCANS.get();
    req.op = Op::Validate;
    let v = run(&req, &proof, clean()).ok().unwrap();
    assert!(matches!(v,policy::Candidate::Validated(terms) if terms==["unverified"]));
    req.source = "OTHER".into();
    assert_eq!(run(&req, &proof, clean()).err(), Some(Failure::Denied));
    req.op = Op::Query;
    assert_eq!(run(&req, &proof, clean()).err(), Some(Failure::Denied));
    req.source = "ADLB".into();
    proof.combined.exposure = true;
    assert_eq!(run(&req, &proof, clean()).err(), Some(Failure::Prohibited));
    proof.combined = clean();
    proof.computation.floor = 2;
    assert_eq!(run(&req, &proof, clean()).err(), Some(Failure::Denied));
    assert_eq!(SCANS.get(), start);
    proof.computation = clean();
    let result = run(&req, &proof, clean()).ok().unwrap();
    assert!(
        matches!(result,policy::Candidate::Values(d,c,r) if !d.review && c==["AVISIT","AVISITN"] && r.len()==2)
    );
    for (finding, error) in [
        (
            policy::Finding {
                exposure: true,
                ..clean()
            },
            Failure::Prohibited,
        ),
        (
            policy::Finding {
                verified: false,
                ..clean()
            },
            Failure::Evidence,
        ),
        (
            policy::Finding {
                floor: 3,
                ..clean()
            },
            Failure::Denied,
        ),
    ] {
        assert_eq!(run(&req, &proof, finding).err(), Some(error));
    }
    assert_eq!(SCANS.get(), start + 4);
}

#[test]
fn private_contributors_and_mode_are_mandatory_for_values() {
    let (member, _) = source(fixture("adae.json"), Format::DatasetJson, "ADAE");
    let visible = member.columns.iter().cloned().collect();
    let req = parse("SELECT DISTINCT AEDECOD FROM ADAE WHERE TRTEMFL='Y'").unwrap();
    let plan = Plan::bind(
        &member,
        &[req.step],
        &visible,
        Some(evidence(&["AEDECOD".into()])),
        &bounds(),
        Instant::now(),
    )
    .unwrap();
    let answer = plan.execute().unwrap();
    let grant = Grant {
        floor: Level::Minimal,
        automatic: Some(Level::Medium),
        reviewable: true,
    };
    let mut route = Route {
        role_floor: Level::Medium,
        compute: Some(grant),
        delivery: Some(grant),
        minimum: 2,
        empty: false,
        inherited: Level::NoNewRisk,
        output: Output::Values,
        computation: clean(),
        combined: clean(),
        singleton: engine::Singleton::Withhold,
    };
    let q = route.before(&mut Default::default()).unwrap();
    assert_eq!(q.level, Level::Medium);
    assert_eq!(answer.minimum_support(), Some(1));
    assert_eq!(
        route.reference(&mut Default::default(), q, clean()).err(),
        Some(Failure::Denied)
    );
    assert_eq!(
        route
            .candidate(&mut Default::default(), q, &answer, clean())
            .err(),
        Some(Failure::Denied)
    );
    route.minimum = 1;
    route.singleton = engine::Singleton::Review;
    assert!(
        route
            .candidate(&mut Default::default(), q, &answer, clean())
            .unwrap()
            .review
    );
    let exposure = policy::Finding {
        exposure: true,
        ..clean()
    };
    assert_eq!(
        route
            .candidate(&mut Default::default(), q, &answer, exposure)
            .err(),
        Some(Failure::Prohibited)
    );
    route.output = Output::Reference;
    assert_eq!(
        route
            .candidate(&mut Default::default(), q, &answer, clean())
            .err(),
        Some(Failure::Denied)
    );
}

#[test]
fn adverse_event_controls_cannot_become_an_ordinary_grant() {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Root {
        query: Policy,
    }
    let policy = include_str!("../../../../../tests/qualification/events.toml");
    let parse = |text: &str| {
        let file: Root = toml::from_str(text).unwrap();
        file.query
            .check(1, &Map::from([("ADAE".into(), "labs".into())]))
    };
    parse(policy).unwrap();
    for changed in [
        policy.replace("private-adae-control", "private-test"),
        policy.replace(
            "minimum_per_returned_tuple = 5",
            "minimum_per_returned_tuple = 4",
        ),
        policy.replace("delivery_ceiling = 1", "delivery_ceiling = 2"),
        policy.replace("compute_floor = 3", "compute_floor = 2"),
        policy.replace(
            "input = \"named-dataset\"",
            "input = \"dataset-or-reference\"",
        ),
        policy.replace("event-arm", "visits"),
    ] {
        assert_eq!(parse(&changed), Err(Failure::Denied));
    }
}

#[test]
fn inherited_subject_predicates_never_survive_a_v2_refinement() {
    let (member, _) = source(fixture("adlb.json"), Format::DatasetJson, "ADLB");
    let policy = load(definition()).unwrap();
    let mut a = assurance();
    let grant = access();
    let mut req = Request::decode(
        &serde_json::to_vec(&json!({"version":2,"command":{
            "op":"query","sql":"SELECT DISTINCT PARAMCD FROM RESULT_REF","result_ref":"child"
        }}))
        .unwrap(),
    )
    .unwrap();
    let before = SCANS.get();
    let parent = policy::Lineage {
        source: "ADLB".into(),
        floor: Level::Minimal,
        keys: ["root", "child"]
            .map(|k| crate::gateway::hash(k.as_bytes()))
            .into(),
        steps: vec![
            parse("SELECT PARAMCD FROM ADLB WHERE USUBJID='outside'")
                .unwrap()
                .step,
            sql::parse("SELECT PARAMCD FROM RESULT_REF").unwrap().1,
        ],
    };
    for (channels, history) in [(true, true), (true, false), (false, true)] {
        a.channels_safe = channels;
        a.prior_history = history;
        for op in [Op::Query, Op::Validate] {
            for output in [Output::Reference, Output::Values] {
                req.op = op;
                req.output = output;
                let mut proof = receipt::Receipt::default();
                let result = policy.prepare(
                    Context {
                        source: &member,
                        access: &grant,
                        assurance: &a,
                        request: &req,
                        parent: Some(&parent),
                        started: Instant::now(),
                    },
                    &mut proof,
                );
                assert_eq!(result.err(), Some(Failure::Prohibited));
                assert!(
                    proof.record()["catalog"]
                        .as_array()
                        .unwrap()
                        .contains(&json!("Q04"))
                );
            }
        }
    }
    assert_eq!(before, SCANS.get());
}
