use super::*;
use serde_json::json;

pub(in crate::gateway::v2) struct Checkpoint(Head);
impl Anchor for Checkpoint {
    fn advance(&mut self, prev: &Head, next: &Head) -> Result<()> {
        if &self.0 != prev || next.revision != prev.revision + 1 {
            return Err(Failure::Stale);
        }
        self.0 = next.clone();
        Ok(())
    }
}
pub(in crate::gateway::v2) fn setup() -> (tempfile::TempDir, Checkpoint, Ticket) {
    let ticket = Ticket {
        submission: "A".into(),
        caller: "one".into(),
        conversation: "C".into(),
        recipient: "live".into(),
        until: 100,
        audience: "the-team".into(),
        family: "study".into(),
        cut: "one".into(),
        authority: "policy".into(),
        snapshot: "snapshot".into(),
        request: "hash".into(),
    };
    (
        tempfile::tempdir().unwrap(),
        Checkpoint(Head::genesis("team")),
        ticket,
    )
}
pub(in crate::gateway::v2) fn open(root: &tempfile::TempDir, a: &Checkpoint) -> Ledger {
    Ledger::open(root.path(), "team", &a.0).unwrap()
}
fn review(head: &Head, stage: Stage) -> Approval {
    Approval {
        authorization: format!("decision-{}", head.revision),
        reviewer: "another".into(),
        reason: "synthetic test".into(),
        stage,
        submission: "A".into(),
        head: head.clone(),
        expires: 10,
        approve: true,
    }
}
fn release() -> Release {
    Release {
        wire: String::from_utf8(BYTES.to_vec()).unwrap(),
        recipe: None,
        level: Level::High,
        review: true,
    }
}
const BYTES: &[u8] = b"{\"synthetic\":\"approved\"}\n";

#[test]
fn recover_reservations_never_reissue_a_spent_approval_or_answer() {
    let (d, mut a, t) = setup();
    let mut l = open(&d, &a);
    let proof = json!({"plan":"p","roles":["x"]});
    assert!(matches!(
        l.reserve(&mut a, &t, &proof, None, 1),
        Ok(Start::Compute)
    ));
    l.finish(&mut a, Outcome::HoldCompute, 3, DENIED, 1)
        .unwrap();
    l.connected(&mut a).unwrap();
    let yes = review(&a.0, Stage::Compute);
    assert!(matches!(
        l.reserve(&mut a, &t, &proof, Some(&yes), 2),
        Ok(Start::ResumeCompute)
    ));
    assert!(l.history.spent.contains(&yes.authorization));
    drop(l); // crash just before the scan
    let mut l = open(&d, &a);
    assert!(l.history.pending.is_some());
    assert!(l.execution(2).is_err());
    assert!(
        l.finish(&mut a, Outcome::HoldCompute, 3, DENIED, 2)
            .is_err()
    );
    l.recover(&mut a).unwrap();
    assert_eq!(l.head().revision, 5);
    assert!(l.history.spent.contains(&yes.authorization));
    assert!(l.reserve(&mut a, &t, &proof, Some(&yes), 2).is_err());
    assert_eq!(
        l.reserve(&mut a, &t, &proof, None, 2).err(),
        Some(Failure::Duplicate)
    );
    l.deny(&mut a, t.clone(), "duplicate", 3, DENIED).unwrap();
    let mut retry = t.clone();
    retry.submission = "B".into();
    l.reserve(&mut a, &retry, &proof, None, 2).unwrap();
    l.execution(2).unwrap().authorize(&proof, false).unwrap();
    assert!(l.execution(2).is_err());
    let mut body = release();
    body.review = false;
    l.finish(&mut a, Outcome::Delivered(body), 0, BYTES, 2)
        .unwrap();
    drop(l); // output lost after commit
    let mut l = open(&d, &a);
    assert_eq!(
        l.reserve(&mut a, &retry, &proof, None, 3).err(),
        Some(Failure::Duplicate)
    );
    assert_eq!(l.head().revision, 9);
}

#[test]
fn held_delivery_pins_the_entire_decision_and_is_spent_only_at_commit() {
    let (d, mut a, t) = setup();
    let mut l = open(&d, &a);
    let proof = json!({"normalized":"ALT"});
    l.reserve(&mut a, &t, &proof, None, 1).unwrap();
    assert!(
        l.finish(&mut a, Outcome::Delivered(release()), 0, BYTES, 2)
            .is_err()
    );
    l.execution(2).unwrap().authorize(&proof, false).unwrap();
    assert!(
        l.finish(&mut a, Outcome::HoldDelivery(release()), 3, BYTES, 2)
            .is_err()
    );
    l.finish(&mut a, Outcome::HoldDelivery(release()), 3, DENIED, 2)
        .unwrap();
    l.connected(&mut a).unwrap();
    let yes = review(&a.0, Stage::Deliver);
    for bad in [
        Approval {
            reviewer: t.caller.clone(),
            ..yes.clone()
        },
        Approval {
            reason: " ".into(),
            ..yes.clone()
        },
        Approval {
            stage: Stage::Compute,
            ..yes.clone()
        },
        Approval {
            expires: 2,
            ..yes.clone()
        },
        Approval {
            approve: false,
            ..yes.clone()
        },
        Approval {
            head: Head::genesis("team"),
            ..yes.clone()
        },
    ] {
        assert!(!l.approval_matches(&t, &proof, &bad, 2));
    }
    for altered in [
        Ticket {
            caller: "other".into(),
            ..t.clone()
        },
        Ticket {
            audience: "other".into(),
            ..t.clone()
        },
        Ticket {
            authority: "next".into(),
            ..t.clone()
        },
        Ticket {
            cut: "next".into(),
            ..t.clone()
        },
        Ticket {
            request: "another".into(),
            ..t.clone()
        },
        Ticket {
            snapshot: "changed".into(),
            ..t.clone()
        },
    ] {
        assert!(!l.approval_matches(&altered, &proof, &yes, 2));
    }
    assert!(!l.approval_matches(&t, &json!({"normalized":"ZX"}), &yes, 2));
    let Ok(Start::ResumeDelivery(candidate)) = l.reserve(&mut a, &t, &proof, Some(&yes), 2) else {
        panic!("continuation")
    };
    let candidate = *candidate;
    assert!(!l.history.spent.contains(&yes.authorization));
    assert!(
        l.finish(&mut a, Outcome::Delivered(candidate.clone()), 0, b"{}", 3)
            .is_err()
    );
    for bad in [
        b"{ \"synthetic\":\"approved\"}\n".as_slice(),
        b"{\"synthetic\":\"other\",\"synthetic\":\"approved\"}\n",
        &BYTES[..BYTES.len() - 1],
    ] {
        assert!(
            l.finish(&mut a, Outcome::Delivered(candidate.clone()), 0, bad, 3)
                .is_err()
        );
    }
    l.finish(&mut a, Outcome::Delivered(candidate), 0, BYTES, 3)
        .unwrap();
    assert!(l.history.spent.contains(&yes.authorization));
    drop(l);
    let mut l = open(&d, &a);
    assert!(l.history.spent.contains(&yes.authorization));
    assert!(l.reserve(&mut a, &t, &proof, Some(&yes), 3).is_err());
}

#[test]
fn a_second_principal_and_a_refusal_advance_the_same_history() {
    let (d, mut a, t) = setup();
    let mut l = open(&d, &a);
    let proof = json!(null);
    l.reserve(&mut a, &t, &proof, None, 1).unwrap();
    l.finish(&mut a, Outcome::HoldCompute, 3, DENIED, 1)
        .unwrap();
    l.connected(&mut a).unwrap();
    let yes = review(&a.0, Stage::Compute);
    let earlier = a.0.clone();
    let other = Ticket {
        caller: "two".into(),
        conversation: "other".into(),
        submission: "B".into(),
        cut: "newer".into(),
        ..t.clone()
    };
    assert_eq!(
        l.reserve(&mut a, &other, &proof, None, 2).err(),
        Some(Failure::Stale)
    );
    l.deny(&mut a, other, "changed_cut", 3, DENIED).unwrap();
    assert!(l.reserve(&mut a, &t, &proof, Some(&yes), 2).is_err());
    drop(l);
    assert_eq!(
        Ledger::open(d.path(), "team", &earlier).err(),
        Some(Failure::Stale)
    );
    assert_eq!(
        Ledger::open(d.path(), "another", &a.0).err(),
        Some(Failure::Stale)
    );
    let mut l = open(&d, &a);
    let alias = Ticket {
        caller: "two".into(),
        conversation: "fresh".into(),
        submission: "C".into(),
        ..t
    };
    l.reserve(&mut a, &alias, &proof, None, 3).unwrap();
    assert_eq!(l.head().revision, 6);
}

#[test]
fn stale_database_and_failed_checkpoint_cannot_advance() {
    let (d, mut a, t) = setup();
    let mut l = open(&d, &a);
    l.deny(&mut a, t.clone(), "invalid", 3, DENIED).unwrap();
    drop(l);
    let db = d.path().join("audience.sqlite3");
    let old = d.path().join("old-copy");
    std::fs::copy(&db, &old).unwrap();
    let mut l = open(&d, &a);
    l.deny(&mut a, t.clone(), "duplicate", 3, DENIED).unwrap();
    drop(l);
    std::fs::copy(&old, &db).unwrap();
    assert_eq!(
        Ledger::open(d.path(), "team", &a.0).err(),
        Some(Failure::Stale)
    );
    let mut wrong = Checkpoint(Head::genesis("team"));
    let (other, good, t) = setup();
    let mut l = open(&other, &good);
    wrong.0.revision = 3;
    assert_eq!(
        l.deny(&mut wrong, t.clone(), "invalid", 3, DENIED).err(),
        Some(Failure::Stale)
    );
    assert_eq!(
        l.deny(&mut a, t, "retry", 3, DENIED).err(),
        Some(Failure::Unavailable)
    );
    drop(l);
    assert_eq!(
        Ledger::open(other.path(), "team", &good.0).err(),
        Some(Failure::Stale)
    );
}

#[test]
fn competing_writer_cannot_enter_until_handoff_and_must_reconcile_checkpoint() {
    let (d, mut a, t) = setup();
    let mut first = open(&d, &a);
    let (tx, rx) = std::sync::mpsc::channel();
    let path = d.path().to_path_buf();
    let expected = a.0.clone();
    let worker = std::thread::spawn(move || {
        tx.send(()).unwrap();
        Ledger::open(&path, "team", &expected).err()
    });
    rx.recv().unwrap();
    first.deny(&mut a, t, "denied", 3, DENIED).unwrap();
    assert!(!worker.is_finished());
    drop(first);
    assert_eq!(worker.join().unwrap(), Some(Failure::Stale));
}

#[test]
fn negative_review_is_terminal_even_after_restart() {
    for decline in [true, false] {
        let (d, mut a, t) = setup();
        let mut l = open(&d, &a);
        let proof = json!({"plan":"same"});
        l.reserve(&mut a, &t, &proof, None, 1).unwrap();
        l.finish(&mut a, Outcome::HoldCompute, 3, DENIED, 1)
            .unwrap();
        l.connected(&mut a).unwrap();
        let yes = review(&a.0, Stage::Compute);
        let bad = Approval {
            approve: !decline,
            expires: if decline { 10 } else { 2 },
            ..yes.clone()
        };
        assert_eq!(
            l.reserve(&mut a, &t, &proof, Some(&bad), 2).err(),
            Some(Failure::ReviewClosed)
        );
        drop(l);
        let mut l = open(&d, &a);
        assert!(l.reserve(&mut a, &t, &proof, Some(&yes), 2).is_err());
        assert!(l.execution(2).is_err());
        assert!(l.deny(&mut a, t.clone(), "error", 3, BYTES).is_err());
    }
}

#[test]
fn failed_reference_checkpoint_blocks_even_in_process_access() {
    let (dir, mut anchor, t) = setup();
    let mut ledger = open(&dir, &anchor);
    ledger
        .reserve(&mut anchor, &t, &Value::Null, None, 1)
        .unwrap();
    ledger
        .execution(2)
        .unwrap()
        .authorize(&Value::Null, false)
        .unwrap();
    let mut candidate = release();
    candidate.review = false;
    candidate.recipe = Some(Recipe {
        version: 4,
        key: hash(b"token"),
        owner: t.owner().unwrap(),
        source: "ADLB".into(),
        parent: None,
        step: Step {
            columns: vec!["X".into()],
            predicates: vec![],
            order: vec!["X".into()],
            distinct: false,
        },
        floor: Level::Minimal,
        expires: 10,
    });
    let mut stale = Checkpoint(Head::genesis("team"));
    assert_eq!(
        ledger.finish(&mut stale, Outcome::Delivered(candidate), 0, BYTES, 2),
        Err(Failure::Stale)
    );
    assert_eq!(
        ledger.lineage("token", &t, 3).err(),
        Some(Failure::Unavailable)
    );
    drop(ledger);
    assert_eq!(
        Ledger::open(dir.path(), "team", &anchor.0).err(),
        Some(Failure::Stale)
    );
}

#[test]
fn enrollment_precedes_denials_and_a_bad_first_claim_cannot_own_a_conversation() {
    let (root, mut a, t) = setup();
    let mut l = open(&root, &a);
    l.enroll(&mut a, t.cohort().unwrap(), "trusted".into(), Value::Null)
        .unwrap();
    let mut bad = t.clone();
    bad.submission = "bad".into();
    bad.caller = "impostor".into();
    bad.cut = "stale".into();
    l.deny(&mut a, bad.clone(), "stale", 3, DENIED).unwrap();
    drop(l);
    let mut l = open(&root, &a);
    assert!(l.enrolled("trusted"));
    assert!(!l.enrolled("another"));
    assert_eq!(l.check_ticket(&bad), Err(Failure::Duplicate));
    bad.submission = "new-claim".into();
    assert_eq!(l.check_ticket(&bad), Err(Failure::Stale));
    l.check_ticket(&t).unwrap();
    l.deny_review(&mut a, t, "denied", (3, DENIED), true, None)
        .unwrap();
    bad.cut = "one".into();
    assert_eq!(l.check_ticket(&bad), Err(Failure::Stale));
}

#[test]
fn v2_never_loads_a_v1_root_or_linked_recipe_even_below_a_valid_child() {
    let (dir, checkpoint, t) = setup();
    let mut l = open(&dir, &checkpoint);
    let make = |key: &str, version, parent| Recipe {
        key: hash(key.as_bytes()),
        version,
        parent,
        source: "ADLB".into(),
        floor: Level::Minimal,
        owner: t.owner().unwrap(),
        expires: 100,
        step: Step {
            columns: vec!["PARAMCD".into()],
            predicates: vec![],
            distinct: false,
            order: vec!["PARAMCD".into()],
        },
    };
    let key = hash(b"parent");
    let child = make("child", 4, Some(key.clone()));
    l.history.handles.insert(child.key.clone(), child);
    for version in [1, 3, 99, 4] {
        l.history
            .handles
            .insert(key.clone(), make("parent", version, None));
        for name in ["parent", "child"] {
            assert_eq!(l.lineage(name, &t, 2).is_ok(), version == 4);
        }
    }
}
