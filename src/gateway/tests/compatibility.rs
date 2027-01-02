//! Test process for an installed v2 worker and the ordinary v1 data path.
//! Its only account lives for the duration of this test. Never select a
//! caller-provided root, change the operator's account or expose replay rows.
use super::super::{Interface, Principal, process, readable, reply, source::SCANS};
use super::{ReplayCase, verify_replay_at};
use nix::unistd::Uid;
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    fs,
    io::{BufRead, BufReader, Read, Write},
    os::{fd::AsFd, unix::net::UnixStream},
    time::Duration,
};

const WORKSPACE: &str = "managed-lab-1";

#[derive(Deserialize)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
enum Check {
    Setup {
        adlb: String,
        adae: String,
        assignment: String,
    },
    Request {
        input: String,
        args: Vec<String>,
    },
    Replay(ReplayCase),
    Withdraw(String),
    End,
}

#[test]
#[ignore = "Driven by tests/qualification/compatibility.py with the installed v2 worker"]
fn exchange() {
    let home = tempfile::tempdir().unwrap();
    let root = home.path();
    let uid = Uid::effective();
    let workspace = root.join("workspaces").join(WORKSPACE);
    let account = format!("[workspaces.{WORKSPACE}]\nuid={uid}\nmanaged=true\n");
    fs::write(root.join("config.toml"), account).unwrap();
    let mut channel = UnixStream::from(std::io::stdin().as_fd().try_clone_to_owned().unwrap());
    let timeout = Some(Duration::from_secs(60));
    channel.set_read_timeout(timeout).unwrap();
    channel.set_write_timeout(timeout).unwrap();
    let mut reader = BufReader::new(channel.try_clone().unwrap());
    let mut ready = false;
    let mut withdrawn = false;
    for _ in 0..128 {
        let mut wire = Vec::new();
        reader
            .by_ref()
            .take(65536)
            .read_until(b'\n', &mut wire)
            .unwrap();
        assert_eq!(wire.last(), Some(&b'\n'));
        let scans = SCANS.get();
        let request: Check = serde_json::from_slice(&wire).unwrap();
        let response = match request {
            Check::Setup {
                adlb,
                adae,
                assignment,
            } if !ready => {
                let expected: Value =
                    serde_json::from_str(include_str!("../../../tests/fixtures/query/adlb.json"))
                        .unwrap();
                assert!(serde_json::from_str::<Value>(&adlb).unwrap() == expected);
                let collections = workspace.join("collections");
                for (name, body) in [("labs/adlb.json", adlb), ("events/adae.json", adae)] {
                    let path = collections.join(name);
                    fs::create_dir_all(path.parent().unwrap()).unwrap();
                    fs::write(path, body).unwrap();
                }
                fs::write(workspace.join("assignment.toml"), assignment).unwrap();
                ready = true;
                Value::Null
            }
            Check::Request { input, args } if ready => {
                let data = if args.is_empty() {
                    input.into_bytes()
                } else {
                    let argv: Vec<_> = args.into_iter().map(Into::into).collect();
                    readable::request(&argv, input.as_bytes()).unwrap()
                };
                let mut output = Vec::new();
                let status = process(
                    root,
                    Principal::Uid(uid.as_raw()),
                    Some(WORKSPACE),
                    Interface::Data,
                    data.as_slice(),
                    &mut output,
                )
                .unwrap_or_else(|e| {
                    assert!(output.is_empty());
                    let (body, status, _) = reply(Err(e));
                    output = body;
                    status
                });
                json!({"status": status, "wire": String::from_utf8(output).unwrap()})
            }
            Check::Replay(case) if ready && case.workspace == WORKSPACE => {
                let permitted = case.expected.is_some();
                verify_replay_at(root, case);
                assert_eq!(SCANS.get() - scans, usize::from(permitted));
                Value::Null
            }
            Check::Withdraw(policy) if ready && !withdrawn => {
                fs::write(workspace.join("assignment.toml"), policy).unwrap();
                withdrawn = true;
                Value::Null
            }
            Check::End if withdrawn => return,
            _ => panic!("unexpected compatibility step"),
        };
        let packet = json!({"response":response, "scans": SCANS.get() - scans});
        writeln!(channel, "{packet}").unwrap();
    }
    panic!("compatibility test exceeded request limit");
}
