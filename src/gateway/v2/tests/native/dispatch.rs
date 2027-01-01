use super::*;
use crate::gateway::hash;
use controller::{Invocation, Session};
use ledger::{Anchor, Approval, Head, Ledger, Ticket};
use policy::{Assurance, Finding};
use rules::{access, assurance, clean, definition, load};
use serde_json::Map;

struct Private {
    head: Head,
    replace_at: Option<(&'static str, PathBuf, usize)>,
    now: u64,
    confirm_at: Option<u64>,
    halt: Option<&'static str>,
    findings: Finding,
    audit: Vec<String>,
    payloads: Vec<(u8, Vec<u8>)>,
}

impl Default for Private {
    fn default() -> Self {
        Self {
            head: Head::genesis("one"),
            replace_at: None,
            now: 5,
            confirm_at: None,
            halt: None,
            findings: clean(),
            audit: vec![],
            payloads: vec![],
        }
    }
}

impl Anchor for Private {
    fn advance(&mut self, prior: &Head, next: &Head) -> Result<()> {
        if &self.head != prior || self.halt == Some("checkpoint") {
            return Err(Failure::Stale);
        }
        self.head = next.clone();
        Ok(())
    }
}
impl Session for Private {
    fn suspend(&mut self) -> Result<()> {
        self.halt = Some("suspended");
        Ok(())
    }
    fn now(&self) -> u64 {
        self.now
    }
    fn verify(&mut self, h: &Head, at: &str, _: Option<&[u8]>) -> Result<()> {
        if let Some((phase, path, bytes)) = &self.replace_at
            && *phase == at
        {
            std::fs::write(path, vec![b' '; *bytes]).unwrap();
        }
        if &self.head != h || self.halt == Some(at) {
            return Err(Failure::Stale);
        }
        if at == "confirm_hold"
            && let Some(now) = self.confirm_at
        {
            self.now = now;
        }
        Ok(())
    }
    fn row_monitor(&self) -> fn(usize) -> Result<()> {
        if self.halt == Some("interrupt") {
            |_| Err(Failure::Interrupted)
        } else if self.halt == Some("peak") {
            // Simulate a native decoder whose high-water mark reaches 64 MiB.
            |limit| {
                if limit < 64 << 20 {
                    return Err(Failure::Limit);
                }
                Ok(())
            }
        } else {
            |_| Ok(())
        }
    }
    fn result(&mut self, h: &Head, _: Option<policy::Summary>) -> Result<Finding> {
        assert_eq!(&self.head, h);
        Ok(self.findings)
    }
    fn audit(&mut self, _: &Ticket, _: u8, _: &[u8], decision: &str) -> Result<()> {
        if self.halt == Some("audit") {
            return Err(Failure::Unavailable);
        }
        self.audit.push(decision.to_string());
        Ok(())
    }
    fn handoff(&mut self, status: u8, bytes: &[u8]) -> Result<()> {
        if self.halt == Some("write") {
            return Err(Failure::Unavailable);
        }
        self.payloads.push((status, bytes.into()));
        Ok(())
    }
}

fn ticket(input: &[u8], member: &Source, id: &str) -> Ticket {
    Ticket {
        submission: id.into(),
        request: hash(input),
        caller: "synthetic-agent".into(),
        conversation: "first".into(),
        recipient: "private-channel".into(),
        until: 100,
        audience: "isolated-lab".into(),
        family: "synthetic-lab".into(),
        cut: "locked-input-1".into(),
        authority: "frozen-test-policy".into(),
        snapshot: member.content.clone(),
    }
}

struct Study {
    dir: tempfile::TempDir,
    policy: policy::Policy,
    access: crate::gateway::source::Policy,
    assurance: Assurance,
    member: Source,
    transport: Private,
}

impl Study {
    fn new(member: Source) -> Self {
        Self {
            dir: tempfile::tempdir().unwrap(),
            policy: load(definition()).unwrap(),
            access: access(),
            assurance: assurance(),
            member,
            transport: Private::default(),
        }
    }
    fn open(&self) -> Result<Ledger> {
        Ledger::open(self.dir.path(), "one", &self.transport.head)
    }
    fn submit(
        &mut self,
        input: &[u8],
        ticket: Ticket,
        approval: Option<Approval>,
    ) -> Result<(u8, Value)> {
        let mut log = self.open()?;
        let before = self.transport.payloads.len();
        Invocation {
            ticket,
            started: Instant::now(),
            expires: 100,
            approval,
            assurance: &self.assurance,
            source: &self.member,
            access: &self.access,
            policy: &self.policy,
            input,
        }
        .dispatch(&mut log, &mut self.transport)?;
        assert_eq!(self.transport.payloads.len(), before + 1);
        let (status, bytes) = self.transport.payloads.last().unwrap();
        assert_eq!(bytes.last(), Some(&b'\n'));
        if *status == 3 {
            assert_eq!(bytes, ledger::DENIED);
        }
        Ok((*status, serde_json::from_slice(bytes).unwrap()))
    }
    fn request(&mut self, request: &Value, id: &str) -> (u8, Value) {
        let input = serde_json::to_vec(request).unwrap();
        self.submit(&input, ticket(&input, &self.member, id), None)
            .unwrap()
    }
}

fn query(sql: &str) -> Value {
    json!({"version":2,"command":{"op":"query","sql":sql,"output":"values"}})
}

#[test]
fn native_row_monitor_receives_the_narrower_policy_ceiling() {
    for (ceiling, status) in [(64 << 20, 0), ((64 << 20) - 1, 3)] {
        let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
        study.policy.limits.working_bytes = ceiling;
        study.transport.halt = Some("peak");
        assert_eq!(study.request(&query(VISITS), "peak").0, status);
        assert_eq!(
            study.transport.audit.last().unwrap(),
            if status == 0 { "allow" } else { "failed" }
        );
        assert_eq!(study.open().unwrap().head().revision, 2);
    }
}

fn setup_case(study: &mut Study, case: &Value) {
    match case["context"].as_str().unwrap() {
        "assured_routine" => {}
        "protected_absence" => study.assurance.parameter_absence = false,
        "protected_support" | "no_support_assurance" => study.assurance.guaranteed_support = 0,
        "sentinel" => {
            study.assurance.profile = "sentinel".into();
            study.assurance.assertion = "protected-sentinel".into();
        }
        "possible_label_fault" | "possible_position_fault" => study.assurance.content = false,
        "possible_key_fault" => study.assurance.linkage = false,
        "history_unavailable" => study.assurance.prior_history = false,
        "private_after_reservation" => {
            if case["fault"] == "interrupt_after_first_row" {
                study.transport.halt = Some("interrupt");
            }
            if case["fixture"] == "unverified_label" {
                study.transport.findings.verified = false;
            }
        }
        _ => panic!("unhandled public case"),
    }
}

#[test]
fn independent_pilot_all_actions_use_actual_scan_and_committed_outcome() {
    let book = oracle(&["requests"]);
    let expected = oracle(&["expected", "--suite", "pilot"]);
    let mut observed = Map::new();
    let dir = tempfile::tempdir().unwrap();
    for (id, case) in book["cases"]
        .as_object()
        .unwrap()
        .iter()
        .filter(|(id, _)| id.starts_with("pilot."))
    {
        let path = dir.path().join("member.json");
        let fixture = case["fixture"].as_str().unwrap();
        let data = document("ADLB", &book["ADLB_columns"], &book["ADLB"][fixture]);
        std::fs::write(&path, data.to_string()).unwrap();
        let (member, _) = source(path, Format::DatasetJson, "ADLB");
        let mut study = Study::new(member);
        setup_case(&mut study, case);
        let before = SCANS.get();
        let (status, response) = study.request(&case["request"], id);
        let ran = SCANS.get() - before;
        let decision = study.transport.audit.last().unwrap().as_str();
        let (action, reply) = match (ran, status, decision) {
            (0, 3, _) => ("deny_before_scan", Value::Null),
            (1, 0, "allow") => ("values", response),
            (1, 3, "deny") => ("withhold_after_scan_started", Value::Null),
            (1, 3, "failed") => ("scan_failed", Value::Null),
            other => panic!("{id}: {other:?}"),
        };
        assert_eq!(study.open().unwrap().head().revision, 1 + ran as u64);
        observed.insert(id.clone(), json!({"action":action,"reply":reply}));
        assert_eq!(observed[id], expected[id], "{id}");
    }
    assert_eq!(observed.len(), 88);
    assert_eq!(Value::Object(observed), expected);
}

#[test]
fn reference_and_values_never_cross_protocols_or_discard_a_filter() {
    let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
    let cfg = definition().replace(
        "permitted_shapes = [\"discovery\", \"visits\"]",
        "permitted_shapes = [\"discovery\", \"visits\", \"reference\"]",
    ) + r#"
[query.scopes.handles]
dataset="ADLB"
visible=["PARAMCD","PARAM","AVISIT","AVISITN"]
selectable=["PARAMCD","PARAM","AVISIT","AVISITN"]
filterable=["PARAMCD","AVISITN"]
orderable=["PARAMCD","PARAM","AVISIT","AVISITN"]
input="dataset-or-reference"
output="reference"
distinct=false
compute=true
deliver=true
compute_floor=1
delivery_floor=1
compute_ceiling=1
delivery_ceiling=1
compute_review=false
delivery_review=false
"#;
    study.policy = load(&cfg).unwrap();
    let q = json!({"version":2,"command":{"op":"query","sql":VISITS}});
    let (status, parent) = study.request(&q, "one");
    assert_eq!(status, 0);
    let token = parent["result"]["result_ref"].as_str().unwrap();
    let mut child = json!({"version":2,"command":{"op":"query","sql":"SELECT AVISIT FROM RESULT_REF WHERE AVISITN=2","result_ref":token}});
    let (status, r) = study.request(&child, "two");
    assert_eq!(status, 0);
    let next = r["result"]["result_ref"].as_str().unwrap();
    assert_ne!(next, token);
    let input = serde_json::to_vec(&child).unwrap();
    let mut t = ticket(&input, &study.member, "three");
    let lineage = study.open().unwrap().lineage(next, &t, 6).unwrap();
    assert_eq!(lineage.steps.len(), 2);
    assert_eq!(lineage.steps[0].predicates[0].column, "PARAMCD");
    assert_eq!(lineage.steps[1].predicates[0].column, "AVISITN");
    t.caller = "visitor".into();
    assert!(study.open().unwrap().lineage(next, &t, 6).is_err());
    t.caller = "synthetic-agent".into();
    assert!(study.open().unwrap().lineage(next, &t, 100).is_err());
    let before = SCANS.get();
    child["command"]["result_ref"] = json!(next);
    assert_eq!(study.request(&child, "three").0, 3); // AVISITN was dropped
    child["command"]["sql"] = json!("SELECT DISTINCT AVISIT FROM RESULT_REF");
    child["command"]["output"] = json!("values");
    assert_eq!(study.request(&child, "four").0, 3);
    child["command"]["output"] = json!("reference");
    child["command"]["result_ref"] = json!("v1-token");
    assert_eq!(study.request(&child, "five").0, 3);
    child["command"]["result_ref"] = json!(token);
    study.access.compute.remove("PARAMCD");
    assert_eq!(study.request(&child, "six").0, 3);
    assert_eq!(SCANS.get(), before);
}

fn review(transport: &Private, stage: risk::Stage, id: &str) -> Approval {
    Approval {
        authorization: id.into(),
        reviewer: "independent".into(),
        reason: "synthetic authorization test".into(),
        stage,
        submission: "first".into(),
        head: transport.head.clone(),
        expires: 20,
        approve: true,
    }
}

#[test]
fn reviewed_computation_and_delivery_need_separate_live_permission() {
    let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
    let cfg = definition()
        .replace("compute_floor = 1", "compute_floor = 3")
        .replace("compute_review = false", "compute_review = true")
        .replace("delivery_review = false", "delivery_review = true");
    study.policy = load(&cfg).unwrap();
    study.assurance.review_available = true;
    let bytes = query(VISITS).to_string().into_bytes();
    let t = ticket(&bytes, &study.member, "first");
    let start = SCANS.get();
    assert_eq!(study.submit(&bytes, t.clone(), None).unwrap().0, 3);
    assert_eq!(SCANS.get(), start);
    assert_eq!(study.transport.audit, ["hold"]);
    let c = review(&study.transport, risk::Stage::Compute, "compute");
    assert_eq!(
        study.submit(&bytes, t.clone(), Some(c.clone())).unwrap().0,
        3
    );
    assert_eq!(SCANS.get(), start + 1);
    assert_eq!(study.transport.audit, ["hold", "hold"]);
    let d = review(&study.transport, risk::Stage::Deliver, "delivery");
    let (status, reply) = study.submit(&bytes, t.clone(), Some(d.clone())).unwrap();
    assert_eq!(status, 0);
    assert_eq!(
        reply["result"]["rows"],
        json!([["Week 2", 2], ["Week 10", 10]])
    );
    assert_eq!(SCANS.get(), start + 1);
    for approval in [Some(c), Some(d), None] {
        assert_eq!(study.submit(&bytes, t.clone(), approval).unwrap().0, 3);
    }
    assert_eq!(SCANS.get(), start + 1);
    assert_eq!(study.transport.head.revision, 11);
}

#[test]
fn both_holds_require_confirmation_strictly_before_ticket_expiry() {
    for (stage, field, scans) in [
        (risk::Stage::Compute, "compute", 0),
        (risk::Stage::Deliver, "delivery", 1),
    ] {
        for confirmed in [9, 10, 11] {
            let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
            let cfg = definition()
                .replace(&format!("{field}_floor = 1"), &format!("{field}_floor = 3"))
                .replace("delivery_review = false", "delivery_review = true")
                .replace("compute_review = false", "compute_review = true");
            study.policy = load(&cfg).unwrap();
            study.assurance.review_available = true;
            let input = query(VISITS).to_string().into_bytes();
            let mut t = ticket(&input, &study.member, "first");
            // Isolate the ticket deadline from the later installation and review deadlines.
            t.until = 10;
            study.transport.confirm_at = Some(confirmed);
            let start = SCANS.get();
            let result = study.submit(&input, t.clone(), None);
            assert_eq!(study.transport.now, confirmed);
            assert_eq!(study.transport.audit, ["hold"]);
            assert_eq!(SCANS.get(), start + scans);
            if confirmed < t.until {
                assert_eq!(result.unwrap().0, 3);
                let approval = review(&study.transport, stage, "live");
                let status = study.submit(&input, t, Some(approval)).unwrap().0;
                assert_eq!(status, if stage == risk::Stage::Compute { 3 } else { 0 });
                assert_eq!(SCANS.get(), start + 1);
                continue;
            }
            assert_eq!(result, Err(Failure::Stale));
            // Only the uniform denial crossed the protected handoff. A late
            // confirmation cannot turn it into a resumable approval.
            assert_eq!(study.transport.payloads, [(3, ledger::DENIED.to_vec())]);

            // Even with an apparently live clock after reopening, the missing
            // confirmation must independently prevent resuming the held request.
            study.transport.confirm_at = None;
            study.transport.now = t.until - 1;
            let approval = review(&study.transport, stage, "unconnected");
            assert_eq!(
                study.submit(&input, t.clone(), Some(approval)).unwrap().0,
                3
            );
            assert_eq!(study.transport.audit, ["hold", "review_closed"]);
            assert_eq!(study.submit(&input, t, None).unwrap().0, 3);
            assert_eq!(SCANS.get(), start + scans);
            assert_eq!(
                study.transport.payloads,
                vec![(3, ledger::DENIED.to_vec()); 3]
            );
        }
    }
}

#[test]
fn delivery_review_cannot_override_new_exposure_or_missing_evidence() {
    for (verified, exposure) in [(true, true), (false, false), (false, true)] {
        let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
        let cfg = definition()
            .replace("delivery_floor = 1", "delivery_floor = 3")
            .replace("delivery_review = false", "delivery_review = true");
        study.policy = load(&cfg).unwrap();
        study.assurance.review_available = true;
        let input = query(VISITS).to_string().into_bytes();
        let t = ticket(&input, &study.member, "first");
        let before = SCANS.get();
        assert_eq!(study.submit(&input, t.clone(), None).unwrap().0, 3);
        assert_eq!(study.transport.audit, ["hold"]);
        assert_eq!(SCANS.get(), before + 1);

        // A reviewer approved the original bytes. The current check still
        // has to pass, and a later attempt cannot reopen the same hold.
        let approval = review(&study.transport, risk::Stage::Deliver, "decision");
        study.transport.findings.verified = verified;
        study.transport.findings.exposure = exposure;
        assert_eq!(
            study.submit(&input, t.clone(), Some(approval)).unwrap().0,
            3
        );
        study.transport.findings = clean();
        let retry = review(&study.transport, risk::Stage::Deliver, "retry");
        assert_eq!(study.submit(&input, t, Some(retry)).unwrap().0, 3);
        assert_eq!(
            study.transport.payloads,
            vec![(3, ledger::DENIED.to_vec()); 3]
        );
        assert_eq!(SCANS.get(), before + 1);
    }
}

#[test]
fn private_failure_before_commit_after_commit_and_during_output_stops_handoff() {
    for failure in ["checkpoint", "audit", "commit", "handoff", "write"] {
        let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
        let bytes = query(DISCOVERY).to_string().into_bytes();
        let t = ticket(&bytes, &study.member, "first");
        study.transport.halt = Some(failure);
        assert!(study.submit(&bytes, t.clone(), None).is_err(), "{failure}");
        assert!(study.transport.payloads.is_empty());
        study.transport.halt = None;
        let start = SCANS.get();
        if failure == "checkpoint" {
            assert!(study.open().is_err()); // No local reset can repair this.
        } else {
            assert_eq!(study.submit(&bytes, t.clone(), None).unwrap().0, 3);
            assert_eq!(study.transport.head.revision, 3);
        }
        assert_eq!(start, SCANS.get());
    }
}

#[test]
fn one_history_across_aliases_refusals_and_repeated_new_questions() {
    for order in [[DISCOVERY, VISITS], [VISITS, DISCOVERY]] {
        let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
        let first = query(order[0]);
        let start = SCANS.get();
        assert_eq!(study.request(&first, "a").0, 0);
        assert_eq!(study.request(&first, "a").0, 3);
        assert_eq!(study.request(&first, "b").0, 0);
        let bytes = query(order[1]).to_string().into_bytes();
        let mut second = ticket(&bytes, &study.member, "c");
        second.caller = "another principal".into();
        second.conversation = "other session".into();
        second.authority = "another alias".into();
        assert_eq!(study.submit(&bytes, second.clone(), None).unwrap().0, 0);
        let mut changed = second.clone();
        changed.submission = "d".into();
        changed.cut = "new-cut".into();
        assert_eq!(study.submit(&bytes, changed, None).unwrap().0, 3);
        second.submission = "e".into();
        study.assurance.combined.exposure = true;
        assert_eq!(study.submit(&bytes, second, None).unwrap().0, 3);
        assert_eq!(study.transport.head.revision, 9);
        assert_eq!(start + 3, SCANS.get());
    }
}

#[test]
fn untrusted_authority_and_validation_never_test_membership() {
    let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
    let before = SCANS.get();
    let mut req = query(VISITS);
    req["command"]["op"] = json!("validate");
    for (n, code) in ["ALT", "never-observed"].into_iter().enumerate() {
        req["command"]["sql"] = json!(VISITS.replace("ALT", code));
        let (status, reply) = study.request(&req, &format!("q{n}"));
        assert_eq!(status, 0);
        assert_eq!(
            reply,
            json!({"version":2,"result":{"kind":"validation","structure":"valid","compute":"permitted","terminology":["unverified"]}})
        );
    }
    req["command"]["roles"] = json!({"PARAMCD":"test-code"});
    assert_eq!(study.request(&req, "forged").0, 2);
    req["command"].as_object_mut().unwrap().remove("roles");
    req["command"]["sql"] = json!("SELECT DISTINCT PARAMCD, PARAM FROM ADLB WHERE USUBJID='x'");
    assert_eq!(study.request(&req, "target").0, 3);
    assert_eq!(SCANS.get(), before);
}

#[test]
fn diagnostic_is_masked_if_its_authority_changes_during_commit_or_handoff() {
    for failure in [None, Some("commit"), Some("handoff")] {
        let mut study = Study::new(source(fixture("adlb.json"), Format::DatasetJson, "ADLB").0);
        let before = SCANS.get();
        study.transport.halt = failure;
        let (status, reply) = study.request(&query(&VISITS.replace("'ALT'", "2")), "q");
        if failure.is_none() {
            assert_eq!(status, 2);
            assert_eq!(reply["error"], "expected_text");
        } else {
            assert_eq!(status, 3);
            assert_eq!(reply["error"], "denied");
        }
        assert_eq!(before, SCANS.get());
    }
}

#[test]
fn source_change_witnessed_by_the_engine_requires_suspension() {
    for (phase, bytes) in [("bind", 2), ("compute", 2), ("bind", (1 << 20) + 1)] {
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("adlb.json");
        std::fs::copy(fixture("adlb.json"), &path).unwrap();
        let mut study = Study::new(source(path.clone(), Format::DatasetJson, "ADLB").0);
        study.transport.replace_at = Some((phase, path.clone(), bytes));
        let raw = query(VISITS).to_string().into_bytes();
        let t = ticket(&raw, &study.member, "first");
        let result = study.submit(&raw, t, None);
        assert!(result.is_err() || result.unwrap().0 == 3);
        std::fs::copy(fixture("adlb.json"), &path).unwrap();
        assert_eq!(study.transport.halt, Some("suspended"));
    }
}
