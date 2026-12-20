pub(super) mod sid;

use rusqlite::{
    ToSql,
    types::{ToSqlOutput, ValueRef},
};
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use sid::Sid;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub(super) enum Principal {
    Uid(u32),
    Sid(Sid),
}

impl Serialize for Sid {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.collect_str(self)
    }
}
impl<'de> Deserialize<'de> for Sid {
    fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
        let value = String::deserialize(d)?;
        value
            .parse()
            .map_err(|_| serde::de::Error::custom("invalid security identifier"))
    }
}

impl ToSql for Principal {
    fn to_sql(&self) -> rusqlite::Result<ToSqlOutput<'_>> {
        Ok(ToSqlOutput::Borrowed(match self {
            Self::Uid(id) => ValueRef::Integer(i64::from(*id)),
            Self::Sid(id) => ValueRef::Blob(id.bytes()),
        }))
    }
}

impl Principal {
    #[cfg(windows)]
    pub(super) fn windows_sid(self) -> super::Result<Sid> {
        match self {
            Self::Sid(s) => Ok(s),
            _ => Err(super::Error::Denied),
        }
    }

    pub(super) fn matches_event(self, event: &serde_json::Value) -> bool {
        match self {
            Self::Uid(id) => {
                event.get("sid").is_none() && event["uid"].as_u64() == Some(u64::from(id))
            }
            Self::Sid(id) => {
                event.get("uid").is_none()
                    && event["sid"].as_str().and_then(|s| s.parse::<Sid>().ok()) == Some(id)
            }
        }
    }
}

#[cfg(unix)]
pub(super) fn account() -> super::Result<(Principal, std::path::PathBuf)> {
    use nix::unistd::{Uid, User};
    let uid = Uid::effective();
    let user = User::from_uid(uid)
        .map_err(|_| super::Error::Denied)?
        .ok_or(super::Error::Denied)?;
    Ok((Principal::Uid(uid.as_raw()), user.dir.join(".rowdalf")))
}

#[cfg(windows)]
pub(super) fn account() -> super::Result<(Principal, std::path::PathBuf)> {
    let (sid, profile) =
        super::config::windows_file::account().map_err(|_| super::Error::Denied)?;
    Ok((Principal::Sid(sid), profile.join(".rowdalf")))
}
