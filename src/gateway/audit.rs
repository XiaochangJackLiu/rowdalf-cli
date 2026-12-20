use super::principal::Principal;
use super::{Error, Result};
use serde::Serialize;
use sha2::{Digest, Sha256};
use std::{
    fs::File,
    io::{Read, Seek, SeekFrom, Write},
    path::Path,
    time::{SystemTime, UNIX_EPOCH},
};
#[cfg(unix)]
use std::{
    fs::OpenOptions,
    os::unix::fs::{MetadataExt, OpenOptionsExt},
};

pub(super) fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

#[derive(Serialize, Default)]
pub(super) struct Evidence {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub handle_hash: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub dependency_hash: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub parent_hash: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub task_hash: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub managed_session_hash: Option<String>,
    pub dataset_hash: Option<String>,
    pub source_version: Option<String>,
    pub registration_version: Option<u64>,
    pub policy_version: Option<u64>,
}

impl Evidence {
    pub fn record_version(&mut self, record: &super::store::Revision) {
        self.source_version = Some(record.source.content.clone());
        self.registration_version = Some(record.registration);
        self.policy_version = Some(record.policy_version);
    }
}

#[derive(Serialize)]
pub(super) struct Event<'a> {
    pub event_id: String,
    #[serde(flatten)]
    pub uid: Principal,
    pub workspace: Option<&'a str>,
    pub op: &'static str,
    pub request_hash: Option<String>,
    pub session_hash: Option<String>,
    pub decision: &'static str,
    pub response_category: &'static str,
    pub scope: &'static str,
    pub transform: &'static str,
    pub payload_sha256: String,
    #[serde(flatten)]
    pub evidence: Evidence,
}

pub(super) struct Journal(File);

impl Journal {
    pub fn open(path: &Path) -> Result<Self> {
        if !path.is_absolute() {
            return Err(Error::Unavailable);
        }
        #[cfg(unix)]
        let file = {
            let file = OpenOptions::new()
                .append(true)
                .read(true)
                .create(true)
                .mode(0o600)
                .custom_flags(nix::libc::O_NOFOLLOW | nix::libc::O_NONBLOCK)
                .open(path)?;
            let meta = file.metadata()?;
            if !meta.is_file() || meta.nlink() != 1 {
                return Err(Error::Unavailable);
            }
            file
        };
        #[cfg(windows)]
        let file = {
            use super::config::windows_file::{self, Open};
            windows_file::checked_file(path, windows_file::current_sid()?, Open::Append)?
        };
        Ok(Self(file))
    }
    pub fn append(&mut self, event: &Event<'_>, phase: &str) -> Result<()> {
        #[derive(Serialize)]
        struct Line<'a, 'b> {
            format: &'static str,
            timestamp_ms: u128,
            phase: &'a str,
            #[serde(flatten)]
            event: &'a Event<'b>,
        }
        let timestamp_ms = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_err(|_| Error::Unavailable)?
            .as_millis();
        let mut bytes = serde_json::to_vec(&Line {
            format: "rowdalf.audit.v1",
            timestamp_ms,
            phase,
            event,
        })
        .map_err(|_| Error::Unavailable)?;
        bytes.push(b'\n');
        self.0.lock()?;
        let result = self.append_locked(&bytes);
        self.0.unlock()?;
        result
    }
    pub fn deliver(
        &mut self,
        event: &Event<'_>,
        bytes: &[u8],
        status: u8,
        out: &mut impl Write,
        finish: impl FnOnce() -> Result<()>,
    ) -> Result<u8> {
        self.append(event, "prepared")?;
        finish()?;
        if out.write_all(bytes).and_then(|_| out.flush()).is_err() {
            let _ = self.append(event, "uncertain");
            return Ok(1);
        }
        Ok(if self.append(event, "completed").is_ok() {
            status
        } else {
            1
        })
    }
    fn append_locked(&mut self, bytes: &[u8]) -> Result<()> {
        let length = self.0.metadata()?.len();
        if length > 0 {
            let window = length.min(16384);
            self.0.seek(SeekFrom::Start(length - window))?;
            let mut tail = vec![0; window as usize];
            self.0.read_exact(&mut tail)?;
            let line = tail
                .strip_suffix(b"\n")
                .ok_or(Error::Unavailable)?
                .rsplit(|b| *b == b'\n')
                .next()
                .ok_or(Error::Unavailable)?;
            #[derive(serde::Deserialize)]
            struct Marker {
                format: String,
            }
            let marker: Marker = serde_json::from_slice(line).map_err(|_| Error::Unavailable)?;
            if marker.format != "rowdalf.audit.v1" {
                return Err(Error::Unavailable);
            }
        }
        self.0.write_all(bytes)?;
        self.0.sync_all()?;
        Ok(())
    }
}

pub(super) fn read(
    tx: &rusqlite::Transaction<'_>,
    path: &Path,
    ctx: &super::Context<'_>,
    event: &mut Event<'_>,
    id: &str,
) -> Result<super::Approved> {
    use std::io::{BufRead, BufReader};
    let visible = super::store::visible_ids(tx)?;
    let mut allowed = std::collections::HashMap::new();
    for name in visible {
        if let Some(record) = super::store::current(tx, &name)?.filter(|r| r.policy.audit_decision)
        {
            allowed.insert(
                hash(name.as_bytes()),
                (record.registration, record.policy_version),
            );
        }
    }
    if allowed.is_empty() {
        return Err(Error::Denied);
    }
    let journal = Journal::open(path)?;
    journal.0.lock_shared()?;
    for line in BufReader::new(&journal.0).lines() {
        let entry: serde_json::Value =
            serde_json::from_str(&line?).map_err(|_| Error::Unavailable)?;
        if entry["format"] == "rowdalf.audit.v1"
            && entry["phase"] == "completed"
            && entry["event_id"] == id
            && ctx.uid.matches_event(&entry)
            && entry["workspace"].as_str() == event.workspace
            && entry["dataset_hash"]
                .as_str()
                .and_then(|h| allowed.get(h))
                .is_some_and(|&(r, p)| {
                    entry["registration_version"].as_u64() == Some(r)
                        && entry["policy_version"].as_u64() == Some(p)
                })
            && matches!(entry["decision"].as_str(), Some("allow" | "deny"))
            && matches!(
                entry["op"].as_str(),
                Some("describe" | "validate" | "query" | "expose")
            )
        {
            event.evidence.dataset_hash = entry["dataset_hash"].as_str().map(str::to_owned);
            return Ok(super::Approved::Audit {
                decision: entry["decision"]
                    .as_str()
                    .ok_or(Error::Unavailable)?
                    .to_owned(),
            });
        }
    }
    Err(Error::Denied)
}
