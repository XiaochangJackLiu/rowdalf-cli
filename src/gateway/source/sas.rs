//! Keep metadata and row iteration on the same verified input.
use super::{Dataset, Error, File, Result, descriptor};

pub(super) fn open(file: &File, _fingerprint: &str) -> Result<Dataset> {
    enrollment_stage!("descriptor");
    #[cfg(target_os = "macos")]
    {
        let before = file.metadata().map_err(|_| Error::Denied)?;
        if let Some(bytes) = snapshot(file, &before, _fingerprint)? {
            enrollment_stage!("sas_metadata");
            return Dataset::from_bytes(bytes).map_err(|_| Error::Denied);
        }
    }
    // Linux and larger legacy members retain the descriptor-backed reader.
    // No error in either route permits trying a different source.
    let path = descriptor(file)?;
    enrollment_stage!("sas_metadata");
    Dataset::open(path).map_err(|_| Error::Denied)
}

// sas7bdat 0.10.4 stats a pathname before opening it. On macOS that stat
// can return EBADF under concurrent /dev/fd use, even with a live File.
// Bound the copy independently of the caller. At 16 bytes reserved per
// source byte, a larger member cannot fit even the 128 MiB v2 maximum.
// The installed source and working-set limits can be substantially lower.
#[cfg(target_os = "macos")]
const SNAPSHOT_MAX: u64 = 8 << 20;

#[cfg(target_os = "macos")]
fn snapshot(file: &File, before: &std::fs::Metadata, expected: &str) -> Result<Option<Vec<u8>>> {
    use std::os::unix::fs::{FileExt, MetadataExt};
    if !before.is_file() || before.len() == 0 {
        return Err(Error::Denied);
    }
    if before.len() > SNAPSHOT_MAX {
        return Ok(None);
    }
    let size = usize::try_from(before.len()).map_err(|_| Error::Denied)?;
    let mut bytes = Vec::new();
    bytes.try_reserve_exact(size).map_err(|_| Error::Denied)?;
    bytes.resize(size, 0);
    file.read_exact_at(&mut bytes, 0)
        .map_err(|_| Error::Denied)?;
    let after = file.metadata().map_err(|_| Error::Denied)?;
    if !after.is_file()
        || before.dev() != after.dev()
        || before.ino() != after.ino()
        || before.len() != after.len()
        || before.ctime() != after.ctime()
        || before.ctime_nsec() != after.ctime_nsec()
        || super::super::audit::hash(&bytes) != expected
    {
        return Err(Error::Denied);
    }
    Ok(Some(bytes))
}

#[cfg(all(test, target_os = "macos"))]
mod tests {
    use super::*;
    use crate::gateway::source::fingerprint;
    use std::io::{Seek, SeekFrom, Write};
    use std::os::unix::fs::FileExt;

    #[test]
    fn exact_copy_ceiling_and_cursor() {
        let mut file = tempfile::tempfile().unwrap();
        file.set_len(SNAPSHOT_MAX).unwrap();
        let expected = fingerprint(&mut file).ok().unwrap();
        file.seek(SeekFrom::Start(17)).unwrap();
        let meta = file.metadata().unwrap();
        let bytes = snapshot(&file, &meta, &expected).ok().unwrap().unwrap();
        assert_eq!(bytes.len() as u64, SNAPSHOT_MAX);
        assert_eq!(file.stream_position().unwrap(), 17);
        file.set_len(SNAPSHOT_MAX + 1).unwrap();
        assert!(matches!(
            snapshot(&file, &file.metadata().unwrap(), &expected),
            Ok(None)
        ));
    }

    #[test]
    fn truncation_growth_and_replacement_never_change_routes() {
        let mut file = tempfile::tempfile().unwrap();
        file.write_all(b"synthetic").unwrap();
        let digest = fingerprint(&mut file).ok().unwrap();
        let original = file.metadata().unwrap();
        file.set_len(original.len() - 1).unwrap();
        assert!(matches!(
            snapshot(&file, &original, &digest),
            Err(Error::Denied)
        ));
        file.write_all_at(b"c", original.len() - 1).unwrap();
        let restored = file.metadata().unwrap();
        file.set_len(original.len() + 1).unwrap();
        assert!(matches!(
            snapshot(&file, &restored, &digest),
            Err(Error::Denied)
        ));
        file.set_len(original.len()).unwrap();
        let mut other = tempfile::tempfile().unwrap();
        other.write_all(b"synthetic").unwrap();
        let same_length = file.metadata().unwrap();
        assert!(matches!(
            snapshot(&other, &same_length, &digest),
            Err(Error::Denied)
        ));
        file.write_all_at(b"changed!!", 0).unwrap();
        let changed = file.metadata().unwrap();
        assert_eq!(original.len(), changed.len());
        assert!(matches!(
            snapshot(&file, &changed, &digest),
            Err(Error::Denied)
        ));
    }

    #[test]
    fn malformed_or_nonregular_member_is_denied() {
        let mut file = tempfile::tempfile().unwrap();
        assert!(matches!(open(&file, ""), Err(Error::Denied)));
        file.write_all(b"malformed").unwrap();
        let digest = fingerprint(&mut file).ok().unwrap();
        assert!(matches!(open(&file, &digest), Err(Error::Denied)));
        let dir = tempfile::tempdir().unwrap();
        assert!(matches!(
            open(&File::open(dir.path()).unwrap(), ""),
            Err(Error::Denied)
        ));
    }
}
