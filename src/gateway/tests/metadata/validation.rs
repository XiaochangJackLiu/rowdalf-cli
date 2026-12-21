use super::{Study, fixture};
use crate::gateway::source::SCANS;
use serde_json::{Value, json};
use std::fs;

const POLICY: &str = r#"
visible=true
metadata=["TRTEMFL","AEDECOD","AESEQ","ASTDT"]
compute=["TRTEMFL","AEDECOD","AESEQ","ASTDT"]
expose=[]
audit_decision=true
"#;
const DICTIONARY: &str = r#"
[sources.DATA.codelists.TRTEMFL]
source="Synthetic protocol"
id="FLAGS"
version="v1"
terms=[{code="Y",meaning="Treatment-emergent"},{code="01",meaning="Review"},{code="aB",meaning="Review"}]
"#;
const RELEASE: &str = "[codelists]\nTRTEMFL='v1'\n";

fn request(value: Value) -> Value {
    json!({"op":"validate","dataset":"DATA","equals":{"column":"TRTEMFL","value":value},"columns":["AEDECOD"]})
}

fn assessment(structure: &str, compute: &str, terminology: &str) -> Value {
    json!({"version":1,"result":{"kind":"validation","structure":structure,
        "compute":compute,"terminology":terminology}})
}

fn assert_no_execution(study: &Study, scans: usize) {
    assert_eq!(SCANS.get(), scans);
    let state = study.0.path().join("workspaces/trial/state");
    let db = rusqlite::Connection::open_with_flags(
        state.join("registry.sqlite3"),
        rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY,
    )
    .unwrap();
    for table in ["handles", "lineage", "sessions", "tasks"] {
        let count: i64 = db
            .query_row(&format!("SELECT count(*) FROM {table}"), [], |r| r.get(0))
            .unwrap();
        assert_eq!(count, 0, "unexpected {table}");
    }
    assert!(!state.join("results").exists());
}

#[test]
fn validation_checks_types_and_exact_codes_without_observing_matches() {
    let study = Study::new();
    study.configure(
        &fixture("synthetic-json/adae.json"),
        "dataset_json",
        "generic",
        DICTIONARY,
        &format!("{POLICY}{RELEASE}"),
    );
    let scans = SCANS.get();
    for code in ["Y", "aB", "01"] {
        assert_eq!(
            study.call(request(json!(code)), 0),
            assessment("valid", "permitted", "declared")
        );
    }
    for code in ["y", "AB", "1", "PRIVATE_LITERAL"] {
        assert_eq!(
            study.call(request(json!(code)), 0),
            assessment("valid", "permitted", "absent_from_version")
        );
    }
    let mut cmd = request(json!(1));
    assert_eq!(
        study.call(cmd.clone(), 0),
        assessment("literal_type_mismatch", "permitted", "unverified")
    );
    cmd["columns"] = json!(["ASTDT"]);
    assert_eq!(
        study.call(cmd.clone(), 0),
        assessment("unsupported_type", "permitted", "unverified")
    );
    cmd["equals"]["value"] = json!("Y");
    assert_eq!(
        study.call(cmd.clone(), 0),
        assessment("unsupported_type", "permitted", "declared")
    );
    cmd["columns"] = json!(["AESEQ"]);
    cmd["equals"] = json!({"column":"ASTDT","value":"2024-01-10"});
    assert_eq!(
        study.call(cmd.clone(), 0),
        assessment("unsupported_type", "permitted", "unverified")
    );
    cmd["equals"] = json!({"column":"AESEQ","value":1.5});
    assert_eq!(
        study.call(cmd.clone(), 0),
        assessment("literal_type_mismatch", "permitted", "unverified")
    );
    cmd["equals"]["value"] = json!(1);
    assert_eq!(
        study.call(cmd, 0),
        assessment("valid", "permitted", "unverified")
    );
    let log = fs::read_to_string(study.0.path().join("audit/events.jsonl")).unwrap();
    assert!(!log.contains("PRIVATE_LITERAL"));
    assert_no_execution(&study, scans);
}

#[test]
fn validation_enforces_visibility_and_never_grants_execution() {
    let study = Study::new();
    let path = study.0.path().join("adae.json");
    fs::copy(fixture("synthetic-json/adae.json"), &path).unwrap();
    study.configure(&path, "dataset_json", "generic", DICTIONARY, POLICY);
    let cmd = request(json!("Y"));
    assert_eq!(
        study.call(cmd.clone(), 0),
        assessment("valid", "permitted", "unverified")
    );
    let policy = study.0.path().join("workspaces/trial/policies/DATA.toml");
    let narrowed = POLICY.replace(
        "compute=[\"TRTEMFL\",\"AEDECOD\",\"AESEQ\",\"ASTDT\"]",
        "compute=[\"TRTEMFL\"]",
    );
    fs::write(&policy, narrowed).unwrap();
    study.admin("activate_policy", 2, 0);
    assert_eq!(
        study.call(cmd.clone(), 0),
        assessment("valid", "denied", "unverified")
    );
    study.check_filter("TRTEMFL", "AEDECOD", "Y", false);

    fs::write(
        &policy,
        "visible=true\nmetadata=['TRTEMFL']\ncompute=['TRTEMFL','AEDECOD']\nexpose=[]",
    )
    .unwrap();
    study.admin("activate_policy", 3, 0);
    for name in ["AEDECOD", "UNKNOWN"] {
        let mut hidden = request(json!(false));
        hidden["columns"] = json!(["TRTEMFL", name]);
        study.call(hidden.clone(), 3);
        hidden["columns"] = json!(["TRTEMFL"]);
        hidden["equals"]["column"] = json!(name);
        study.call(hidden, 3);
    }
    let mut missing = cmd.clone();
    missing["dataset"] = json!("UNKNOWN");
    study.call(missing, 3);
    fs::write(&policy, POLICY).unwrap();
    study.admin("activate_policy", 4, 0);
    fs::write(&path, b"{}").unwrap();
    study.call(cmd.clone(), 3);
    fs::remove_file(&path).unwrap();
    study.call(cmd, 3);
}

#[test]
fn validation_rejects_execution_options_and_invalid_shapes() {
    let study = Study::new();
    study.configure(
        &fixture("synthetic-json/adae.json"),
        "dataset_json",
        "generic",
        "",
        POLICY,
    );
    let scans = SCANS.get();
    for (key, value) in [
        ("output", json!("reference")),
        ("output", json!("rows")),
        ("mode", json!("async")),
        ("async_session", json!(null)),
        ("result_ref", json!("handle")),
        ("dataset", json!("../invalid")),
        ("equals", json!({"column":"","value":"Y"})),
        ("columns", json!([])),
        ("columns", json!(["AESEQ", "AESEQ"])),
        ("columns", json!([""])),
    ] {
        let mut invalid = request(json!("Y"));
        invalid[key] = value;
        assert_eq!(
            study.call(invalid, 2),
            json!({"version":1,"error":"invalid_request"})
        );
    }
    assert_no_execution(&study, scans);
}
