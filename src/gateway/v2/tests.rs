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
fn syntax_and_unsupported_and_prohibited_are_distinct() {
    for q in [
        "SELEC DISTINCT X FROM T",
        "SELECT FROM D",
        "SELECT X FROM",
        "SELECT X FROM T WHERE X =",
        "SELECT X FROM T WHERE X='oops",
    ] {
        assert_eq!(parse(q).err(), Some(Failure::Syntax), "{q}");
    }
    for q in [
        "DELETE FROM T",
        "SELECT X FROM T; SELECT Y FROM T",
        "SELECT A FROM 'file'",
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
mod native;
