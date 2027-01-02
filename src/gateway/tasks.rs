#[cfg(unix)]
use std::os::unix::fs::OpenOptionsExt;
mod identity;

use super::{
    Approved, Config, Context, Error, Event, Journal, Result, config_file,
    data::{Mode, Output, Query},
    hash, owned, private_dir,
    query::{Candidate, Scope},
    store,
};
use identity::worker_identity;
use rusqlite::{OptionalExtension, Transaction, TransactionBehavior, params};
#[cfg(unix)]
use std::fs;
use std::{
    io::Write,
    path::{Path, PathBuf},
    process::{Command, Stdio},
};
use uuid::Uuid;

fn scope<'a>(ctx: &Context<'_>, event: &Event<'a>) -> Result<Scope<'a>> {
    Ok(Scope {
        uid: ctx.uid,
        workspace: event.workspace.ok_or(Error::Denied)?,
    })
}

fn interval(ctx: &Context<'_>) -> Result<u32> {
    let seconds = ctx.grant.ok_or(Error::Denied)?.async_idle_seconds;
    if seconds == 0 {
        return Err(Error::Denied);
    }
    Ok(seconds)
}

pub fn open(ctx: &Context<'_>, tx: &Transaction<'_>, event: &mut Event<'_>) -> Result<Approved> {
    let scope = scope(ctx, event)?;
    let id = Uuid::new_v4().to_string();
    event.scope = "managed_async_session";
    event.evidence.managed_session_hash = Some(hash(id.as_bytes()));
    tx.execute(
        "INSERT INTO ws.sessions(id,uid,workspace,deadline) VALUES(?,?,?,unixepoch()+?)",
        params![
            hash(id.as_bytes()),
            scope.uid,
            scope.workspace,
            interval(ctx)?
        ],
    )?;
    Ok(Approved::Session { async_session: id })
}

fn refresh(ctx: &Context<'_>, tx: &Transaction<'_>, scope: Scope<'_>, key: &str) -> Result<()> {
    let updated = tx.execute(
        "UPDATE ws.sessions SET deadline=unixepoch()+?
         WHERE id=? AND uid=? AND workspace=? AND closed=0 AND deadline>unixepoch()",
        params![interval(ctx)?, key, scope.uid, scope.workspace],
    )?;
    if updated != 1 {
        return Err(Error::Denied);
    }
    Ok(())
}

pub fn renew(
    ctx: &Context<'_>,
    tx: &Transaction<'_>,
    event: &mut Event<'_>,
    id: &str,
) -> Result<Approved> {
    event.scope = "managed_async_session";
    event.evidence.managed_session_hash = Some(hash(id.as_bytes()));
    refresh(ctx, tx, scope(ctx, event)?, &hash(id.as_bytes()))?;
    Ok(Approved::Acknowledged)
}

pub fn end(
    ctx: &Context<'_>,
    tx: &Transaction<'_>,
    event: &mut Event<'_>,
    id: &str,
) -> Result<Approved> {
    event.scope = "managed_async_session";
    event.evidence.managed_session_hash = Some(hash(id.as_bytes()));
    let s = scope(ctx, event)?;
    let count = tx.execute(
        "UPDATE ws.sessions SET closed=1
         WHERE id=? AND uid=? AND workspace=? AND closed=0 AND deadline>unixepoch()",
        params![hash(id.as_bytes()), s.uid, s.workspace],
    )?;
    if count != 1 {
        return Err(Error::Denied);
    }
    Ok(Approved::Acknowledged)
}

fn stage_allowed(candidate: &Candidate, q: &Query) -> Result<()> {
    if q.output == Output::Rows {
        candidate.permit_rows()?;
        if !candidate.record.policy.stage_rows {
            return Err(Error::Denied);
        }
    }
    Ok(())
}

pub fn query(
    ctx: &Context<'_>,
    tx: &Transaction<'_>,
    q: &Query,
    event: &mut Event<'_>,
) -> Result<Approved> {
    let scope = scope(ctx, event)?;
    let candidate = Candidate::prepare(tx, scope, q)?;
    candidate.evidence(event)?;
    if q.mode == Mode::Sync {
        return match q.output {
            Output::Reference => {
                candidate
                    .record
                    .source
                    .execute(&candidate.plan, |_| {})
                    .map_err(|_| Error::Denied)?;
                Ok(Approved::Handle {
                    handle: candidate.save(tx, scope, None, event)?,
                })
            }
            Output::Rows => {
                let rows = candidate.rows()?;
                candidate.live(tx, scope)?;
                Ok(Approved::Exposure {
                    columns: q.columns.clone(),
                    rows,
                })
            }
        };
    }
    stage_allowed(&candidate, q)?;
    let session = hash(q.async_session.as_ref().ok_or(Error::Invalid)?.as_bytes());
    event.evidence.managed_session_hash = Some(session.clone());
    let (fresh, schema) = candidate
        .record
        .source
        .binding
        .clone()
        .inspect_schema()
        .map_err(|_| Error::Denied)?;
    if fresh.content != candidate.record.source.content {
        return Err(Error::Denied);
    }
    candidate.plan.compile(&schema)?;
    let active: u32 = tx.query_row(
        "SELECT count(*) FROM ws.tasks t JOIN ws.sessions s ON s.id=t.session
         WHERE t.state='pending' AND s.uid=? AND s.workspace=? AND s.closed=0",
        params![scope.uid, scope.workspace],
        |r| r.get(0),
    )?;
    if active >= 16 {
        return Err(Error::Unavailable);
    }
    refresh(ctx, tx, scope, &session)?;
    let task_id = Uuid::new_v4().to_string();
    let key = hash(task_id.as_bytes());
    let worker = Command::new(std::env::current_exe()?)
        .args(["--workspace", scope.workspace, "worker", &key])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()?;
    let identity = worker_identity(worker.id()).ok_or(Error::Unavailable)?;
    let recipe = serde_json::to_string(q).map_err(|_| Error::Unavailable)?;
    tx.execute("INSERT INTO ws.tasks(id,session,revision,query,state,worker,file,parent) VALUES(?,?,?,?,'pending',?,?,?)",
        params![key,session,candidate.record.revision,recipe,identity,Uuid::new_v4().to_string(),candidate.parent])?;
    event.evidence.task_hash = Some(key);
    Ok(Approved::Task { task_id })
}

struct Task {
    session: String,
    query: Query,
    revision: u64,
    state: String,
    file: String,
    worker: String,
    handle: Option<String>,
    checksum: Option<String>,
}

fn task(tx: &Transaction<'_>, scope: Scope<'_>, key: &str) -> Result<Task> {
    let (session, query, revision, state, file, worker, handle, checksum) = tx
        .query_row(
            "SELECT t.session,t.query,t.revision,t.state,t.file,t.worker,t.handle,t.checksum
        FROM ws.tasks t JOIN ws.sessions s ON s.id=t.session
        WHERE t.id=? AND s.uid=? AND s.workspace=? AND s.closed=0 AND s.deadline>unixepoch()",
            params![key, scope.uid, scope.workspace],
            |r| {
                Ok((
                    r.get(0)?,
                    r.get::<_, String>(1)?,
                    r.get(2)?,
                    r.get(3)?,
                    r.get(4)?,
                    r.get(5)?,
                    r.get(6)?,
                    r.get(7)?,
                ))
            },
        )
        .optional()?
        .ok_or(Error::Denied)?;
    Ok(Task {
        session,
        query: serde_json::from_str(&query).map_err(|_| Error::Denied)?,
        revision,
        state,
        file,
        worker,
        handle,
        checksum,
    })
}

impl Task {
    fn candidate(&self, tx: &Transaction<'_>, scope: Scope<'_>) -> Result<Candidate> {
        let candidate = Candidate::prepare(tx, scope, &self.query)?;
        if self.revision != candidate.record.revision {
            return Err(Error::Denied);
        }
        stage_allowed(&candidate, &self.query)?;
        candidate
            .record
            .source
            .verify()
            .map_err(|_| Error::Denied)?;
        Ok(candidate)
    }
}

fn result_path(state: &Path, file: &str) -> Result<PathBuf> {
    if Uuid::parse_str(file).map(|id| id.to_string()).as_deref() != Ok(file) {
        return Err(Error::Unavailable);
    }
    Ok(state.join("results").join(file))
}

pub fn collect(
    ctx: &Context<'_>,
    tx: &Transaction<'_>,
    event: &mut Event<'_>,
    id: &str,
) -> Result<Approved> {
    let scope = scope(ctx, event)?;
    let key = hash(id.as_bytes());
    let job = task(tx, scope, &key)?;
    let candidate = job.candidate(tx, scope)?;
    candidate.evidence(event)?;
    event.evidence.task_hash = Some(key.clone());
    event.evidence.managed_session_hash = Some(job.session.clone());
    let response = match (job.state.as_str(), job.query.output) {
        ("pending", _) => Approved::Pending,
        ("complete", Output::Reference) => {
            let handle = job.handle.ok_or(Error::Unavailable)?;
            super::query::check_handle(tx, scope, &handle)?;
            event.evidence.handle_hash = Some(hash(handle.as_bytes()));
            Approved::Handle { handle }
        }
        ("complete", Output::Rows) => {
            let path = result_path(&ctx.workspace.join("state"), &job.file)?;
            #[cfg(unix)]
            let bytes = fs::read(&path)?;
            #[cfg(windows)]
            let bytes = {
                use super::config::windows_file::{Open, checked_file};
                use std::io::Read;
                let mut bytes = Vec::new();
                checked_file(&path, ctx.uid.windows_sid()?, Open::Read)?.read_to_end(&mut bytes)?;
                bytes
            };
            if job.checksum != Some(hash(&bytes)) {
                return Err(Error::Unavailable);
            }
            let rows = serde_json::from_slice(&bytes).map_err(|_| Error::Unavailable)?;
            Approved::Exposure {
                columns: job.query.columns,
                rows,
            }
        }
        _ => return Err(Error::Unavailable),
    };
    candidate.live(tx, scope)?;
    task(tx, scope, &key)?;
    Ok(response)
}

fn connect(root: &Path, scope: Scope<'_>) -> Result<rusqlite::Connection> {
    owned(root, scope.uid, true)?;
    let cfg: Config = config_file(&root.join("config.toml"), scope.uid)?;
    if cfg
        .workspaces
        .get(scope.workspace)
        .is_none_or(|g| g.uid != scope.uid)
    {
        return Err(Error::Denied);
    }
    let workspaces = root.join("workspaces");
    owned(&workspaces, scope.uid, true)?;
    let workspace = workspaces.join(scope.workspace);
    owned(&workspace, scope.uid, true)?;
    let state = workspace.join("state");
    private_dir(&state, scope.uid)?;
    private_dir(&root.join("state"), scope.uid)?;
    let db = store::open(&root.join("state"))?;
    store::attach(&db, &state)?;
    Ok(db)
}

pub fn worker(root: &Path, scope: Scope<'_>, key: &str) -> Result<()> {
    let identity = worker_identity(std::process::id()).ok_or(Error::Unavailable)?;
    let load = |tx: &Transaction<'_>| {
        let job = task(tx, scope, key)?;
        if job.state != "pending" || job.worker != identity {
            return Err(Error::Denied);
        }
        let candidate = job.candidate(tx, scope)?;
        Ok((job, candidate))
    };
    let (job, candidate) = {
        let mut db = connect(root, scope)?;
        let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
        load(&tx)?
    };
    let rows = match job.query.output {
        Output::Rows => Some(candidate.rows()?),
        Output::Reference => {
            candidate
                .record
                .source
                .execute(&candidate.plan, |_| {})
                .map_err(|_| Error::Denied)?;
            None
        }
    };
    let mut db = connect(root, scope)?;
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    let (job, candidate) = load(&tx)?;
    let (_, route) = store::route(&tx, root)?;
    let cfg: Config = config_file(&root.join("config.toml"), scope.uid)?;
    if cfg
        .audit
        .path
        .unwrap_or_else(|| root.join("audit/events.jsonl"))
        != route
    {
        return Err(Error::Unavailable);
    }
    let mut journal = Journal::open(&route)?;
    let mut event = Event {
        event_id: Uuid::new_v4().to_string(),
        uid: scope.uid,
        workspace: Some(scope.workspace),
        op: "publish_task",
        request_hash: None,
        session_hash: None,
        decision: "allow",
        response_category: "internal_completion",
        scope: "equality_and_projection",
        transform: "none",
        payload_sha256: hash(&[]),
        evidence: Default::default(),
    };
    candidate.evidence(&mut event)?;
    event.evidence.task_hash = Some(key.to_owned());
    event.evidence.managed_session_hash = Some(job.session.clone());
    let state = root.join("workspaces").join(scope.workspace).join("state");
    let (handle, checksum) = match rows {
        None => (
            Some(candidate.save(&tx, scope, Some(&job.session), &mut event)?),
            None,
        ),
        Some(rows) => {
            private_dir(&state.join("results"), scope.uid)?;
            let path = result_path(&state, &job.file)?;
            let bytes = serde_json::to_vec(&rows).map_err(|_| Error::Unavailable)?;
            #[cfg(unix)]
            let mut out = fs::OpenOptions::new()
                .write(true)
                .create_new(true)
                .mode(0o600)
                .open(path)?;
            #[cfg(windows)]
            let mut out = super::config::windows_file::checked_file(
                &path,
                scope.uid.windows_sid()?,
                super::config::windows_file::Open::CreateNew,
            )?;
            out.write_all(&bytes)?;
            out.sync_all()?;
            #[cfg(unix)]
            fs::File::open(state.join("results"))?.sync_all()?;
            (None, Some(hash(&bytes)))
        }
    };
    candidate.live(&tx, scope)?;
    task(&tx, scope, key)?;
    tx.execute(
        "UPDATE ws.tasks SET state='complete',handle=?,checksum=? WHERE id=?",
        params![handle, checksum, key],
    )?;
    journal.append(&event, "prepared")?;
    candidate
        .record
        .source
        .verify()
        .map_err(|_| Error::Denied)?;
    candidate.live(&tx, scope)?;
    task(&tx, scope, key)?;
    tx.commit()?;
    journal.append(&event, "completed")?;
    Ok(())
}

pub fn sweep(db: &mut rusqlite::Connection, state: &Path, scope: Scope<'_>) -> Result<()> {
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    tx.execute("UPDATE ws.sessions SET closed=1 WHERE deadline<=unixepoch() AND uid=? AND workspace=? AND closed=0",
        params![scope.uid,scope.workspace])?;
    let jobs = {
        let mut stmt=tx.prepare("SELECT t.id,t.file,t.state,t.worker,s.closed,t.parent FROM ws.tasks t JOIN ws.sessions s
            ON t.session=s.id WHERE s.uid=? AND s.workspace=?")?;
        stmt.query_map(params![scope.uid, scope.workspace], |r| {
            Ok((
                r.get::<_, String>(0)?,
                r.get::<_, String>(1)?,
                r.get::<_, String>(2)?,
                r.get::<_, String>(3)?,
                r.get::<_, bool>(4)?,
                r.get::<_, Option<String>>(5)?,
            ))
        })?
        .collect::<rusqlite::Result<Vec<_>>>()?
    };
    for (id, file, status, worker, closed, parent) in jobs {
        let gone = if let Some(p) = parent {
            match super::query::check_key(&tx, scope, &p) {
                Ok(()) => false,
                Err(Error::Denied) => true,
                Err(e) => return Err(e),
            }
        } else {
            false
        };
        let dead = status == "pending" && !identity::matches_worker(&worker);
        if dead {
            tx.execute("UPDATE ws.tasks SET state='failed' WHERE id=?", [&id])?;
        }
        if closed || gone || dead || status == "failed" {
            let path = result_path(state, &file)?;
            #[cfg(unix)]
            let removed = fs::remove_file(path);
            #[cfg(windows)]
            let removed =
                super::config::windows_file::remove_private(&path, scope.uid.windows_sid()?);
            if let Err(e) = removed
                && e.kind() != std::io::ErrorKind::NotFound
            {
                continue;
            }
            if closed || gone {
                tx.execute("DELETE FROM ws.tasks WHERE id=?", [&id])?;
            }
        }
    }
    tx.execute(
        "WITH RECURSIVE obsolete(key) AS (
            SELECT h.key FROM ws.handles h LEFT JOIN ws.lineage l ON l.child=h.key
                LEFT JOIN ws.sessions s ON s.id=l.session WHERE h.uid=? AND h.workspace=?
                AND (h.expires<=unixepoch() OR s.closed=1 OR (l.parent IS NOT NULL AND
                    NOT EXISTS (SELECT 1 FROM ws.handles p WHERE p.key=l.parent)))
            UNION SELECT l.child FROM ws.lineage l JOIN obsolete p ON l.parent=p.key
        ) DELETE FROM ws.handles WHERE key IN (SELECT key FROM obsolete)",
        params![scope.uid, scope.workspace],
    )?;
    tx.commit()?;
    Ok(())
}

pub fn worker_exit(root: &Path, scope: Scope<'_>, key: &str) -> Result<()> {
    let mut db = connect(root, scope)?;
    let identity = worker_identity(std::process::id()).ok_or(Error::Unavailable)?;
    db.execute(
        "UPDATE ws.tasks SET state='failed' WHERE id=? AND worker=? AND state='pending'",
        params![key, identity],
    )?;
    sweep(
        &mut db,
        &root.join("workspaces").join(scope.workspace).join("state"),
        scope,
    )
}

pub fn before_delivery(
    ctx: &Context<'_>,
    tx: &Transaction<'_>,
    event: &Event<'_>,
    command: &super::data::Command,
) -> Result<()> {
    use super::data::Command;
    let s = scope(ctx, event)?;
    match command {
        Command::Describe { dataset } | Command::Validate { dataset, .. } => {
            // The transaction still pins the revision. The source file can
            // change independently while the audit entry is being prepared.
            store::current(tx, dataset)?
                .ok_or(Error::Denied)?
                .source
                .verify()
                .map_err(|_| Error::Denied)?;
        }
        Command::Query(q) => {
            let candidate = Candidate::prepare(tx, s, q)?;
            candidate
                .record
                .source
                .verify()
                .map_err(|_| Error::Denied)?;
            candidate.live(tx, s)?;
            if let Some(key) = &event.evidence.task_hash {
                task(tx, s, key)?;
            }
        }
        Command::Expose {
            task_id: Some(id), ..
        } => {
            let key = hash(id.as_bytes());
            let job = task(tx, s, &key)?;
            job.candidate(tx, s)?.live(tx, s)?;
            if let Some(handle) = job.handle {
                super::query::check_handle(tx, s, &handle)?;
            }
            task(tx, s, &key)?;
        }
        _ => (),
    }
    Ok(())
}
