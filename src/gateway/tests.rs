use super::Error;
#[cfg(unix)]
use super::process;
#[cfg(unix)]
use super::source::Policy;
#[cfg(unix)]
use nix::unistd::Uid;
use serde_json::{Value, json};
#[cfg(unix)]
use std::io::Write;
use std::{fs, path::Path};
use tempfile::tempdir;

#[cfg(unix)]
mod metadata;

#[cfg(all(unix, not(feature = "private-qualification")))]
mod compatibility;

#[cfg(unix)]
fn request(root: &Path, command: Value) -> (u8, Value) {
    let input = json!({"version":1,"command":command}).to_string();
    let mut stdout = Vec::new();
    let status = process(
        root,
        super::Principal::Uid(Uid::effective().as_raw()),
        Some("trial"),
        super::Interface::Admin,
        input.as_bytes(),
        &mut stdout,
    )
    .ok()
    .unwrap();
    (status, serde_json::from_slice(&stdout).unwrap())
}

#[test]
#[cfg(unix)]
fn declared_configuration_is_separate_from_active_revisions() {
    let home = tempdir().unwrap();
    let root = home.path();
    let workspace = root.join("workspaces/trial");
    fs::create_dir_all(workspace.join("policies/demo")).unwrap();
    fs::write(
        root.join("config.toml"),
        format!(
            "[workspaces.trial]\nuid={}\nregister=true\npolicy=true\nreceipt=true",
            Uid::effective()
        ),
    )
    .unwrap();
    let source = root.join("trial.csv");
    fs::write(
        &source,
        "DOMAIN,ARMCD,ARM,UNCLASSIFIED\nTA,01,Design A,internal\n",
    )
    .unwrap();
    fs::write(
        workspace.join("workspace.toml"),
        format!(
            "[sources.\"demo/TA\"]\npath={:?}\nformat=\"csv\"\nprofile=\"sdtm_ta\"",
            source
        ),
    )
    .unwrap();
    let edit =
        |op, base| json!({"op":op,"dataset":"demo/TA","base":base,"reason":"Synthetic fixture"});
    assert_eq!(request(root, edit("register", 0)).0, 0);
    let current = || {
        let mut db = super::store::open(&root.join("state")).ok().unwrap();
        super::store::attach(&db, &workspace.join("state"))
            .ok()
            .unwrap();
        let tx = db.transaction().unwrap();
        super::store::current(&tx, "demo/TA").ok().unwrap().unwrap()
    };
    assert!(!current().policy.metadata.contains("UNCLASSIFIED"));
    fs::write(
        workspace.join("policies/demo/TA.toml"),
        "metadata=[]\ncompute=[\"ARMCD\"]\nexpose=[\"ARM\"]",
    )
    .unwrap();
    assert!(current().policy.expose.is_empty());
    assert_eq!(request(root, edit("activate_policy", 1)).0, 0);
    assert!(current().policy.expose.contains("ARM"));
    assert_eq!(request(root, edit("register", 2)).0, 0);
    let Policy {
        metadata,
        compute,
        expose,
        ..
    } = current().policy;
    assert!(metadata.is_empty() && compute.is_empty() && expose.is_empty());
}

#[test]
#[cfg(unix)]
fn aborted_activation_leaves_only_preparation_and_no_response_bytes() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("events.log");
    let mut journal = super::Journal::open(&path).ok().unwrap();
    let event = super::Event {
        event_id: "test-event".into(),
        uid: super::Principal::Uid(0),
        workspace: None,
        op: "register",
        request_hash: None,
        session_hash: None,
        evidence: Default::default(),
        decision: "allow",
        response_category: "acknowledged",
        scope: "administrative_metadata",
        transform: "none",
        payload_sha256: super::hash(b"approved\n"),
    };
    let mut output = Vec::new();
    assert!(
        journal
            .deliver(&event, b"approved\n", 0, &mut output, || Err(
                Error::Unavailable
            ))
            .is_err()
    );
    assert!(output.is_empty());
    let log = fs::read_to_string(path).unwrap();
    assert_eq!(log.lines().count(), 1);
    assert_eq!(
        serde_json::from_str::<Value>(&log).unwrap()["phase"],
        "prepared"
    );
}

#[test]
#[cfg(unix)]
fn reject_an_unrelated_nonempty_audit_destination() {
    let dir = tempdir().unwrap();
    let path = dir.path().join("study.log");
    let mut file = fs::File::create(&path).unwrap();
    writeln!(file, "prior unrelated content").unwrap();
    let mut journal = super::Journal::open(&path).ok().unwrap();
    let event = super::Event {
        event_id: "test-event".into(),
        uid: super::Principal::Uid(0),
        workspace: None,
        op: "activate_audit",
        request_hash: None,
        session_hash: None,
        evidence: Default::default(),
        decision: "pending",
        response_category: "pending",
        scope: "administrative_metadata",
        transform: "none",
        payload_sha256: String::new(),
    };
    assert!(journal.append(&event, "destination_check").is_err());
    assert_eq!(
        fs::read_to_string(path).unwrap(),
        "prior unrelated content\n"
    );
}

#[cfg(unix)]
#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct ReplayCase {
    handle: String,
    workspace: String,
    expected: Option<Vec<Vec<Value>>>,
}

#[test]
#[ignore = "Invoked in a separate process by the offline Sprint 4 CLI suite"]
#[cfg(unix)]
fn verify_persisted_query() {
    let case = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let uid = Uid::effective();
    let account = super::User::from_uid(uid).unwrap().unwrap();
    verify_replay_at(&account.dir.join(".rowdalf"), case);
}

#[cfg(unix)]
fn verify_replay_at(root: &Path, case: ReplayCase) {
    use super::query::{Cell, Scope, replay};
    let uid = Uid::effective();
    let cfg: super::Config = super::config_file(
        &root.join("config.toml"),
        super::Principal::Uid(uid.as_raw()),
    )
    .ok()
    .unwrap();
    assert!(super::component(&case.workspace));
    assert_eq!(
        cfg.workspaces[&case.workspace].uid,
        super::Principal::Uid(uid.as_raw())
    );
    let mut db = super::store::open(&root.join("state")).ok().unwrap();
    super::store::attach(
        &db,
        &root.join("workspaces").join(&case.workspace).join("state"),
    )
    .ok()
    .unwrap();
    let tx = db.transaction().unwrap();
    let scope = Scope {
        uid: super::Principal::Uid(uid.as_raw()),
        workspace: &case.workspace,
    };
    let mut rows = Vec::new();
    let result = replay(&tx, scope, &case.handle, |row| {
        rows.push(
            row.into_iter()
                .map(|cell| match cell {
                    Cell::Missing => Value::Null,
                    Cell::Integer(v) => json!(v),
                    Cell::Text(v) => json!(v),
                    Cell::Real(v) => json!(v),
                    Cell::Boolean(v) => json!(v),
                })
                .collect::<Vec<_>>(),
        );
    });
    if let Some(expected) = case.expected {
        assert!(result.is_ok() && rows == expected);
    } else {
        assert!(matches!(result, Err(Error::Denied)));
    }
}

#[test]
fn typed_projection_retains_unsigned_precision_and_nulls() {
    use super::{
        query::{Cell, Plan},
        source::Binding,
    };
    use arrow_array::{ArrayRef, BooleanArray, RecordBatch, UInt64Array};
    use parquet::arrow::ArrowWriter;
    use std::sync::Arc;
    let dir = tempdir().unwrap();
    let path = dir.path().join("precision.parquet");
    let batch = RecordBatch::try_from_iter([
        (
            "flag",
            Arc::new(BooleanArray::from(vec![Some(true), Some(false), None])) as ArrayRef,
        ),
        (
            "code",
            Arc::new(UInt64Array::from(vec![u64::MAX, u64::MAX - 1, 9])) as ArrayRef,
        ),
    ])
    .unwrap();
    let mut writer =
        ArrowWriter::try_new(fs::File::create(&path).unwrap(), batch.schema(), None).unwrap();
    writer.write(&batch).unwrap();
    writer.close().unwrap();
    let binding: Binding =
        serde_json::from_value(json!({"format":"parquet","path":path,"profile":"generic"}))
            .unwrap();
    let source = binding.inspect().ok().unwrap();
    let run = |column: &str, literal: Value, fields: &[&str]| {
        let plan: Plan = serde_json::from_value(
            json!({"equals":{"column":column,"value":literal},"columns":fields}),
        )
        .unwrap();
        let mut result = Vec::new();
        source
            .execute(&plan, |row| result.push(row))
            .map(|()| result)
    };
    assert_eq!(
        run("code", json!(u64::MAX), &["flag"]).ok(),
        Some(vec![vec![Cell::Boolean(true)]])
    );
    assert_eq!(
        run("flag", json!(false), &["code"]).ok(),
        Some(vec![vec![Cell::Integer(i128::from(u64::MAX - 1))]])
    );
    assert_eq!(
        run("code", json!(9), &["flag"]).ok(),
        Some(vec![vec![Cell::Missing]])
    );
    assert!(run("flag", json!(1), &["code"]).is_err());
    assert!(run("code", json!(9.5), &["flag"]).is_err());
}

fn factor_source(path: &Path, values: [i32; 4], ordered: bool) -> super::source::Source {
    use super::source::Binding;
    use rds2rust::{DataFrameData, FactorData, RObject, write_rds};

    let factor = RObject::Factor(Box::new(FactorData {
        values: values.to_vec(),
        levels: vec![Some("02".into()), None, Some("01".into())],
        ordered,
    }));
    let frame = RObject::DataFrame(Box::new(DataFrameData {
        columns: [
            ("code".into(), factor),
            ("keep".into(), RObject::Integer(vec![1, 1, 1, 1].into())),
        ]
        .into_iter()
        .collect(),
        row_names: ["1", "2", "3", "4"]
            .into_iter()
            .map(|name| Some(name.into()))
            .collect(),
    }));
    fs::write(path, write_rds(&frame).unwrap()).unwrap();
    let binding: Binding =
        serde_json::from_value(json!({"path":path,"format":"rds","profile":"generic"})).unwrap();
    binding.inspect().ok().unwrap()
}

fn factor_query(
    source: &super::source::Source,
    column: &str,
    value: Value,
    projected: &str,
) -> super::Result<Vec<super::query::Cell>> {
    let plan = serde_json::from_value(
        json!({"equals":{"column":column,"value":value},"columns":[projected]}),
    )
    .unwrap();
    let mut cells = Vec::new();
    source.execute(&plan, |row| cells.extend(row))?;
    Ok(cells)
}

#[test]
fn factor_queries_use_level_text_and_preserve_missing_slots() {
    use super::query::Cell;

    let dir = tempdir().unwrap();
    for ordered in [false, true] {
        let source = factor_source(
            &dir.path().join("factor.rds"),
            [3, rds2rust::RObject::NA_INTEGER, 2, 1],
            ordered,
        );
        let run = |column, value| factor_query(&source, column, value, "code");
        assert_eq!(
            run("keep", json!(1)).ok(),
            Some(vec![
                Cell::Text("01".into()),
                Cell::Missing,
                Cell::Missing,
                Cell::Text("02".into())
            ])
        );
        assert_eq!(
            run("code", json!("01")).ok(),
            Some(vec![Cell::Text("01".into())])
        );
        assert_eq!(run("code", json!("1")).ok(), Some(Vec::new()));
        assert!(matches!(run("code", json!(3)), Err(Error::Denied)));
    }
}

#[test]
fn factor_queries_reject_invalid_predicate_and_projection_indices() {
    let dir = tempdir().unwrap();
    for invalid in [0, -1, 4] {
        let source = factor_source(&dir.path().join("factor.rds"), [3, 1, 2, invalid], false);
        assert!(
            matches!(
                factor_query(&source, "code", json!("01"), "keep"),
                Err(Error::Denied)
            ),
            "predicate accepted index {invalid}"
        );
        assert!(
            matches!(
                factor_query(&source, "keep", json!(1), "code"),
                Err(Error::Denied)
            ),
            "projection accepted index {invalid}"
        );
    }
}

#[cfg(unix)]
fn staged_row_fixture(
    root: &Path,
    session_owner: super::Principal,
) -> (std::path::PathBuf, String) {
    use super::store;
    use rusqlite::params;
    let ws = root.join("workspaces/trial");
    fs::create_dir_all(ws.join("policies")).unwrap();
    let uid = Uid::effective().as_raw();
    fs::write(
        root.join("config.toml"),
        format!("[workspaces.trial]\nuid={uid}\nregister=true\npolicy=true"),
    )
    .unwrap();
    let source = root.join("ta.csv");
    fs::write(&source, "DOMAIN,ARMCD,ARM\nTA,01,Design A\n").unwrap();
    fs::write(
        ws.join("workspace.toml"),
        format!("[sources.TA]\npath={source:?}\nformat='csv'\nprofile='sdtm_ta'"),
    )
    .unwrap();
    fs::write(ws.join("policies/TA.toml"),"visible=true\nmetadata=[]\ncompute=['ARMCD','ARM']\nexpose=['ARMCD','ARM']\nexpose_cardinality=true\nstage_rows=true\naudit_decision=true").unwrap();
    for (op, base) in [("register", 0), ("activate_policy", 1)] {
        assert_eq!(
            request(
                root,
                json!({"op":op,"base":base,"dataset":"TA","reason":"synthetic"})
            )
            .0,
            0
        );
    }
    let state = ws.join("state");
    let db = store::open(&root.join("state")).ok().unwrap();
    store::attach(&db, &state).ok().unwrap();
    let id = uuid::Uuid::new_v4().to_string();
    let file = uuid::Uuid::new_v4().to_string();
    let query = json!({"dataset":"TA","equals":{"column":"ARMCD","value":"01"},"columns":["ARM"],"output":"rows","mode":"async","async_session":"test"});
    let bytes = br#"[["Design A"]]"#;
    fs::create_dir(state.join("results")).unwrap();
    fs::write(state.join("results").join(&file), bytes).unwrap();
    db.execute(
        "INSERT INTO ws.sessions VALUES('s',?,'trial',unixepoch()+1800,0)",
        [session_owner],
    )
    .unwrap();
    db.execute("INSERT INTO ws.tasks(id,session,revision,query,state,worker,file,checksum) VALUES(?,'s',2,?,'complete','',?,?)",
        params![super::hash(id.as_bytes()),query.to_string(),file,super::hash(bytes)]).unwrap();
    (source, id)
}

#[test]
#[cfg(unix)]
fn retrieving_completed_rows_rechecks_version_without_executing_the_query() {
    use super::{Interface, source::SCANS};
    let home = tempdir().unwrap();
    let root = home.path();
    let uid = Uid::effective().as_raw();
    let (source, id) = staged_row_fixture(root, super::Principal::Uid(uid));
    let raw = json!({"version":1,"command":{"op":"expose","task_id":id}}).to_string();
    let scans = SCANS.get();
    for _ in 0..2 {
        let mut out = Vec::new();
        assert_eq!(
            process(
                root,
                super::Principal::Uid(uid),
                Some("trial"),
                Interface::Data,
                raw.as_bytes(),
                &mut out
            )
            .ok(),
            Some(0)
        );
        assert_eq!(
            serde_json::from_slice::<Value>(&out).unwrap()["result"]["rows"],
            json!([["Design A"]])
        );
    }
    fs::write(source, "DOMAIN,ARMCD,ARM\nTA,01,Changed\n").unwrap();
    assert_eq!(
        process(
            root,
            super::Principal::Uid(uid),
            Some("trial"),
            Interface::Data,
            raw.as_bytes(),
            &mut Vec::new()
        )
        .ok(),
        Some(3)
    );
    assert_eq!(SCANS.get(), scans);
}

#[test]
#[cfg(unix)]
fn full_sids_scope_grants_sessions_handles_and_audit() {
    use super::{Config, Context, Event, Evidence, Journal, Principal, query, store, tasks};
    let a = "S-1-5-21-111-222-333-1001";
    let b = "S-1-5-21-111-222-334-1001";
    let owner = Principal::Sid(a.parse().unwrap());
    let foreign = Principal::Sid(b.parse().unwrap());
    let legacy = Principal::Uid(1001);
    for invalid in ["S-1-5-01", "1001", "S-1-5-4294967296", "S-2-5-21"] {
        assert!(invalid.parse::<super::principal::sid::Sid>().is_err());
    }
    assert!(toml::from_str::<Config>(&format!("[workspaces.trial]\nuid=1001\nsid='{a}'")).is_err());
    let cfg: Config = toml::from_str(&format!("[workspaces.trial]\nsid='{a}'")).unwrap();
    assert_eq!(cfg.workspaces["trial"].uid, owner);
    let home = tempdir().unwrap();
    let root = home.path();
    let (_, id) = staged_row_fixture(root, owner);
    let workspace = root.join("workspaces/trial");
    let mut db = store::open(&root.join("state")).ok().unwrap();
    store::attach(&db, &workspace.join("state")).ok().unwrap();
    let tx = db.transaction().unwrap();
    let path = root.join("audit/events.jsonl");
    let mut event = Event {
        event_id: "sid-event".into(),
        uid: owner,
        workspace: Some("trial"),
        op: "expose",
        request_hash: None,
        session_hash: None,
        decision: "allow",
        response_category: "rows",
        scope: "test",
        transform: "none",
        payload_sha256: super::hash(b"synthetic"),
        evidence: Evidence::default(),
    };
    let scope = query::Scope {
        uid: owner,
        workspace: "trial",
    };
    let design = serde_json::from_value(
        json!({"dataset":"TA","equals":{"column":"ARMCD","value":"01"},
        "columns":["ARM"],"output":"reference","mode":"sync"}),
    )
    .unwrap();
    let handle = query::Candidate::prepare(&tx, scope, &design)
        .ok()
        .unwrap()
        .save(&tx, scope, Some("s"), &mut event)
        .ok()
        .unwrap();
    event.evidence.dataset_hash = Some(super::hash(b"TA"));
    event
        .evidence
        .record_version(&store::current(&tx, "TA").ok().unwrap().unwrap());
    let mut journal = Journal::open(&path).ok().unwrap();
    journal.append(&event, "completed").ok().unwrap();
    drop(journal);
    for (principal, name, allowed) in [
        (owner, "trial", true),
        (foreign, "trial", false),
        (legacy, "trial", false),
        (owner, "other", false),
    ] {
        let ctx = Context {
            root,
            workspace: workspace.clone(),
            cfg: &cfg,
            grant: Some(&cfg.workspaces["trial"]),
            uid: principal,
        };
        event.workspace = Some(name);
        assert_eq!(
            query::check_handle(
                &tx,
                query::Scope {
                    uid: principal,
                    workspace: name
                },
                &handle
            )
            .is_ok(),
            allowed
        );
        let result = tasks::collect(&ctx, &tx, &mut event, &id);
        if allowed {
            assert!(matches!(result, Ok(super::Approved::Exposure { .. })));
        } else {
            assert!(matches!(result, Err(Error::Denied)));
        }
        assert_eq!(
            super::audit::read(&tx, &path, &ctx, &mut event, "sid-event").is_ok(),
            allowed
        );
    }
    assert!(!owner.matches_event(&json!({"uid":1001,"sid":a})));
    let (kind, length): (String, usize) = tx
        .query_row(
            "SELECT typeof(uid), length(uid) FROM ws.sessions WHERE id='s'",
            [],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )
        .unwrap();
    assert_eq!((kind.as_str(), length), ("blob", 28));
}

#[cfg(unix)]
mod managed;

#[cfg(any(target_os = "linux", target_os = "macos"))]
pub(super) mod query_inputs;
