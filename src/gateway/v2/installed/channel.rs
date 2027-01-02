//! Private installation transport. The supervisor owns a socket pair and
//! starts one worker per submission. No listener, file rendezvous or tokens
//! on the agent interface. Public verification keys are fixed at build time.
use super::{Failure, Result};
use crate::gateway::hash;
use ring::signature::{ED25519, UnparsedPublicKey};
use serde::{Deserialize, de::DeserializeOwned};
use serde_json::{Value, json};
use std::{
    fs::File,
    io::{BufRead, BufReader, Read, Write},
    os::{fd::AsFd, unix::net::UnixStream},
    path::{Path, PathBuf},
    time::Duration,
};

const SUPERVISOR: Option<&str> = option_env!("ROWDALF_PREFLIGHT_SUPERVISOR");
const REVIEWER: Option<&str> = option_env!("ROWDALF_PREFLIGHT_REVIEWER");
const INPUTS: Option<&str> = option_env!("ROWDALF_PREFLIGHT_INPUTS");
const ASSESSMENT: Option<&str> = option_env!("ROWDALF_ASSESSMENT_SUPERVISOR");
const MEMBERS: Option<&str> = option_env!("ROWDALF_ASSESSMENT_MEMBERS");

pub(super) fn admitted(digest: &str, assessment: bool) -> bool {
    let listed = |list: Option<&str>| list.is_some_and(|s| s.split(',').any(|d| d == digest));
    digest.len() == 64 && listed(INPUTS) && (!assessment || listed(MEMBERS))
}

fn unhex<const N: usize>(text: &str) -> Result<[u8; N]> {
    if text.len() != 2 * N || !text.is_ascii() {
        return Err(Failure::Denied);
    }
    let mut out = [0; N];
    for (i, byte) in out.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&text[2 * i..2 * i + 2], 16).map_err(|_| Failure::Denied)?;
    }
    Ok(out)
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Signed {
    payload: String,
    signature: String,
}

impl Signed {
    fn verify<T: DeserializeOwned>(&self, key: &[u8; 32], prefix: &[u8]) -> Result<T> {
        let bytes = [prefix, self.payload.as_bytes()].concat();
        let signature = unhex::<64>(&self.signature)?;
        UnparsedPublicKey::new(&ED25519, key)
            .verify(&bytes, &signature)
            .map_err(|_| Failure::Denied)?;
        serde_json::from_str(&self.payload).map_err(|_| Failure::InvalidRequest)
    }
}

pub(super) struct Channel {
    socket: BufReader<UnixStream>,
    issuer: [u8; 32],
    reviewer: [u8; 32],
    domain: &'static str,
    session: String,
    state: Option<PathBuf>,
}

impl Channel {
    pub fn connect(assessment: bool) -> Result<Self> {
        let rehearsal = unhex(SUPERVISOR.ok_or(Failure::Denied)?)?;
        let reviewer = unhex(REVIEWER.ok_or(Failure::Denied)?)?;
        if rehearsal == reviewer || INPUTS.is_none() {
            return Err(Failure::Denied);
        }
        let (issuer, domain) = if assessment {
            let operational = unhex(ASSESSMENT.ok_or(Failure::Denied)?)?;
            if [rehearsal, reviewer].contains(&operational) || MEMBERS.is_none() {
                return Err(Failure::Denied);
            }
            (operational, "rowdalf.assessment.v1")
        } else {
            (rehearsal, "rowdalf.private.v1")
        };
        let fd = std::io::stdin().as_fd().try_clone_to_owned()?;
        let stream = UnixStream::from(fd);
        stream.peer_addr()?;
        stream.set_read_timeout(Some(Duration::from_secs(3)))?;
        stream.set_write_timeout(Some(Duration::from_secs(3)))?;
        Ok(Self {
            socket: BufReader::new(stream),
            issuer,
            reviewer,
            domain,
            session: String::new(),
            state: None,
        })
    }

    pub fn watch(&mut self, state: &Path) -> Result<()> {
        if state.join("suspended").try_exists()? {
            return Err(Failure::Unavailable);
        }
        self.state = Some(state.to_owned());
        Ok(())
    }

    // Record a witnessed authority change before asking the independent
    // supervisor to acknowledge it. A lost acknowledgement permits no local
    // restart. There is deliberately no automatic way to clear either fence.
    pub fn suspend(&mut self) -> Result<()> {
        let state = self.state.as_ref().ok_or(Failure::Unavailable)?;
        let local = (|| -> std::io::Result<()> {
            File::create_new(state.join("suspended"))?.sync_all()?;
            File::open(state)?.sync_all()
        })();
        self.confirm(json!({"action":"suspend"}))?;
        local?;
        Ok(())
    }

    pub fn send(&mut self, bytes: &[u8]) -> Result<()> {
        self.socket.get_mut().write_all(bytes)?;
        self.socket.get_mut().flush()?;
        Ok(())
    }

    pub fn exchange<T: DeserializeOwned>(&mut self, command: Value) -> Result<T> {
        let request = json!({"domain":self.domain,"challenge":uuid::Uuid::new_v4().to_string(),
            "session":self.session,"command":command});
        let mut bytes = request.to_string().into_bytes();
        bytes.push(b'\n');
        self.send(&bytes)?;
        let mut data = Vec::new();
        const MAX: u64 = 1024 * 1024;
        self.socket
            .by_ref()
            .take(MAX + 1)
            .read_until(b'\n', &mut data)?;
        if data.len() > MAX as usize || data.last() != Some(&b'\n') {
            return Err(Failure::Denied);
        }
        let envelope: Signed = serde_json::from_slice(&data).map_err(|_| Failure::Denied)?;
        let parsed = envelope.verify(&self.issuer, &bytes)?;
        if self.session.is_empty() {
            self.session = hash(&[bytes.as_slice(), &data].concat());
        }
        Ok(parsed)
    }

    pub fn confirm(&mut self, command: Value) -> Result<()> {
        let yes: bool = self.exchange(command)?;
        if !yes {
            return Err(Failure::Stale);
        }
        Ok(())
    }

    pub fn review(&self, proof: &Signed) -> Result<super::Approval> {
        proof.verify(&self.reviewer, b"rowdalf.review.v1\n")
    }
}

#[cfg(test)]
pub(super) fn disconnected_pair() -> (Channel, UnixStream) {
    let (worker, supervisor) = UnixStream::pair().unwrap();
    // Retain the outgoing request but prevent any acknowledgement.
    supervisor.shutdown(std::net::Shutdown::Write).unwrap();
    let channel = Channel {
        socket: BufReader::new(worker),
        issuer: [0; 32],
        reviewer: [1; 32],
        domain: "unit",
        session: String::new(),
        state: None,
    };
    (channel, supervisor)
}
