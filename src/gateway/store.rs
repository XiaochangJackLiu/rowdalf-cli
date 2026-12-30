use super::principal::Principal;
use super::{
    Error, Result,
    source::{Policy, Source},
};
use rusqlite::{Connection, OptionalExtension, Transaction, params};
use serde::{Deserialize, Serialize};
use std::{
    path::{Path, PathBuf},
    time::Duration,
};

#[derive(Serialize, Deserialize)]
pub(super) struct Revision {
    pub source: Source,
    pub policy: Policy,
    pub registration: u64,
    pub policy_version: u64,
    pub revision: u64,
}

pub(super) fn open(dir: &Path) -> Result<Connection> {
    let path = dir.join("control.sqlite3");
    #[cfg(windows)]
    super::config::windows_file::check_database(&path)?;
    let db = Connection::open(path)?;
    db.busy_timeout(Duration::from_secs(15))?;
    db.execute_batch(
        "PRAGMA foreign_keys=ON;
    PRAGMA synchronous=FULL;
    CREATE TABLE IF NOT EXISTS organization_versions (
        epoch INTEGER PRIMARY KEY, digest TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS audit_routes (
        revision INTEGER PRIMARY KEY, path TEXT NOT NULL, previous TEXT NOT NULL,
        uid INTEGER NOT NULL, reason TEXT NOT NULL, event TEXT NOT NULL UNIQUE
    )",
    )?;
    Ok(db)
}

pub(super) fn attach(db: &Connection, dir: &Path) -> Result<()> {
    #[cfg(windows)]
    super::config::windows_file::check_database(&dir.join("registry.sqlite3"))?;
    db.execute(
        "ATTACH DATABASE ?1 AS ws",
        [dir.join("registry.sqlite3").to_str().ok_or(Error::Denied)?],
    )?;
    db.execute_batch(
        "PRAGMA ws.synchronous=FULL;
        CREATE TABLE IF NOT EXISTS ws.authority (
            epoch INTEGER PRIMARY KEY, digest TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ws.released_domains (
            dataset TEXT NOT NULL, field TEXT NOT NULL, version TEXT NOT NULL, digest TEXT NOT NULL,
            PRIMARY KEY(dataset,field,version)
        );
        CREATE TABLE IF NOT EXISTS ws.activations (
            revision INTEGER PRIMARY KEY, epoch INTEGER NOT NULL REFERENCES authority(epoch),
            snapshot TEXT NOT NULL, event TEXT UNIQUE NOT NULL, uid INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ws.history (
            dataset TEXT NOT NULL, revision INTEGER NOT NULL, snapshot TEXT NOT NULL,
            uid INTEGER NOT NULL, reason TEXT NOT NULL, event TEXT NOT NULL UNIQUE,
            PRIMARY KEY(dataset,revision)
        );
        PRAGMA ws.secure_delete=ON;
        CREATE TABLE IF NOT EXISTS ws.handles (
            key TEXT PRIMARY KEY, uid INTEGER NOT NULL, workspace TEXT NOT NULL,
            dataset TEXT NOT NULL, revision INTEGER NOT NULL, recipe_version INTEGER NOT NULL, plan TEXT NOT NULL,
            created INTEGER NOT NULL, expires INTEGER NOT NULL, event TEXT NOT NULL UNIQUE,
            FOREIGN KEY(dataset,revision) REFERENCES history(dataset,revision)
        );
        CREATE INDEX IF NOT EXISTS ws.handle_expiry ON handles(expires);
        CREATE TABLE IF NOT EXISTS ws.sessions (
            id TEXT PRIMARY KEY, uid INTEGER NOT NULL, workspace TEXT NOT NULL, deadline INTEGER NOT NULL, closed INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS ws.lineage (
            child TEXT PRIMARY KEY REFERENCES handles(key) ON DELETE CASCADE, parent TEXT, session TEXT REFERENCES sessions(id)
        );
        CREATE TABLE IF NOT EXISTS ws.tasks (
            id TEXT PRIMARY KEY, session TEXT NOT NULL REFERENCES sessions(id), revision INTEGER NOT NULL,
            query TEXT NOT NULL, state TEXT NOT NULL, worker TEXT NOT NULL, file TEXT UNIQUE NOT NULL,
            handle TEXT, checksum TEXT, parent TEXT
        )",
    )?;
    Ok(())
}

pub(super) fn current(tx: &Transaction<'_>, id: &str) -> Result<Option<Revision>> {
    let raw: Option<String> = tx
        .query_row(
            "SELECT snapshot FROM ws.history WHERE dataset=?1 ORDER BY revision DESC LIMIT 1",
            [id],
            |row| row.get(0),
        )
        .optional()?;
    raw.map(|text| serde_json::from_str(&text).map_err(|_| Error::Unavailable))
        .transpose()
}

pub(super) fn visible_ids(tx: &Transaction<'_>) -> Result<Vec<String>> {
    let mut stmt = tx.prepare(
        "SELECT h.dataset FROM ws.history h
         JOIN (SELECT dataset, MAX(revision) AS revision FROM ws.history GROUP BY dataset) latest
         USING (dataset,revision)
         WHERE json_type(h.snapshot, '$.policy.visible')='true' ORDER BY h.dataset",
    )?;
    Ok(stmt
        .query_map([], |row| row.get(0))?
        .collect::<rusqlite::Result<_>>()?)
}

pub(super) fn insert(
    tx: &Transaction<'_>,
    id: &str,
    record: &Revision,
    uid: Principal,
    reason: &str,
    event: &str,
) -> Result<()> {
    let snapshot = serde_json::to_string(record).map_err(|_| Error::Unavailable)?;
    tx.execute(
        "INSERT INTO ws.history(dataset, revision, snapshot, uid, reason, event)
         VALUES (?, ?, ?, ?, ?, ?)",
        params![id, record.revision, snapshot, uid, reason, event],
    )?;
    Ok(())
}

pub(super) fn route(tx: &Transaction<'_>, root: &Path) -> Result<(u64, PathBuf)> {
    let active: Option<(u64, String)> = tx
        .query_row(
            "SELECT revision,path FROM audit_routes ORDER BY revision DESC LIMIT 1",
            [],
            |r| Ok((r.get(0)?, r.get(1)?)),
        )
        .optional()?;
    Ok(active
        .map(|(n, p)| (n, p.into()))
        .unwrap_or_else(|| (0, root.join("audit/events.jsonl"))))
}

pub(super) fn set_route(
    tx: &Transaction<'_>,
    revision: u64,
    previous: &Path,
    path: &Path,
    uid: Principal,
    reason: &str,
    event: &str,
) -> Result<()> {
    tx.execute(
        "INSERT INTO audit_routes(revision, previous, path, uid, reason, event)
         VALUES (?, ?, ?, ?, ?, ?)",
        params![
            revision,
            previous.to_str().ok_or(Error::Denied)?,
            path.to_str().ok_or(Error::Denied)?,
            uid,
            reason,
            event
        ],
    )?;
    Ok(())
}
