#[cfg(windows)]
use super::principal::sid;
#[cfg(windows)]
pub(super) mod windows_file;
use super::principal::Principal;
use super::{Error, Result};
use serde::Deserialize;
#[cfg(unix)]
use std::fs;
#[cfg(unix)]
use std::os::unix::fs::{DirBuilderExt, MetadataExt};
use std::{
    collections::BTreeMap,
    io::Read,
    path::{Path, PathBuf},
};

#[derive(Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub(super) struct Config {
    #[serde(default)]
    pub organization: bool,
    pub workspaces: BTreeMap<String, Grants>,
    #[serde(default)]
    pub audit: AuditConfig,
    #[serde(default)]
    pub audit_admin: bool,
}

#[derive(Deserialize, Default, PartialEq)]
#[serde(deny_unknown_fields)]
pub(super) struct AuditConfig {
    pub path: Option<PathBuf>,
}

#[derive(Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub(super) struct Grants {
    #[serde(flatten)]
    pub uid: Principal,
    #[serde(default = "default_idle")]
    pub async_idle_seconds: u32,
    #[serde(default)]
    pub register: bool,
    #[serde(default)]
    pub policy: bool,
    #[serde(default)]
    pub receipt: bool,
    #[serde(default)]
    pub managed: bool,
    #[serde(default)]
    pub review: bool,
}

fn default_idle() -> u32 {
    1800
}

#[cfg(unix)]
pub(super) fn owned(path: &Path, uid: Principal, directory: bool) -> Result<()> {
    let meta = match fs::symlink_metadata(path) {
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Err(Error::Denied),
        metadata => metadata?,
    };
    let expected_type = if directory {
        meta.is_dir()
    } else {
        meta.is_file()
    };
    if !expected_type || Principal::Uid(meta.uid()) != uid || meta.mode() & 0o022 != 0 {
        return Err(Error::Denied);
    }
    Ok(())
}

#[cfg(unix)]
pub(super) fn private_dir(path: &Path, uid: Principal) -> Result<()> {
    match fs::DirBuilder::new().mode(0o700).create(path) {
        Ok(()) => (),
        Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => (),
        Err(e) => return Err(e.into()),
    }
    owned(path, uid, true)?;
    if fs::metadata(path)?.mode() & 0o077 != 0 {
        return Err(Error::Denied);
    }
    Ok(())
}

pub(super) fn config_file<T: serde::de::DeserializeOwned>(
    path: &Path,
    uid: Principal,
) -> Result<T> {
    #[cfg(unix)]
    let file = {
        owned(path, uid, false)?;
        fs::File::open(path)?
    };
    #[cfg(windows)]
    let file = windows_file::checked_file(path, uid.windows_sid()?, windows_file::Open::Config)
        .map_err(|_| Error::Denied)?;
    let mut text = String::new();
    file.take(1024 * 1024 + 1).read_to_string(&mut text)?;
    if text.len() > 1024 * 1024 {
        return Err(Error::Denied);
    }
    toml::from_str(&text).map_err(|_| Error::Denied)
}

pub(super) fn component(value: &str) -> bool {
    !value.is_empty()
        && value.len() <= 100
        && value
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || matches!(c, b'_' | b'-'))
}

#[cfg(windows)]
pub(super) fn owned(path: &Path, uid: Principal, directory: bool) -> Result<()> {
    let sid = uid.windows_sid()?;
    if directory {
        windows_file::config_directory(path, sid)
    } else {
        windows_file::checked_file(path, sid, windows_file::Open::Config)
    }
    .map(|_| ())
    .map_err(|_| Error::Denied)
}
#[cfg(windows)]
pub(super) fn private_dir(path: &Path, uid: Principal) -> Result<()> {
    windows_file::directory(path, uid.windows_sid()?, true)
        .map(|_| ())
        .map_err(|_| Error::Denied)
}
