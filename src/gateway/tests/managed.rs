use super::super::{Interface, Principal, process, readable, reply};
use nix::unistd::Uid;
use serde_json::{Value, json};
use std::{
    fs,
    path::{Path, PathBuf},
};
use tempfile::TempDir;

const PROPOSAL: &str = r#"version=1
workspace="trial"
template="clinical-v1"
[[sources]]
collection="analysis"
datasets=["ADSL","ADAE"]
"#;
const GRANTS: &str = r#"
[limits]
bytes=1000000
rows=1000
keys=2000
millis=10000
[datasets.ADSL]
format="rds"
collection="analysis"
fields={SAFFL="string",USUBJID="string"}
compute=["SAFFL"]
suggest=["SAFFL","USUBJID"]
refresh=true
[datasets.ADAE]
format="dataset_json"
collection="analysis"
fields={TRTEMFL="string",AEDECOD="string",USUBJID="string"}
suggest=["TRTEMFL","AEDECOD","USUBJID"]
compute=["TRTEMFL","AEDECOD"]
refresh=true
[planned.ADLB]
fields={PARAMCD="string"}
source="spec"
version="3"
[[links]]
source="spec"
version="3"
scope="study"
from="ADAE"
to="ADSL"
keys=["USUBJID"]
cardinality="many_to_one"
"#;

const DOMAIN: &str = r#"
[datasets.ADSL.domains.SAFFL]
id="safety"
source="spec"
version="4"
terms=[{code="01",meaning="Yes"},{code="n",meaning="No"}]
[datasets.ADSL.facts.SAFFL]
source="spec"
version="4"
scope="period_1"
roles=["safety_population_flag"]
domain_version="4"
label="Safety population"
order=["01","n"]
groups={"01"="included",n="excluded"}
reference="n"
"#;

struct Trial(TempDir);
fn fixture(name: &str) -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("tests/fixtures")
        .join(name)
}

impl Trial {
    fn new() -> Self {
        let s = Self(tempfile::tempdir().unwrap());
        fs::create_dir_all(s.collection()).unwrap();
        s.config("managed=true");
        s.policy(1, GRANTS);
        s.copy("synthetic-rds/adsl-Y.rds", "ADSL.rds");
        s.copy("synthetic-json/adae.json", "ADAE.json");
        s
    }
    fn workspace(&self) -> PathBuf {
        self.0.path().join("workspaces/trial")
    }
    fn collection(&self) -> PathBuf {
        self.workspace().join("collections/analysis")
    }
    fn copy(&self, from: &str, to: &str) {
        let p = self.collection().join(to);
        fs::write(p, fs::read(fixture(from)).unwrap()).unwrap()
    }
    fn review_mode(&self) {
        fs::copy(
            self.workspace().join("assignment.toml"),
            self.workspace().join("candidate.toml"),
        )
        .unwrap();
        self.config("managed=true\nreview=true");
    }
    fn config(&self, mode: &str) {
        fs::write(
            self.0.path().join("config.toml"),
            format!("[workspaces.trial]\nuid={}\n{mode}", Uid::effective()),
        )
        .unwrap()
    }
    fn policy(&self, n: u64, body: &str) {
        fs::write(
            self.workspace().join("assignment.toml"),
            format!("workspace='trial'\ntemplate='clinical-v1'\nepoch={n}\n{body}"),
        )
        .unwrap()
    }
    fn send(&self, mode: Interface, bytes: &[u8], expected: u8) -> Value {
        let mut out = Vec::new();
        let status = process(
            self.0.path(),
            Principal::Uid(Uid::effective().as_raw()),
            Some("trial"),
            mode,
            bytes,
            &mut out,
        )
        .unwrap_or_else(|e| {
            assert!(out.is_empty());
            let (body, status, _) = reply(Err(e));
            out = body;
            status
        });
        assert_eq!(status, expected, "{}", String::from_utf8_lossy(&out));
        for marker in ["PRIVATE_", "/collections/", "assignment.toml", "trial.rds"] {
            assert!(!String::from_utf8_lossy(&out).contains(marker));
        }
        let v: Value = serde_json::from_slice(&out).unwrap();
        if expected == 3 {
            assert_eq!(v, json!({"version":1,"error":"denied"}))
        }
        v["result"].clone()
    }
    fn admin(&self, cmd: Value, status: u8) -> Value {
        self.send(
            Interface::Admin,
            json!({"version":1,"command":cmd}).to_string().as_bytes(),
            status,
        )
    }
    fn call(&self, cmd: Value, status: u8) -> Value {
        self.send(
            Interface::Data,
            json!({"version":1,"command":cmd}).to_string().as_bytes(),
            status,
        )
    }
    fn short(&self, args: &[&str], text: &str, status: u8) -> Value {
        let argv = args.iter().map(|s| s.into()).collect::<Vec<_>>();
        let input = readable::request(&argv, text.as_bytes()).unwrap_or_default();
        self.send(Interface::Data, &input, status)
    }
    fn apply(&self, base: u64, epoch: u64, project: &str, status: u8) -> Value {
        self.call(
            json!({"op":"apply","base":base,"epoch":epoch,"project":project}),
            status,
        )
    }
    fn activate(&self) {
        assert_eq!(self.apply(0, 1, PROPOSAL, 0)["revision"], 1)
    }
    fn assert_audited_denial(&self, args: &[&str]) {
        let log = self.0.path().join("audit/events.jsonl");
        let before = fs::read_to_string(&log).unwrap();
        self.short(args, "", 3);
        let after = fs::read_to_string(&log).unwrap();
        let entries: Vec<Value> = after
            .strip_prefix(&before)
            .unwrap()
            .lines()
            .map(|line| serde_json::from_str(line).unwrap())
            .collect();
        assert_eq!(entries.len(), 2);
        assert_eq!(entries[0]["phase"], "prepared");
        assert_eq!(entries[1]["phase"], "completed");
        assert_eq!(entries[0]["event_id"], entries[1]["event_id"]);
        for entry in entries {
            assert_eq!(entry["uid"], Uid::effective().as_raw());
            assert_eq!(entry["workspace"], "trial");
            assert_eq!(entry["op"], args[0]);
            assert_eq!(entry["decision"], "deny");
            assert_eq!(entry["response_category"], "denied");
        }
    }
    fn counts(&self) -> (u64, u64) {
        rusqlite::Connection::open(self.workspace().join("state/registry.sqlite3"))
            .unwrap()
            .query_row(
                "SELECT (SELECT COUNT(*) FROM history),(SELECT COUNT(*) FROM activations)",
                [],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .unwrap()
    }
}

#[test]
fn atomic_setup_and_no_implicit_grants() {
    let s = Trial::new();
    let inventory = s.short(&["inventory"], "", 0);
    assert_eq!(inventory, s.call(json!({"op":"inventory"}), 0));
    assert_eq!(
        inventory["sources"],
        json!([{"collection":"analysis","datasets":["ADAE","ADSL"]}])
    );
    for key in [
        "policy=true",
        "register=true",
        "path='/tmp/PRIVATE_MEMBER'",
        "metadata=['USUBJID']",
    ] {
        s.apply(0, 1, &format!("{PROPOSAL}{key}"), 2);
    }
    for project in [
        PROPOSAL.replace("trial", "elsewhere"),
        PROPOSAL.replace("ADSL", "ADAE"),
        PROPOSAL.replace("ADSL", "EXTRA"),
        PROPOSAL.replace("analysis", "../analysis"),
    ] {
        s.apply(0, 1, &project, 3);
    }
    s.admin(
        json!({"op":"register","dataset":"ADSL","base":0,"reason":"x"}),
        3,
    );
    s.admin(json!({"op":"review","dataset":"ADSL"}), 3);
    s.call(json!({"op":"review","dataset":"ADSL"}), 2);
    s.copy("synthetic-rds/adsl-renamed.rds", "ADSL.rds");
    s.apply(0, 1, PROPOSAL, 3);
    assert_eq!(s.counts(), (0, 0));
    s.copy("synthetic-rds/adsl-Y.rds", "ADSL.rds");
    s.activate();
    assert_eq!(s.short(&["apply", "1", "1"], PROPOSAL, 0)["revision"], 1);
    s.apply(0, 1, PROPOSAL, 3);
    assert_eq!(s.counts(), (2, 1));
    s.call(json!({"op":"open_async_session"}), 3);
    s.call(json!({"op":"query","dataset":"ADSL","equals":{"column":"SAFFL","value":"Y"},"columns":["SAFFL"],"output":"rows"}),3);
    s.short(&["query", "ADSL", "SAFFL", "\"Y\"", "USUBJID"], "", 3);
    s.config("register=true\npolicy=true");
    s.short(&["discover"], "", 3);
    s.config("managed=true\npolicy=true");
    s.short(&["inventory"], "", 3);
}

#[test]
fn redirects_and_ambiguous_bindings_fail_closed() {
    let s = Trial::new();
    s.activate();
    let dir = s.collection();
    s.copy("synthetic-json/adae.json", "adsl.json");
    s.apply(1, 1, PROPOSAL, 3);
    assert_eq!(s.short(&["discover"], "", 0)["datasets"], json!(["ADAE"]));
    assert!(
        s.short(&["explain", "ADAE", "USUBJID"], "", 0)["fact"]
            .clone()
            .get("links")
            .is_none()
    );
    fs::remove_file(dir.join("adsl.json")).unwrap();
    fs::rename(dir.join("ADSL.rds"), dir.join("other.rds")).unwrap();
    std::os::unix::fs::symlink("other.rds", dir.join("ADSL.rds")).unwrap();
    s.apply(1, 1, PROPOSAL, 3);
    fs::remove_file(dir.join("ADSL.rds")).unwrap();
    fs::hard_link(dir.join("other.rds"), dir.join("ADSL.rds")).unwrap();
    s.apply(1, 1, PROPOSAL, 3);
    assert_eq!(s.counts(), (2, 1));
}

#[test]
fn search_and_dependencies_use_only_released_facts() {
    let s = Trial::new();
    s.activate();
    let role = "safety_population_flag";
    let matches = s.short(&["lookup", role], "", 0);
    assert_eq!(matches, s.call(json!({"op":"lookup","role":role}), 0));
    let flag = s.short(&["explain", "ADSL", "SAFFL"], "", 0)["fact"].clone();
    assert_eq!(matches["facts"], json!([flag]));
    assert_eq!(flag["role"]["status"], "suggested");
    assert!(flag.get("domain").is_none());
    assert_eq!(
        s.short(&["explain", "ADSL", "USUBJID"], "", 0)["fact"].clone()["links"][0]["to"],
        "ADSL"
    );
    assert_eq!(
        s.short(&["explain", "ADLB", "PARAMCD"], "", 0)["fact"].clone()["status"],
        "planned"
    );
    s.short(&["describe", "ADLB"], "", 3);
    s.short(&["explain", "ADAE", "AESEQ"], "", 3);
    s.short(&["explain", "ADAE", "ABSENT"], "", 3);
    let policy = format!("{GRANTS}{DOMAIN}")
        .replace("SAFFL=\"string\",USUBJID=\"string\"", "SAFFL=\"string\"")
        .replace("\"SAFFL\",\"USUBJID\"", "\"SAFFL\"");
    s.policy(2, &policy);
    s.apply(1, 2, PROPOSAL, 0);
    assert!(
        s.short(&["explain", "ADAE", "USUBJID"], "", 0)["fact"]
            .clone()
            .get("links")
            .is_none()
    );
    let f = s.short(&["explain", "ADSL", "SAFFL"], "", 0)["fact"].clone();
    assert_eq!(f["declared"]["order"], json!(["01", "n"]));
    assert_eq!(f["declared"]["reference"], "n");
    assert_eq!(f["declared"]["groups"]["01"], "included");
    assert_eq!(f["role"]["status"], "declared");
    s.policy(
        3,
        &policy
            .replace(
                "roles=[\"safety_population_flag\"]",
                "roles=['safety_population_flag','efficacy']",
            )
            .replace("order=[\"01\",\"n\"]", "order=['01']"),
    );
    s.apply(2, 3, PROPOSAL, 0);
    let f = s.short(&["explain", "ADSL", "SAFFL"], "", 0)["fact"].clone();
    assert_eq!(f["role"]["status"], "unresolved");
    assert!(f["declared"].get("order").is_none());
    assert_eq!(s.short(&["lookup", role], "", 0)["facts"], json!([]));
}

#[test]
fn private_review_is_exclusive_and_discards_partial_statistics() {
    let s = Trial::new();
    s.activate();
    let initial = s.short(&["lookup", "subject_identifier"], "", 0);
    s.review_mode();
    s.short(&["inventory"], "", 3);
    let review = || s.admin(json!({"op":"review","dataset":"ADAE"}), 0)["report"].clone();
    let r = review();
    assert_eq!(r["profile"]["fields"]["TRTEMFL"]["missing"], 1);
    assert_eq!(r["profile"]["fields"]["AEDECOD"]["distinct"], 1);
    s.config("managed=true");
    assert_eq!(s.short(&["lookup", "subject_identifier"], "", 0), initial);
    s.policy(2, &GRANTS.replace("rows=1000", "rows=1"));
    s.review_mode();
    s.policy(1, GRANTS);
    assert_eq!(review()["profile"], json!({"status":"incomplete"}));
    s.config("managed=true");
    assert_eq!(s.short(&["lookup", "subject_identifier"], "", 0), initial);
}

#[test]
fn all_native_formats_support_managed_activation() {
    for (path, id, ext, format, field) in [
        ("synthetic-rds/adsl-Y.rds", "ADSL", "rds", "rds", "SAFFL"),
        (
            "synthetic-sas/dm.sas7bdat",
            "DM",
            "sas7bdat",
            "sas7bdat",
            "ARMCD",
        ),
        ("synthetic-sas/dm.v5.xpt", "DM", "xpt", "xpt_v5", "ARMCD"),
        ("synthetic-sas/dm.v8.xpt", "DM", "xpt", "xpt_v8", "ARMCD"),
        (
            "synthetic-json/adae.json",
            "ADAE",
            "json",
            "dataset_json",
            "TRTEMFL",
        ),
    ] {
        let s = Trial::new();
        s.copy(path, &format!("{id}.{ext}"));
        s.policy(1,&format!("[limits]\nbytes=1000000\nrows=1000\nkeys=2000\nmillis=10000\n[datasets.{id}]\ncollection='analysis'\nformat='{format}'\nfields={{{field}='string'}}\ncompute=['{field}']"));
        s.apply(
            0,
            1,
            &PROPOSAL.replace("\"ADSL\",\"ADAE\"", &format!("'{id}'")),
            0,
        );
        assert_eq!(
            s.short(&["describe", id], "", 0)["fields"],
            json!([{"name":field,"data_type":"string"}])
        );
        s.short(&["query", id, field, "\"01\"", field], "", 0);
        s.review_mode();
        let r = s.admin(json!({"op":"review","dataset":id}), 0);
        assert_eq!(r["report"]["profile"]["status"], "complete", "{format}");
    }
}

fn paired(matched: bool) -> Vec<Value> {
    let s = Trial::new();
    let mut answers = vec![];
    let cut = |suffix: &str| {
        let mut data: Value =
            serde_json::from_slice(&fs::read(fixture("synthetic-json/adae.json")).unwrap())
                .unwrap();
        data["name"] = json!("ADSL");
        data["columns"][1]["name"] = json!("SAFFL");
        data["columns"][1]["label"] = json!("PRIVATE_FLAG");
        data["columns"][2]["name"] = json!("AESEV");
        data["rows"][0][1] = json!(if matched { "01" } else { "n" });
        data["rows"][0][2] = json!(if matched { "SEVERE" } else { "MILD" });
        data["rows"][1][0] = json!(format!("PRIVATE_{suffix}"));
        fs::write(s.collection().join("ADSL.json"), data.to_string()).unwrap();
    };
    fs::remove_file(s.collection().join("ADSL.rds")).unwrap();
    cut("A");
    let plain = GRANTS
        .replace("format=\"rds\"", "format='dataset_json'")
        .replace("SAFFL=\"string\"", "AESEV='string',SAFFL='string'");
    let plain = format!(
        "{plain}\n[datasets.ADSL.domains.AESEV]\nid='severity'\nsource='spec'\nversion='1'\nterms=[{{code='MILD',meaning='Mild'}},{{code='SEVERE',meaning='Severe'}}]\n"
    );
    let check = |status| {
        s.short(
            &["validate", "ADSL", "SAFFL", "\"01\"", "SAFFL"],
            "",
            status,
        )
    };
    let first = format!("{plain}{DOMAIN}");
    s.policy(1, &plain);
    s.activate();
    let v = check(0);
    assert_eq!(v["terminology"], "unverified");
    answers.extend([
        v,
        s.short(&["explain", "ADSL", "AESEV"], "", 0),
        s.short(&["describe", "ADSL"], "", 0),
    ]);
    s.policy(2, &first);
    s.apply(1, 2, PROPOSAL, 0);
    let v = check(0);
    assert_eq!(v["terminology"], "declared");
    answers.push(v);
    let handle = s.short(&["query", "ADSL", "SAFFL", "\"01\"", "SAFFL"], "", 0)["handle"].clone();
    let refine = || json!({"op":"query","result_ref":handle,"equals":{"column":"SAFFL","value":"01"},"columns":["SAFFL"]});
    s.call(refine(), 0);
    cut("B");
    check(3);
    s.call(refine(), 3);
    s.apply(2, 2, PROPOSAL, 0);
    s.call(refine(), 3);
    let v = check(0);
    assert_eq!(v["terminology"], "declared");
    answers.push(v);
    s.policy(3, &plain);
    s.apply(3, 3, PROPOSAL, 0);
    let v = check(0);
    assert_eq!(v["terminology"], "unverified");
    answers.push(v);
    let replacement = first.replace("\"01\"", "\"1\"").replace("\"4\"", "\"5\"");
    s.policy(4, &replacement);
    s.apply(4, 4, PROPOSAL, 0);
    let v = check(0);
    assert_eq!(v["terminology"], "absent_from_version");
    assert_eq!(v["compute"], "permitted");
    answers.push(v);
    let restricted = replacement.replace("compute=[\"SAFFL\"]", "compute=[]");
    s.policy(5, &restricted);
    s.apply(5, 5, &PROPOSAL.replace("ADSL", "UNKNOWN"), 3);
    check(3);
    s.policy(4, &replacement);
    check(3);
    s.policy(5, &restricted);
    s.apply(5, 5, PROPOSAL, 0);
    let v = check(0);
    assert_eq!(v["compute"], "denied");
    assert_eq!(v["terminology"], "absent_from_version");
    answers.push(v);
    s.short(&["query", "ADSL", "SAFFL", "\"01\"", "SAFFL"], "", 3);
    s.policy(
        6,
        &plain
            .replace("SAFFL='string',", "")
            .replace("compute=[\"SAFFL\"]", "compute=[]")
            .replace("\"SAFFL\",", ""),
    );
    s.apply(6, 6, PROPOSAL, 0);
    check(3);
    answers.push(s.short(&["lookup", "safety_population_flag"], "", 0));
    s.policy(7, &first);
    s.apply(7, 7, PROPOSAL, 0);
    s.call(refine(), 3);
    answers.push(check(0));
    answers
}

#[test]
fn eight_transitions_and_recovery_are_independent_of_observations() {
    assert_eq!(paired(false), paired(true));
}

#[test]
fn simultaneous_proposals_have_one_winner() {
    let s = Trial::new();
    s.short(&["inventory"], "", 0);
    std::thread::scope(|scope| {
        let attempt = || {
            let input =
                json!({"version":1,"command":{"op":"apply","base":0,"epoch":1,"project":PROPOSAL}})
                    .to_string();
            process(
                s.0.path(),
                Principal::Uid(Uid::effective().as_raw()),
                Some("trial"),
                Interface::Data,
                input.as_bytes(),
                &mut Vec::new(),
            )
            .ok()
            .unwrap()
        };
        let a = scope.spawn(attempt);
        let b = scope.spawn(attempt);
        let mut statuses = [a.join().unwrap(), b.join().unwrap()];
        statuses.sort();
        assert_eq!(statuses, [0, 3]);
    });
    assert_eq!(s.counts(), (2, 1));
}

#[test]
fn v1_subject_compute_is_reference_only_even_after_refinement() {
    let s = Trial::new();
    let mut parent = json!({"op":"query","dataset":"ADSL",
        "equals":{"column":"USUBJID","value":"PRIVATE_TARGET"},"columns":["SAFFL"]});
    s.activate();
    s.call(parent.clone(), 3);
    let grant = GRANTS.replace(r#"compute=["SAFFL"]"#, r#"compute=["SAFFL","USUBJID"]"#);
    s.policy(2, &grant);
    s.apply(1, 2, PROPOSAL, 0);

    let reference = |request| {
        let result = s.call(request, 0);
        let handle = result["handle"].as_str().unwrap();
        uuid::Uuid::parse_str(handle).unwrap();
        assert_eq!(result, json!({"kind":"handle","handle":handle}));
        handle.to_owned()
    };
    let handle = reference(parent.clone());
    parent["output"] = json!("rows");
    s.call(parent, 3);
    let mut child = json!({"op":"query","result_ref":handle,
        "equals":{"column":"SAFFL","value":"Y"},"columns":["SAFFL"]});
    let child_handle = reference(child.clone());
    child["output"] = json!("rows");
    s.call(child.clone(), 3);
    child["output"] = json!("reference");
    // Relabelling a v1 refinement must never select a different policy.
    let relabelled = json!({"version":2,"command":child}).to_string();
    s.send(Interface::Data, relabelled.as_bytes(), 2);

    // Storage versions 1 (root) and 3 (linked) both belong to protocol v1.
    // A known child recipe must not hide a foreign version in its ancestry.
    let mut grandchild = child.clone();
    grandchild["result_ref"] = json!(child_handle);
    reference(grandchild.clone());
    let db = rusqlite::Connection::open(s.workspace().join("state/registry.sqlite3")).unwrap();
    let set_root_version = |version: i64| {
        let key = super::super::hash(handle.as_bytes());
        assert_eq!(
            db.execute(
                "UPDATE handles SET recipe_version=? WHERE key=?",
                rusqlite::params![version, key],
            )
            .unwrap(),
            1
        );
    };
    for foreign in [4, 99] {
        set_root_version(foreign);
        s.call(child.clone(), 3);
        s.call(grandchild.clone(), 3);
    }
    set_root_version(1);
    reference(grandchild);
    s.policy(3, GRANTS);
    s.apply(2, 3, PROPOSAL, 0);
    s.call(child, 3);
}

#[test]
fn rollback_denial_is_audited_after_failed_activation() {
    let s = Trial::new();
    s.activate();
    s.policy(2, GRANTS);
    s.apply(0, 2, PROPOSAL, 3); // Stale base, but the newer authority is durable.
    s.policy(1, GRANTS);
    s.assert_audited_denial(&["describe", "ADSL"]);
    s.assert_audited_denial(&["inventory"]);
    assert_eq!(s.counts(), (2, 1));
}

#[test]
fn interrupted_audit_and_schema_changes_do_not_publish_partial_state() {
    let s = Trial::new();
    s.short(&["inventory"], "", 0);
    let log = s.0.path().join("audit/events.jsonl");
    let previous = fs::read(&log).unwrap();
    fs::write(&log, b"partial").unwrap();
    s.apply(0, 1, PROPOSAL, 1);
    assert_eq!(s.counts(), (0, 0));
    fs::write(&log, previous).unwrap();
    s.activate();
    let path = s.collection().join("ADAE.json");
    fs::write(
        &path,
        fs::read_to_string(&path)
            .unwrap()
            .replace("Analysis Flag", "Analysis Flag changed"),
    )
    .unwrap();
    s.apply(1, 1, PROPOSAL, 3);
    s.short(&["describe", "ADAE"], "", 3);
    s.short(&["describe", "ADSL"], "", 0);
    s.policy(2, GRANTS);
    s.apply(1, 2, PROPOSAL, 0);
    assert_eq!(s.counts(), (4, 2));
}

#[test]
fn corrections_require_a_new_domain_version_even_after_withdrawal() {
    let s = Trial::new();
    let first = format!("{GRANTS}{DOMAIN}");
    s.policy(1, &first);
    s.activate();
    s.policy(2, GRANTS);
    s.apply(1, 2, PROPOSAL, 0);
    let correction = first.replace("Yes", "Revised");
    s.policy(3, &correction);
    s.review_mode();
    assert_eq!(
        s.admin(json!({"op":"review","dataset":"ADSL"}), 0)["report"]["version_conflicts"],
        json!(["SAFFL"])
    );
    s.config("managed=true");
    s.apply(2, 3, PROPOSAL, 3);
    assert_eq!(s.counts(), (4, 2));
    s.policy(4, &correction.replace("\"4\"", "\"5\""));
    s.apply(2, 4, PROPOSAL, 0);
    assert_eq!(s.counts(), (6, 3));
}

#[test]
fn conflicting_visit_pairs_remain_private_and_companion_requires_both_grants() {
    let study = Trial::new();
    let path = study.collection().join("ADAE.json");
    let mut cut: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    cut["columns"][2]["name"] = json!("AVISIT");
    cut["columns"][3]["name"] = json!("AVISITN");
    cut["rows"][1][2] = cut["rows"][0][2].clone();
    let policy = GRANTS
        .replace("AEDECOD=\"string\"", "AVISIT='string',AVISITN='integer'")
        .replace("\"TRTEMFL\",\"AEDECOD\"", "'TRTEMFL','AVISIT','AVISITN'");
    study.policy(1, &policy);
    let mut results = vec![];
    for (base, conflict) in [(0, false), (1, true)] {
        cut["rows"][1][3] = json!(if conflict { 2 } else { 1 });
        cut["rows"][0][3] = json!(1);
        fs::write(&path, cut.to_string()).unwrap();
        study.apply(base, 1, PROPOSAL, 0);
        let answer = study.short(&["explain", "ADAE", "AVISIT"], "", 0);
        assert_eq!(answer["fact"]["candidate_companion"]["field"], "AVISITN");
        results.push(answer);
        study.review_mode();
        let private = study.admin(json!({"op":"review","dataset":"ADAE"}), 0);
        assert_eq!(
            private["report"]["profile"]["mappings"][0]["conflict"],
            conflict
        );
        study.config("managed=true");
    }
    assert_eq!(results[0], results[1]);
    study.policy(
        2,
        &policy
            .replace(",AVISITN='integer'", "")
            .replace(",'AVISITN'", ""),
    );
    study.apply(2, 2, PROPOSAL, 0);
    let reply = study.short(&["explain", "ADAE", "AVISIT"], "", 0);
    assert!(!reply.to_string().contains("AVISITN"));
}

#[test]
fn changing_authority_during_delivery_aborts_the_pending_activation() {
    use super::super::{Config, Context, Error, Event, config_file, managed::Guard, parse, store};
    let s = Trial::new();
    s.short(&["inventory"], "", 0);
    let uid = Principal::Uid(Uid::effective().as_raw());
    let root = s.0.path();
    let cfg: Config = config_file(&root.join("config.toml"), uid).ok().unwrap();
    let ctx = Context {
        root,
        workspace: s.workspace(),
        cfg: &cfg,
        grant: cfg.workspaces.get("trial"),
        uid,
    };
    let mut db = store::open(&root.join("state")).ok().unwrap();
    store::attach(&db, &s.workspace().join("state"))
        .ok()
        .unwrap();
    let mut guard = Guard::enter(&ctx, &mut db).ok().unwrap().unwrap();
    let tx = db.transaction().unwrap();
    let request = parse(
        json!({"version":1,"command":{"op":"apply","base":0,"epoch":1,"project":PROPOSAL}})
            .to_string()
            .as_bytes(),
        Interface::Data,
    )
    .ok()
    .unwrap();
    let mut event = Event {
        event_id: "interrupted".into(),
        uid,
        workspace: Some("trial"),
        op: "apply",
        request_hash: None,
        session_hash: None,
        evidence: Default::default(),
        scope: "study",
        transform: "none",
        response_category: "activation",
        decision: "allow",
        payload_sha256: String::new(),
    };
    guard
        .evaluate(
            &ctx,
            &tx,
            &request.command,
            &mut event,
            &root.join("audit/events.jsonl"),
        )
        .ok()
        .unwrap();
    s.policy(2, &GRANTS.replace("compute=[\"SAFFL\"]", "compute=[]"));
    assert!(matches!(guard.finish(&ctx, &tx), Err(Error::Denied)));
    drop(tx);
    assert_eq!(s.counts(), (0, 0));
    s.apply(0, 2, PROPOSAL, 0);
    s.short(&["query", "ADSL", "SAFFL", "\"Y\"", "SAFFL"], "", 3);
}

mod organization;
