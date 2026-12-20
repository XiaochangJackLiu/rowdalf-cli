//! Check the data interface in a disposable workspace, independent of the user's home.
use super::request;
use crate::gateway::{Interface, Principal, process, source::SCANS};
use nix::unistd::Uid;
use serde_json::{Value, json};
use std::{fs, path::Path};
use tempfile::TempDir;

struct Study(TempDir);

impl Study {
    fn new() -> Self {
        let root = tempfile::tempdir().unwrap();
        fs::create_dir_all(root.path().join("workspaces/trial/policies")).unwrap();
        Self(root)
    }

    fn admin(&self, op: &str, base: u32, expected: u8) {
        let root = self.0.path();
        let set_grants = |admin| {
            fs::write(
                root.join("config.toml"),
                format!(
                    "[workspaces.trial]\nuid={}\nregister={admin}\npolicy={admin}\n",
                    Uid::effective()
                ),
            )
            .unwrap();
        };
        set_grants(true);
        let cmd = json!({"op":op,"dataset":"DATA","base":base,"reason":"fixture"});
        let status = request(root, cmd).0;
        set_grants(false);
        assert_eq!(status, expected, "{op}");
    }

    fn configure(&self, source: &Path, profile: &str, declarations: &str, policy: &str) {
        let ws = self.0.path().join("workspaces/trial");
        let path = serde_json::to_string(source).unwrap();
        fs::write(
            ws.join("workspace.toml"),
            format!(
                "[sources.DATA]\npath={path}\nformat='csv'\nprofile='{profile}'\n{declarations}"
            ),
        )
        .unwrap();
        fs::write(ws.join("policies/DATA.toml"), policy).unwrap();
        self.admin("register", 0, 0);
        self.admin("activate_policy", 1, 0);
    }

    fn call(&self, cmd: Value, expected: u8) -> Value {
        let input = json!({"version":1,"command":cmd}).to_string();
        let mut out = Vec::new();
        let status = process(
            self.0.path(),
            Principal::Uid(Uid::effective().as_raw()),
            Some("trial"),
            Interface::Data,
            input.as_bytes(),
            &mut out,
        )
        .ok()
        .unwrap();
        assert_eq!(status, expected, "unexpected status for {}", cmd["op"]);
        let body: Value = serde_json::from_slice(&out).unwrap();
        if expected == 3 {
            assert_eq!(body, json!({"version":1,"error":"denied"}));
        }
        body
    }

    fn describe(&self) -> Value {
        let before = SCANS.get();
        let response = self.call(json!({"op":"describe","dataset":"DATA"}), 0);
        assert_eq!(SCANS.get(), before, "describe executed a query");
        response["result"].clone()
    }

    fn check_filter(&self, field: &str, project: &str, expect_handle: bool) {
        let mut query = json!({
            "op":"query", "dataset":"DATA",
            "equals":{"column":field,"value":"Y"}, "columns":[project]
        });
        if expect_handle {
            let result = self.call(query.clone(), 0);
            let handle = result["result"]["handle"].as_str().unwrap();
            assert!(!handle.is_empty());
            assert_eq!(
                result,
                json!({"version":1,"result":{"kind":"handle","handle":handle}})
            );
            self.call(
                json!({"op":"expose","handle":handle,"columns":[project]}),
                3,
            );
        } else {
            self.call(query.clone(), 3);
        }
        query["output"] = json!("rows");
        self.call(query, 3);
    }
}

#[test]
fn ongoing_study_distinguishes_declared_terms_from_observations() {
    let check = |flag: &str, declared: bool, disclose: bool, compute: &[&str]| {
        let study = Study::new();
        let source = study.0.path().join("adae.csv");
        fs::write(
            &source,
            format!("USUBJID,TRTEMFL,AEDECOD\nPRIVATE_ID,{flag},PRIVATE_TERM\n"),
        )
        .unwrap();
        let dictionary = if declared {
            r#"
[sources.DATA.codelists.TRTEMFL]
source="Study protocol"
id="FLAGS"
version="1"
terms=[{code="Y",meaning="Treatment-emergent"}]
"#
        } else {
            ""
        };
        let mut policy = format!(
            r#"
visible=true
metadata=["TRTEMFL","AEDECOD"]
compute={}
expose=[]
[attributes]
TRTEMFL=["codelist_availability","label_availability","provenance"]
"#,
            serde_json::to_string(compute).unwrap()
        );
        if disclose {
            policy.push_str("[codelists]\nTRTEMFL='1'\n");
        }
        study.configure(&source, "generic", dictionary, &policy);
        let description = study.describe();
        let mut field = json!({
            "name":"TRTEMFL","data_type":"string","provenance":"csv",
            "label_availability":"not_present",
            "codelist_availability":if declared {"present"} else {"not_present"}
        });
        if disclose {
            field["codelist"] = json!({"source":"Study protocol","id":"FLAGS","version":"1",
                "terms":[{"code":"Y","meaning":"Treatment-emergent"}]});
        }
        assert_eq!(
            description,
            json!({"kind":"description","fields":[
                field, {"name":"AEDECOD","data_type":"string"}
            ]})
        );
        study.check_filter("TRTEMFL", "AEDECOD", compute.len() == 2);
        description
    };
    for (declared, disclose) in [(false, false), (true, false), (true, true)] {
        let both = &["TRTEMFL", "AEDECOD"];
        let visible = check("Y", declared, disclose, both);
        assert_eq!(visible, check("N", declared, disclose, both));
        for grant in [&["TRTEMFL"], &["AEDECOD"]] {
            assert_eq!(visible, check("Y", declared, disclose, grant));
        }
    }
}

#[test]
fn ongoing_study_requires_review_after_a_new_cut() {
    let study = Study::new();
    let source = study.0.path().join("adsl.csv");
    fs::write(&source, "USUBJID,SAFFL\nPRIVATE_ID,Y\n").unwrap();
    study.configure(
        &source,
        "generic",
        "",
        "visible=true\nmetadata=['SAFFL']\ncompute=['SAFFL']\nexpose=[]",
    );
    let before = study.describe();
    let query = json!({
        "op":"query","dataset":"DATA","equals":{"column":"SAFFL","value":"Y"},
        "columns":["SAFFL"]
    });
    let mut refine = query.clone();
    refine.as_object_mut().unwrap().remove("dataset");
    refine["result_ref"] = study.call(query, 0)["result"]["handle"].clone();
    study.call(refine.clone(), 0);

    // The header is unchanged. The registered content fingerprint is stale.
    fs::write(&source, "USUBJID,SAFFL\nPRIVATE_ID,N\n").unwrap();
    let describe = json!({"op":"describe","dataset":"DATA"});
    study.call(describe.clone(), 3);
    study.check_filter("SAFFL", "SAFFL", false);
    study.admin("activate_policy", 2, 3);
    study.admin("register", 2, 0);
    study.call(describe, 3);
    study.admin("activate_policy", 3, 0);
    assert_eq!(before, study.describe());
    study.check_filter("SAFFL", "SAFFL", true);
    study.call(refine, 3);

    // A renamed field needs its own review. A stale policy cannot grant it.
    fs::write(&source, "USUBJID,NEWFL\nPRIVATE_ID,N\n").unwrap();
    study.call(json!({"op":"describe","dataset":"DATA"}), 3);
    study.admin("register", 4, 0);
    study.admin("activate_policy", 5, 3);
    study.call(json!({"op":"describe","dataset":"DATA"}), 3);
    fs::write(
        study.0.path().join("workspaces/trial/policies/DATA.toml"),
        "visible=true\nmetadata=['NEWFL']\ncompute=[]\nexpose=[]",
    )
    .unwrap();
    study.admin("activate_policy", 5, 0);
    assert_eq!(
        study.describe(),
        json!({
            "kind":"description","fields":[{"name":"NEWFL","data_type":"string"}]
        })
    );
    study.check_filter("NEWFL", "NEWFL", false);
}

#[test]
#[ignore = "Run with python3 tests/pharmaverse.py and pinned external archives"]
fn pharmaverse_csv() {
    #[derive(serde::Deserialize)]
    struct Case {
        name: String,
        columns: Vec<String>,
    }
    let dir = std::path::PathBuf::from(
        std::env::var_os("ROWDALF_PHARMAVERSE").expect("use tests/pharmaverse.py"),
    );
    let cases: Vec<Case> =
        serde_json::from_slice(&fs::read(dir.join("cases.json")).unwrap()).unwrap();
    assert_eq!(cases.len(), 89);
    for case in cases {
        let study = Study::new();
        let fields: Vec<_> = case
            .columns
            .iter()
            .filter(|name| !matches!(name.as_str(), "USUBJID" | "SUBJID"))
            .collect();
        let (predicate, project) = match case.name.as_str() {
            "ADAM_adae" => ("TRTEMFL", "AEDECOD"),
            "ADAM_adsl" => ("SAFFL", "TRT01A"),
            "SDTM_dm" => ("ARMCD", "RFXSTDTC"),
            "SDTM_ae" => ("AESEV", "AEDECOD"),
            _ => (fields[0].as_str(), fields[0].as_str()),
        };
        let compute = std::collections::BTreeSet::from([predicate, project]);
        assert!(
            compute
                .iter()
                .all(|c| case.columns.iter().any(|name| name == c))
        );
        let policy = format!(
            "visible=true\nmetadata={}\ncompute={}\nexpose=[]\n",
            serde_json::to_string(&fields).unwrap(),
            serde_json::to_string(&compute).unwrap()
        );
        let profile = if case.name == "SDTM_dm" {
            "sdtm_dm"
        } else {
            "generic"
        };
        study.configure(
            &dir.join(format!("{}.csv", case.name)),
            profile,
            "",
            &policy,
        );
        assert_eq!(
            study.call(json!({"op":"discover"}), 0),
            json!({"version":1,"result":{"kind":"discovery","datasets":["DATA"]}})
        );
        let expected: Vec<_> = fields
            .iter()
            .map(|name| json!({"name":name,"data_type":"string"}))
            .collect();
        assert_eq!(
            study.describe(),
            json!({"kind":"description","fields":expected})
        );
        let expect_handle = case.name != "SDTM_ts";
        study.check_filter(predicate, project, expect_handle);
        println!(
            "{}: metadata OK, {}",
            case.name,
            if expect_handle {
                "handle OK, rows denied"
            } else {
                "non-UTF-8 query denied"
            }
        );
    }
    fs::write(dir.join("completed"), b"ok").unwrap();
}
