//! Hard boundaries for the selected executor. All members are synthetic.
use super::*;

#[test]
fn a_policy_may_only_tighten_each_mandatory_query_limit() {
    let mut limits = bounds();
    limits.distinct_tuples = 10_000;
    let encoded = serde_json::to_value(limits).unwrap();
    for (name, ceiling) in [
        ("request_bytes", 65536_usize),
        ("plan_nodes", 32),
        ("equalities", 32),
        ("projection_fields", 16),
        ("order_keys", 16),
        ("distinct_tuples", 10_000),
        ("response_bytes", 1 << 20),
        ("working_bytes", 128 << 20),
        ("seconds", 10),
    ] {
        let mut candidate = encoded.clone();
        assert_eq!(candidate[name], ceiling);
        for (n, ok) in [
            (0, false),
            (ceiling - 1, true),
            (ceiling, true),
            (ceiling + 1, false),
        ] {
            candidate[name] = json!(n);
            let limits: Bounds = serde_json::from_value(candidate.clone()).unwrap();
            assert_eq!(limits.check().is_ok(), ok, "{name} = {n}");
        }
        candidate.as_object_mut().unwrap().remove(name);
        assert!(
            serde_json::from_value::<Bounds>(candidate).is_err(),
            "{name}"
        );
    }
    for key in ["source_bytes", "source_rows"] {
        let mut candidate = encoded.clone();
        candidate[key] = json!(0);
        assert!(
            serde_json::from_value::<Bounds>(candidate.clone())
                .unwrap()
                .check()
                .is_err()
        );
        candidate.as_object_mut().unwrap().remove(key);
        assert!(serde_json::from_value::<Bounds>(candidate).is_err());
    }
}

#[test]
fn whole_wire_including_line_feed_is_capped() {
    let limits = bounds();
    let mut request = serde_json::to_vec(&json!({
        "version":2, "command":{"op":"query", "sql": DISCOVERY}
    }))
    .unwrap();
    request.resize(limits.request_bytes, b' ');
    assert!(Request::decode(&request).is_ok());
    request.push(b' ');
    assert_eq!(
        Request::decode(&request).err(),
        Some(Failure::InvalidRequest)
    );
    let mut full = "x".repeat(limits.response_bytes - 3);
    let body = limits.encode(&full, Instant::now()).unwrap();
    assert_eq!(body.len(), 1 << 20);
    assert!(body.ends_with(b"\"\n"));
    full.push('x');
    assert_eq!(limits.encode(&full, Instant::now()), Err(Failure::Limit));
}

#[test]
fn maximum_field_and_order_lists_bind_together() {
    let root = tempfile::tempdir().unwrap();
    let file = root.path().join("adlb.json");
    let names: Vec<_> = (0..17).map(|i| format!("FIELD{i}")).collect();
    let data = document("ADLB", &json!(names), &json!([names]));
    std::fs::write(&file, data.to_string()).unwrap();
    let (member, _) = source(file, Format::DatasetJson, "ADLB");
    let list = names[..16].join(",");
    let order = names[..16]
        .iter()
        .rev()
        .cloned()
        .collect::<Vec<_>>()
        .join(",");
    let request = parse(&format!("SELECT {list} FROM ADLB ORDER BY {order}")).unwrap();
    let answer = run_engine(&request, &member).unwrap();
    assert_eq!(answer["rows"], json!([&names[..16]]));
    for sql in [
        format!("SELECT {list},FIELD16 FROM ADLB"),
        format!("SELECT {list} FROM ADLB ORDER BY {order},FIELD16"),
    ] {
        assert_eq!(parse(&sql).err(), Some(Failure::Unsupported));
    }
}

#[test]
fn count_whole_distinct_set_with_private_support_before_serialization() {
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("adlb.json");
    let mut limits = bounds();
    limits.source_rows = 10_002;
    limits.distinct_tuples = 10_000;
    let fields = json!(["USUBJID", "PARAMCD", "PARAM"]);
    let step = parse(DISCOVERY).unwrap().step;
    let visible = ["PARAMCD".to_owned(), "PARAM".to_owned()]
        .into_iter()
        .collect();
    let mut rows = (0..10_000)
        .rev()
        .map(|i| json!(["key", format!("{i:05}"), "label"]))
        .collect::<Vec<_>>();
    rows.push(json!(["another", "00001", "label"]));
    for extra in [false, true] {
        if extra {
            rows.push(json!(["another", "10000", "label"]));
        }
        let data = document("ADLB", &fields, &json!(rows));
        std::fs::write(&path, data.to_string()).unwrap();
        let (member, _) = source(path.clone(), Format::DatasetJson, "ADLB");
        let plan = Plan::bind(
            &member,
            std::slice::from_ref(&step),
            &visible,
            Some(evidence(&[])),
            &limits,
            Instant::now(),
        )
        .unwrap();
        let result = plan.execute();
        if extra {
            assert_eq!(result.err(), Some(Failure::Limit));
        } else {
            let answer = result.unwrap();
            assert_eq!(answer.minimum_support(), Some(1));
            let tuples = answer.rows().unwrap();
            assert_eq!(tuples.len(), 10_000);
            assert_eq!(tuples[0][0], "00000");
            assert_eq!(tuples[9999][0], "09999");
        }
    }
}
