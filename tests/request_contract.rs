use rowdalf::{Approved, Command, Failure, Scalar, serve_once};
use serde_json::{Value, json};

fn public_input(command: Value) -> Vec<u8> {
    serde_json::to_vec(&json!({"version":1,"command":command})).unwrap()
}

#[test]
fn valid_queries_emit_only_the_response_shape_chosen_by_the_integration() {
    let commands = [
        (json!({"op":"discover"}), "discovery"),
        (json!({"op":"describe","dataset":"TA"}), "description"),
        (
            json!({"op":"query","dataset":"TA","equals":{"column":"ARMCD","value":"01"},"columns":["ARM"]}),
            "handle",
        ),
        (
            json!({"op":"expose","handle":"synthetic-ref","columns":["ARM"]}),
            "exposure",
        ),
        (json!({"op":"audit","event":"e1"}), "audit"),
    ];
    for (command, kind) in commands {
        let mut out = Vec::new();
        let code = serve_once(public_input(command).as_slice(), &mut out, |r| {
            Ok(match r.command {
                Command::Discover {} => Approved::Discovery { datasets: vec![] },
                Command::Describe { .. } => Approved::Description { fields: vec![] },
                Command::Query { .. } => Approved::Handle {
                    handle: "synthetic-ref".into(),
                },
                Command::Expose { .. } => Approved::Exposure {
                    columns: vec!["ARM".into()],
                    rows: vec![vec![Scalar::Text("Design A".into())]],
                },
                Command::Audit { .. } => Approved::Audit {
                    decision: "deny".into(),
                },
            })
        })
        .unwrap();
        assert_eq!(code, 0);
        let data: Value = serde_json::from_slice(&out).unwrap();
        assert_eq!(data["version"], 1);
        assert_eq!(data["result"]["kind"], kind);
        if kind == "handle" {
            assert_eq!(
                data["result"],
                json!({"kind":"handle","handle":"synthetic-ref"})
            );
        }
    }
}

#[test]
fn malformed_or_forged_requests_never_reach_the_handler() {
    let cases = [
        b"{sentinel".to_vec(),
        vec![b'a'; 65537],
        br#"{"version":2,"command":{"op":"discover"}}"#.to_vec(),
        br#"{"version":1,"role":"maintainer","command":{"op":"discover"}}"#.to_vec(),
        public_input(json!({"op":"discover","config":"sentinel"})),
        public_input(
            json!({"op":"query","dataset":"TA","equals":{"column":"ARM","value":[]},"columns":["ARM"]}),
        ),
        public_input(json!({"op":"expose","handle":"sentinel","columns":[]})),
        public_input(json!({"op":"shell"})),
    ];
    for input in cases {
        let mut out = Vec::new();
        assert_eq!(
            serve_once(input.as_slice(), &mut out, |_| panic!(
                "invalid request dispatched"
            ))
            .unwrap(),
            2
        );
        assert!(!String::from_utf8(out).unwrap().contains("sentinel"));
    }
}

#[test]
fn missing_authority_and_failed_output_are_distinct() {
    let input = public_input(json!({"op":"discover"}));
    let mut out = Vec::new();
    assert_eq!(
        serve_once(input.as_slice(), &mut out, |_| Err(Failure::Denied)).unwrap(),
        3
    );
    assert_eq!(
        serde_json::from_slice::<Value>(&out).unwrap(),
        json!({"version":1,"error":"denied"})
    );
    let mut full = &mut [0u8; 0][..];
    assert!(serve_once(input.as_slice(), &mut full, |_| Err(Failure::Denied)).is_err());
}

#[test]
fn a_query_cannot_emit_an_exposure_payload() {
    let mut output = Vec::new();
    let query = public_input(
        json!({"op":"query","dataset":"DM","equals":{"column":"ARM","value":"demo"},"columns":["ARM"]}),
    );
    let status = serve_once(query.as_slice(), &mut output, |_| {
        Ok(Approved::Exposure {
            columns: vec!["ARM".into()],
            rows: vec![vec![Scalar::Text("synthetic-secret".into())]],
        })
    })
    .unwrap();
    assert_eq!(status, 3);
    assert_eq!(
        serde_json::from_slice::<Value>(&output).unwrap(),
        json!({"version":1,"error":"denied"})
    );
}
