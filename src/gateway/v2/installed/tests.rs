//! Private worker contracts with invented assignments and temporary files.
use super::*;
use serde_json::Value;
use std::{fs, io::Write, os::unix::fs::OpenOptionsExt};
use uuid::Uuid;

fn assigned(root: &Path) -> Dispatch {
    let (binding, assurance) = super::super::tests::native::lab_assignment();
    let deployment = Deployment {
        uid: Uid::effective().as_raw(),
        working_bytes: 128 << 20,
        root: root.into(),
        enrollment: "unit".into(),
        inventory: hash(b"rowdalf-v2/empty-synthetic-inventory"),
        catalog_digest: Some(hash(b"catalog")),
        config: hash(b"config"),
        organization: hash(b"organization"),
        clinical: hash(b"clinical"),
        fixture: "adlb.json".into(),
        content: hash(b"synthetic"),
        binding,
        assurance,
        expires: u64::MAX,
        assessment: Some(Assessment {
            protocol: hash(b"protocol"),
            confirmation: hash(b"confirmation"),
            attempt: Uuid::new_v4().to_string(),
            recipient: Uuid::new_v4().to_string(),
        }),
    };
    Dispatch {
        deployment,
        head: Head::genesis("unit"),
        operation: Operation::Enroll,
        ticket: None,
        request: None,
        review: None,
        interrupt: false,
        #[cfg(target_os = "macos")]
        allocation_abort: false,
    }
}

#[test]
fn supervised_assignment_binds_attempt_recipient_and_mode() {
    let (dir, _, mut ticket) = ledger::tests::setup();
    let mut call = assigned(dir.path());
    assert_eq!(call.check_assessment(true), Ok(()));
    assert_eq!(call.check_assessment(false), Err(Failure::Denied));
    let a = call.deployment.assessment.as_ref().unwrap();
    ticket.conversation = a.attempt.clone();
    ticket.recipient = a.recipient.clone();
    call.ticket = Some(ticket.clone());
    call.request = Some("synthetic".into());
    assert_eq!(call.check_assessment(true), Err(Failure::Denied));
    call.operation = Operation::Submit;
    assert_eq!(call.check_assessment(true), Ok(()));
    for modify in [
        |c: &mut Dispatch| c.ticket.as_mut().unwrap().conversation = Uuid::new_v4().to_string(),
        |c: &mut Dispatch| c.ticket.as_mut().unwrap().recipient = Uuid::new_v4().to_string(),
        |c: &mut Dispatch| {
            let a = c.deployment.assessment.as_mut().unwrap();
            a.recipient.clone_from(&a.attempt);
            c.ticket.as_mut().unwrap().recipient.clone_from(&a.attempt);
        },
        |c: &mut Dispatch| c.operation = Operation::ExerciseAdverseEvents,
        |c: &mut Dispatch| c.request = None,
        |c: &mut Dispatch| c.ticket = None,
        |c: &mut Dispatch| c.interrupt = true,
        |c: &mut Dispatch| c.deployment.assurance.review_available = true,
        |c: &mut Dispatch| c.deployment.binding.dataset = "ADAE".into(),
        |c: &mut Dispatch| c.deployment.fixture = "other.json".into(),
        |c: &mut Dispatch| c.deployment.catalog_digest = None,
        |c: &mut Dispatch| c.deployment.assessment.as_mut().unwrap().protocol = "0".repeat(64),
        |c: &mut Dispatch| {
            c.deployment
                .assessment
                .as_mut()
                .unwrap()
                .confirmation
                .clear()
        },
    ] {
        let mut changed = assigned(dir.path());
        let session = changed.deployment.assessment.as_ref().unwrap();
        changed.ticket = Some(Ticket {
            conversation: session.attempt.clone(),
            recipient: session.recipient.clone(),
            ..ticket.clone()
        });
        changed.request = call.request.clone();
        changed.operation = Operation::Submit;
        assert_eq!(changed.check_assessment(true), Ok(()));
        modify(&mut changed);
        assert_eq!(changed.check_assessment(true), Err(Failure::Denied));
    }
    call.deployment.assessment = None;
    assert_eq!(call.check_assessment(true), Err(Failure::Denied));
    assert_eq!(call.check_assessment(false), Ok(()));
}

fn create_member(d: &Deployment) -> PathBuf {
    let uid = Principal::Uid(d.uid);
    let mut collection = d.root.clone();
    for part in [
        "workspaces",
        &d.binding.workspace,
        "collections",
        &d.binding.collection,
    ] {
        collection.push(part);
        private_dir(&collection, uid).ok().unwrap();
    }
    let create = |path: &Path, value: &[u8]| {
        fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(path)
            .unwrap()
            .write_all(value)
            .unwrap();
    };
    for name in ["config", "organization", "clinical"] {
        create(&d.root.join(format!("{name}.toml")), name.as_bytes());
    }
    let member = collection.join(&d.fixture);
    create(&member, b"synthetic");
    member
}

#[test]
fn configuration_and_source_bytes_must_still_match_at_handoff() {
    let dir = tempfile::tempdir().unwrap();
    let mut d = assigned(dir.path()).deployment;
    let uid = Principal::Uid(d.uid);
    let member = create_member(&d);
    assert_eq!(d.check(uid, 9), Ok(()));
    assert_eq!(d.check(uid, 8), Err(Failure::Limit));
    for file in [
        d.root.join("config.toml"),
        d.root.join("organization.toml"),
        d.root.join("clinical.toml"),
        member,
    ] {
        let bytes = fs::read(&file).unwrap();
        fs::write(&file, vec![b'x'; bytes.len()]).unwrap();
        assert_eq!(d.check(uid, 9), Err(Failure::Stale));
        fs::write(&file, bytes).unwrap();
    }
    assert_eq!(d.check(uid, 9), Ok(()));
    d.expires = 0;
    assert_eq!(d.check(uid, 9), Err(Failure::Stale));
}

#[test]
fn lost_suspension_acknowledgement_still_prevents_restart_after_restoration() {
    let dir = tempfile::tempdir().unwrap();
    let d = assigned(dir.path()).deployment;
    let uid = Principal::Uid(d.uid);
    let member = create_member(&d);
    let (mut worker, mut peer) = channel::disconnected_pair();
    worker.watch(dir.path()).unwrap();
    fence(&mut worker, d.check(uid, 9)).unwrap();
    assert!(!dir.path().join("suspended").exists());

    fs::write(&member, b"different").unwrap();
    assert!(fence(&mut worker, d.check(uid, 9)).is_err());
    drop(worker);
    let mut request = Vec::new();
    peer.read_to_end(&mut request).unwrap();
    let action = serde_json::from_slice::<Value>(&request).unwrap();
    assert_eq!(action["command"], json!({"action":"suspend"}));

    fs::write(&member, b"synthetic").unwrap();
    assert_eq!(d.check(uid, 9), Ok(()));
    let (mut restarted, _) = channel::disconnected_pair();
    assert_eq!(restarted.watch(dir.path()), Err(Failure::Unavailable));
}

#[test]
fn ordinary_audit_contains_digests_without_raw_request_or_response() {
    let (dir, _, mut t) = ledger::tests::setup();
    let d = assigned(dir.path()).deployment;
    let file = dir.path().join("audit.jsonl");
    let mut journal = Journal::open(&file).ok().unwrap();
    t.submission = "private-submission".into();
    t.conversation = "private-conversation".into();
    t.authority = "private-authority".into();
    let body = b"private-response";
    for status in [0, 3] {
        audit(&mut journal, Principal::Uid(d.uid), &d, &t, status, body).unwrap();
    }
    let log = fs::read_to_string(&file).unwrap();
    assert!(!log.contains("private-"));
    let rows: Vec<Value> = log
        .lines()
        .map(|s| serde_json::from_str(s).unwrap())
        .collect();
    assert_eq!(rows.len(), 2);
    for (entry, (decision, category)) in rows
        .iter()
        .zip([("allow", "authorized"), ("deny", "refused")])
    {
        // The ordinary journal must never acquire private diagnostics, even
        // when those diagnostics do not repeat any of the input markers.
        let id = Uuid::parse_str(entry["event_id"].as_str().unwrap()).unwrap();
        assert_eq!(id.get_version_num(), 4);
        let timestamp = entry["timestamp_ms"].as_u64().unwrap();
        assert_eq!(
            entry,
            &json!({
                "event_id":id.to_string(), "timestamp_ms":timestamp,
                "format":"rowdalf.audit.v1", "phase":"prepared", "uid":d.uid,
                "workspace":d.binding.workspace, "op":"protected_query",
                "scope":"protected_v2", "transform":"typed_query",
                "decision":decision, "response_category":category,
                "request_hash":hash(t.submission.as_bytes()),
                "session_hash":hash(t.conversation.as_bytes()),
                "dependency_hash":hash(t.authority.as_bytes()),
                "payload_sha256":hash(body), "dataset_hash":null,
                "source_version":null, "registration_version":null, "policy_version":null
            })
        );
    }
}
