use super::*;

const POLICY: &str = r#"
template="central"
standard_fields=true
formats=["rds","dataset_json","xpt_v5","xpt_v8","sas7bdat"]
refresh=true
compute=["ADSL.SAFFL","ADSL.USUBJID","ADAE.TRTEMFL"]
hide=["ADSL.USUBJID","ADAE.AEDECOD"]
release=["ADSL.SAFFL","ADAE.TRTEMFL"]
overridable=["ADSL.SAFFL"]
[collections]
analysis=["ADAE","ADSL"]
tabulation=["DM","TA"]
"#;
const CLINICAL: &str = r#"
[defaults."ADSL.SAFFL"]
convention={role="safety_population_flag",source="Central vocabulary",version="5"}
domain={id="flag",source="Approved convention",version="5",terms=[{code="Y",meaning="Eligible"}]}

[defaults."ADAE.AEDECOD"]
convention={role="hidden_term",source="PRIVATE_HIDDEN",version="1"}

[studies.trial]
deny_compute=["ADSL.SAFFL"]
hide=["ADAE.AESEQ"]
[studies.trial.overrides."ADSL.SAFFL"]
convention={role="review_flag",source="Study specification",version="6"}
"#;

fn publish(t: &Trial, epoch: u64, p: &str, k: &str) {
    for (file, body) in [("organization", p), ("clinical", k)] {
        fs::write(
            t.0.path().join(format!("{file}.toml")),
            format!("epoch={epoch}\n{body}"),
        )
        .unwrap();
    }
}
fn setup() -> Trial {
    let t = Trial::new();
    let root = t.0.path();
    let uid = Uid::effective();
    fs::write(
        root.join("config.toml"),
        format!("organization=true\n[workspaces.trial]\nuid={uid}\n[workspaces.other]\nuid={uid}"),
    )
    .unwrap();
    // The account-wide policy must work with no project or study assignment.
    fs::remove_file(t.workspace().join("assignment.toml")).unwrap();
    fs::create_dir_all(root.join("workspaces/other/collections/analysis")).unwrap();
    fs::copy(
        fixture("synthetic-rds/adsl-N.rds"),
        root.join("workspaces/other/collections/analysis/adsl.rds"),
    )
    .unwrap();
    publish(&t, 1, POLICY, CLINICAL);
    t
}
fn other(t: &Trial, cmd: Value, status: u8) -> Value {
    let mut output = vec![];
    let code = process(
        t.0.path(),
        Principal::Uid(Uid::effective().as_raw()),
        Some("other"),
        Interface::Data,
        json!({"version":1,"command":cmd}).to_string().as_bytes(),
        &mut output,
    )
    .unwrap_or_else(|e| {
        let (raw, s, _) = reply(Err(e));
        output = raw;
        s
    });
    assert_eq!(code, status);
    serde_json::from_slice::<Value>(&output).unwrap()["result"].clone()
}

#[test]
fn shared_policy_activates_studies_without_agent_files() {
    let t = setup();
    let inventory = t.short(&["inventory"], "", 0);
    assert_eq!(inventory["setup"], "initialize");
    assert_eq!(inventory["sources"][0]["datasets"], json!(["ADAE", "ADSL"]));
    t.apply(0, 1, PROPOSAL, 3);
    t.call(
        json!({"op":"initialize","datasets":["ADSL"],"epoch":1,"base":0,"compute":["USUBJID"]}),
        2,
    );
    t.short(&["initialize", "0", "1", "ADSL", "HIDDEN"], "", 3);
    t.short(&["initialize", "0", "1", "ADSL", "ADSL"], "", 2);
    t.short(&["initialize", "0", "1", "../ADSL"], "", 2);
    t.short(&["initialize", "0", "1", "ADSL", "ADAE"], "", 0);
    let same = t.call(
        json!({"op":"initialize","datasets":["ADSL","ADAE"],"base":1,"epoch":1}),
        0,
    );
    assert_eq!(same["revision"], 1);
    assert_eq!(t.counts(), (2, 1));
    let lookup = t.short(&["lookup", "review_flag"], "", 0);
    let flag = &lookup["facts"][0];
    assert_eq!(flag["role"]["source"], "Study specification");
    assert_eq!(flag["role"]["status"], "suggested");
    assert!(flag.get("domain").is_none());
    assert_eq!(
        t.short(&["lookup", "hidden_term"], "", 0)["facts"],
        json!([])
    );
    assert_eq!(
        t.short(&["explain", "ADAE", "TRTEMFL"], "", 0)["fact"]["missing_evidence"],
        json!(["approved_code_definition"])
    );
    t.short(&["explain", "ADAE", "AESEQ"], "", 3);
    t.short(&["describe", "ADSL"], "", 0);
    t.short(&["query", "ADSL", "SAFFL", "\"Y\"", "SAFFL"], "", 3);
    let result = t.short(&["validate", "ADSL", "SAFFL", "\"Y\"", "SAFFL"], "", 0);
    assert_eq!(result["compute"], "denied");
    assert_eq!(result["terminology"], "unverified");
    other(
        &t,
        json!({"op":"initialize","datasets":["ADSL"],"base":0,"epoch":1}),
        0,
    );
    let role = other(
        &t,
        json!({"op":"lookup","role":"safety_population_flag"}),
        0,
    );
    assert_eq!(role["facts"][0]["role"]["source"], "Central vocabulary");
    assert_eq!(role["facts"][0]["domain"]["terms"][0]["code"], "Y");
    other(
        &t,
        json!({"op":"explain","dataset":"ADSL","field":"USUBJID"}),
        3,
    );
    let v = other(
        &t,
        json!({"op":"validate","dataset":"ADSL","equals":{"column":"SAFFL","value":"Y"},"columns":["SAFFL"]}),
        0,
    );
    assert_eq!(v["compute"], "permitted");
    assert_eq!(v["terminology"], "declared");
}

#[test]
fn rollback_denial_is_audited_across_workspaces_after_journal_failure() {
    let t = setup();
    t.short(&["initialize", "0", "1", "ADSL"], "", 0);
    let log = t.0.path().join("audit/events.jsonl");
    let previous = fs::read(&log).unwrap();
    fs::write(&log, b"partial").unwrap();
    publish(&t, 2, POLICY, CLINICAL);
    other(&t, json!({"op":"inventory"}), 1);

    // A failed audit must not undo the account-wide fence or permit unaudited delivery.
    publish(&t, 1, POLICY, CLINICAL);
    t.short(&["inventory"], "", 1);
    fs::write(&log, previous).unwrap();
    t.assert_audited_denial(&["inventory"]);
    t.assert_audited_denial(&["describe", "ADSL"]);
    assert_eq!(t.counts(), (1, 1));
}

#[test]
fn central_release_fences_every_workspace_and_disallows_fallback() {
    let t = setup();
    t.short(&["initialize", "0", "1", "ADSL"], "", 0);
    publish(
        &t,
        2,
        &POLICY.replace("refresh=true", "refresh=false"),
        CLINICAL,
    );
    other(&t, json!({"op":"inventory"}), 0);
    publish(&t, 1, POLICY, CLINICAL);
    t.short(&["describe", "ADSL"], "", 3);
    publish(&t, 2, POLICY, CLINICAL);
    t.short(&["inventory"], "", 3);
    publish(&t, 3, POLICY, CLINICAL);
    t.short(&["describe", "ADSL"], "", 3);
    t.short(&["initialize", "1", "3", "ADSL"], "", 0);
    fs::remove_file(t.0.path().join("clinical.toml")).unwrap();
    t.short(&["describe", "ADSL"], "", 3);
    publish(&t, 4, POLICY, CLINICAL);
    fs::write(t.0.path().join("clinical.toml"), "epoch=5").unwrap();
    t.short(&["inventory"], "", 3);
    t.config("managed=true");
    t.policy(100, GRANTS);
    t.short(&["inventory"], "", 3);
    t.config("register=true");
    t.short(&["discover"], "", 3);
}

#[test]
fn locked_rules_unknown_grants_and_invalid_selectors_fail_closed() {
    let t = setup();
    for policy in [
        POLICY.replace("overridable=[\"ADSL.SAFFL\"]", "overridable=[]"),
        POLICY.replace("refresh=true", "rows=true"),
        POLICY.replace("ADAE.AEDECOD", "ADAE.*"),
        POLICY.replace("tabulation=", "analysis="),
        POLICY.replace("analysis=[", "\"..\"=["),
        POLICY.replace("standard_fields=true", "standard_fields=true\nexpires=1"),
    ] {
        publish(&t, 1, &policy, CLINICAL);
        t.short(&["inventory"], "", 3);
    }
    publish(&t, 1, POLICY, &format!("{CLINICAL}\ncompute=['SAFFL']"));
    t.short(&["inventory"], "", 3);
}

#[test]
fn detects_xpt_version_and_respects_format_limits() {
    for (version, format) in [("v5", "xpt_v5"), ("v8", "xpt_v8")] {
        let t = setup();
        let directory = t.workspace().join("collections/tabulation");
        fs::create_dir(&directory).unwrap();
        fs::copy(
            fixture(&format!("synthetic-sas/ta.{version}.xpt")),
            directory.join("ta.xpt"),
        )
        .unwrap();
        fs::copy(
            fixture("synthetic-sas/dm.sas7bdat"),
            directory.join("DM.SAS7BDAT"),
        )
        .unwrap();
        t.short(&["initialize", "0", "1", "TA", "DM"], "", 0);
        assert_eq!(
            t.short(&["discover"], "", 0)["datasets"],
            json!(["DM", "TA"])
        );
        publish(
            &t,
            2,
            &POLICY.replace(&format!("\"{format}\","), ""),
            CLINICAL,
        );
        t.short(&["initialize", "1", "2", "TA"], "", 3);
        t.short(&["initialize", "1", "2", "DM"], "", 0);
    }
}

#[test]
fn refresh_never_silently_binds_unknown_fields_or_changes_permissions() {
    let t = setup();
    let path = t.collection().join("ADAE.json");
    let mut src: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    src["columns"][2]["name"] = json!("CUSTOM_TERM");
    fs::write(&path, src.to_string()).unwrap();
    t.short(&["refresh", "0", "1", "ADAE"], "", 3);
    t.short(&["initialize", "0", "1", "ADAE"], "", 0);
    t.short(&["explain", "ADAE", "CUSTOM_TERM"], "", 3);
    let before = t.short(&["lookup", "treatment_emergent_flag"], "", 0);
    src["rows"][0][1] = json!("N");
    fs::write(&path, src.to_string()).unwrap();
    t.short(&["refresh", "1", "1", "ADAE"], "", 0);
    assert_eq!(
        before,
        t.short(&["lookup", "treatment_emergent_flag"], "", 0)
    );
    src["columns"][2]["name"] = json!("AEDECOD");
    fs::write(&path, src.to_string()).unwrap();
    t.short(&["refresh", "2", "1", "ADAE"], "", 3);
    t.short(&["initialize", "2", "1", "ADAE"], "", 3);
    publish(
        &t,
        2,
        &POLICY.replace("refresh=true", "refresh=false"),
        CLINICAL,
    );
    t.short(&["initialize", "2", "2", "ADAE"], "", 0);
    t.short(&["refresh", "3", "2", "ADAE"], "", 3);
}

#[test]
fn a_company_convention_requires_separate_visibility_and_release() {
    let t = setup();
    let path = t.collection().join("ADAE.json");
    let mut src: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    src["columns"][1]["name"] = json!("SAFETYFL");
    fs::write(&path, src.to_string()).unwrap();
    let catalog = r#"
[defaults."ADAE.SAFETYFL".convention]
role="safety_population_flag"
source="Company guide"
version="2"
"#;
    publish(&t, 1, POLICY, catalog);
    t.short(&["initialize", "0", "1", "ADAE"], "", 0);
    t.short(&["explain", "ADAE", "SAFETYFL"], "", 3);
    let metadata = format!("extra=['ADAE.SAFETYFL']\n{POLICY}");
    publish(&t, 2, &metadata, catalog);
    t.short(&["initialize", "1", "2", "ADAE"], "", 0);
    t.short(&["explain", "ADAE", "SAFETYFL"], "", 0);
    assert_eq!(
        t.short(&["lookup", "safety_population_flag"], "", 0)["facts"],
        json!([])
    );
    publish(
        &t,
        3,
        &metadata.replace("release=[", "release=['ADAE.SAFETYFL',"),
        catalog,
    );
    t.short(&["initialize", "2", "3", "ADAE"], "", 0);
    let answer = t.short(&["lookup", "safety_population_flag"], "", 0);
    let fact = &answer["facts"][0];
    assert_eq!(fact["role"]["source"], "Company guide");
    assert_eq!(
        fact["missing_evidence"],
        json!(["approved_code_definition"])
    );
    t.short(&["query", "ADAE", "SAFETYFL", "\"Y\"", "SAFETYFL"], "", 3);
}
