use super::*;
use serde_json::{Value, json};

fn parse(sql: &str) -> Result<Request> {
    Request::decode(
        &serde_json::to_vec(&json!({"version":2,"command":{"op":"query","sql":sql}})).unwrap(),
    )
}

#[test]
fn exactly_one_strict_envelope_without_authority() {
    let example = r#"{"version":2,"command":{"op":"validate","sql":"SELECT A FROM B"}}"#;
    let req = Request::decode(example.as_bytes()).unwrap();
    assert_eq!(req.output, Output::Reference);
    assert_eq!(req.op, Op::Validate);
    for extra in [
        r#""op":"query""#,
        r#""sql":"SELECT X FROM Y""#,
        r#""result_ref":null"#,
        r#""dataset":"B""#,
        r#""review":true"#,
        r#""output":"rows""#,
        r#""result_ref":"abc""#,
        r#""output":"values","output":"reference""#,
        r#""audience":"any""#,
    ] {
        let invalid = example.replace("\"op\"", &format!("{extra},\"op\""));
        assert_eq!(
            Request::decode(invalid.as_bytes()).err(),
            Some(Failure::InvalidRequest)
        );
    }
    for extra in [
        r#""session_id":"s""#,
        r#""version":2"#,
        r#""request_id":"abc""#,
    ] {
        assert!(Request::decode(format!("{{{extra},{}", &example[1..]).as_bytes()).is_err());
    }
    assert!(parse("SELECT A FROM RESULT_REF").is_err());
    let from_ref = example
        .replace("FROM B", "FROM RESULT_REF")
        .replace("\"op\"", "\"result_ref\":\"opaque\",\"op\"");
    assert!(Request::decode(from_ref.as_bytes()).is_ok());
    let mut bytes = example.as_bytes().to_vec();
    bytes.resize(crate::REQUEST_LIMIT as usize, b' ');
    assert!(Request::decode(&bytes).is_ok());
    bytes.push(b' ');
    assert!(Request::decode(&bytes).is_err());
}

#[test]
fn keep_exact_names_literals_repeated_filters_and_resolved_order() {
    let q=parse("select distinct AVISIT,AVISITN from ADLB WHERE PARAMCD = 'T''s ; --' and A=-3.5 AND A=2 AND f=TRUE order by AVISITN asc;").unwrap();
    assert_eq!(q.source, "ADLB");
    assert_eq!(q.step.columns, ["AVISIT", "AVISITN"]);
    assert_eq!(q.step.order, ["AVISITN", "AVISIT"]);
    assert!(q.step.distinct);
    let filters = serde_json::to_value(q.step.predicates).unwrap();
    assert_eq!(
        filters,
        json!([{"column":"PARAMCD","value":"T's ; --"},{"column":"A","value":-3.5},{"column":"A","value":2},{"column":"f","value":true}])
    );
    let q = parse("SELECT \"Variable\", a FROM ADLB").unwrap();
    assert_eq!(q.step.order, ["Variable", "a"]);
    let q: Value = serde_json::to_value(q).unwrap();
    assert_eq!(q["step"]["predicates"], json!([]));
}

#[test]
fn sql_integers_preserve_decimal_value_and_literal_class() {
    for (token, exact) in [
        ("-0", json!(0)),
        ("02", json!(2)),
        ("-002", json!(-2)),
        ("'02'", json!("02")),
        ("-9223372036854775808", json!(i64::MIN)),
        ("18446744073709551615", json!(u64::MAX)),
        ("02.0", json!(2.0)),
        ("02e0", json!(2.0)),
    ] {
        let plan = parse(&format!("SELECT A FROM D WHERE A={token}")).unwrap();
        let actual = serde_json::to_value(&plan.step.predicates[0].value).unwrap();
        assert_eq!(actual, exact, "{token}");
    }
}

#[test]
fn a_low_risk_or_unknown_finding_cannot_replace_a_missing_grant() {
    use risk::{Action, Check, Facts, Level, Stage};

    // Even a definition independent of the data requires permission. Rejection
    // must leave no record of a successful disclosure.
    let mut receipt = receipt::Receipt::default();
    let initial = receipt.record();
    assert_eq!(
        receipt.definition("PARAMCD", "v1", false),
        Err(Failure::Denied)
    );
    assert_eq!(receipt.record(), initial);
    receipt.definition("PARAMCD", "v1", true).unwrap();
    assert_eq!(receipt.record()["definitions"].as_array().unwrap().len(), 1);

    for (stage, stop) in [
        (Stage::Compute, Action::Deny),
        (Stage::Deliver, Action::Withhold),
    ] {
        for required_checks in [Check::Pass, Check::Unknown, Check::Fail] {
            let mut facts = Facts {
                stage,
                role_floor: Level::Minimal,
                query_floor: Level::Minimal,
                grant: None,
                required_checks,
                confirmed_exposure: false,
            };
            assert_eq!(risk::decide(Ok(facts)), (None, stop));
            // A known exposure takes precedence even when permission is missing.
            facts.confirmed_exposure = true;
            assert_eq!(
                risk::decide(Ok(facts)),
                (Some(Level::Prohibited), Action::Block)
            );
        }
    }
}

#[test]
fn only_public_repair_hints_can_differ_from_the_uniform_denial() {
    use Failure::*;
    for (failure, code) in [
        (InvalidRequest, "invalid_request"),
        (Unsupported, "unsupported_operation"),
        (Syntax(Hint::Select), "expected_select"),
        (Syntax(Hint::Identifier), "expected_identifier"),
        (Syntax(Hint::From), "expected_from"),
        (Syntax(Hint::By), "expected_by"),
        (Syntax(Hint::Equality), "expected_equality"),
        (Syntax(Hint::Literal), "expected_literal"),
        (Syntax(Hint::Malformed), "syntax_error"),
        (Type("factor"), "expected_text"),
        (Type("string"), "expected_text"),
        (Type("number"), "expected_number"),
        (Type("integer"), "expected_integer"),
        (Type("boolean"), "expected_boolean"),
    ] {
        let (status, bytes) = failure.reply();
        assert_eq!(status, 2);
        assert_eq!(
            bytes,
            format!("{{\"error\":\"{code}\",\"version\":2}}\n").as_bytes()
        );
        assert!(wire::is_error(status, bytes));
        assert!(!wire::is_error(3, bytes));
    }
    for failure in [
        Prohibited,
        Type("private"),
        Denied,
        Stale,
        SourceChanged,
        Evidence,
        MissingKey,
        Limit,
        Scan,
        Interrupted,
        Unavailable,
        Duplicate,
        ReviewClosed,
    ] {
        assert_eq!(failure.reply(), (3, ledger::DENIED));
    }
    assert!(wire::is_error(3, ledger::DENIED));
    assert!(!wire::is_error(2, ledger::DENIED));
    assert!(!wire::is_error(3, b"{\"error\":\"stale\",\"version\":2}\n"));
}

#[test]
fn syntax_and_unsupported_and_prohibited_are_distinct() {
    for (q, hint) in [
        ("SELEC DISTINCT X FROM T", Hint::Select),
        ("SELECT FROM D", Hint::Identifier),
        ("SELECT X FROM", Hint::Identifier),
        ("SELECT X", Hint::From),
        ("SELECT X FRM T", Hint::From),
        ("SELECT PARAM ADLB", Hint::From),
        ("SELECT X WHERE X = 0", Hint::From),
        ("SELECT X FORM T", Hint::From),
        ("SELECT X FROM T WHERE X", Hint::Equality),
        ("SELECT X FROM T WHERE X =", Hint::Literal),
        ("SELECT X FROM T WHERE X = ORDER BY X", Hint::Literal),
        ("SELECT X FROM T WHERE X = AND X = 2", Hint::Literal),
        ("SELECT X FROM T ORDER X", Hint::By),
        ("SELECT X FROM T WHERE X='oops", Hint::Malformed),
    ] {
        assert_eq!(parse(q).err(), Some(Failure::Syntax(hint)), "{q}");
    }
    for q in [
        "DELETE FROM T",
        "SELECT X FROM T; SELECT Y FROM T",
        "SELECT A FROM 'file'",
        "SELECT * FROM 'file'",
        "SELECT * FROM file:///example.json",
        "SELECT PARAMCD FROM https://example.invalid/data",
        "SELECT COUNT(*) FROM read_csv('file')",
        "SELECT * FROM T JOIN '/data'",
        "SELECT * FROM ./file",
        "SELECT X INTO T FROM T",
        "SELECT X FROM read_csv('file')",
        "SELECT X FROM T --comment",
    ] {
        assert_eq!(parse(q).err(), Some(Failure::Prohibited), "{q}");
    }
    for q in [
        "SELECT * FROM T",
        "SELECT X,X FROM T",
        "SELECT COUNT(*) FROM T",
        "SELECT X AS Y FROM T",
        "SELECT X FROM T ORDER BY X DESC",
        "SELECT X FROM T ORDER BY Y",
        "SELECT X FROM T LIMIT 1",
        "SELECT X FROM T JOIN S ON X=Y",
        "SELECT X FROM T WHERE X IS NULL",
        "SELECT A FROM T WHERE A=NULL",
        "SELECT A FROM T WHERE A=1 OR A=2",
        "SELECT X FROM T ORDER BY X,X",
        "SELECT A FROM T WHERE X=18446744073709551616",
        "SELECT A FROM T WHERE X=-9223372036854775809",
        "SELECT A FROM T WHERE X=3e-999",
        "SELECT A FROM T WHERE X=1e999",
    ] {
        assert_eq!(parse(q).err(), Some(Failure::Unsupported), "{q}");
    }
    for n in [16, 17] {
        let names = (0..n)
            .map(|i| format!("A{i}"))
            .collect::<Vec<_>>()
            .join(",");
        assert_eq!(
            parse(&format!("SELECT {names} FROM T ORDER BY {names}")).is_ok(),
            n == 16
        );
    }
    for n in [32, 33] {
        let where_clause = vec!["A=1"; n].join(" AND ");
        assert_eq!(
            parse(&format!("SELECT B FROM T WHERE {where_clause}")).is_ok(),
            n == 32
        );
    }
    assert!(parse(&format!("SELECT {} FROM T", "(".repeat(16000))).is_err());
}

#[cfg(any(target_os = "linux", target_os = "macos"))]
pub(super) mod native;
