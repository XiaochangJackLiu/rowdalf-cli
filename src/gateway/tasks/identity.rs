#[cfg(target_os = "linux")]
pub(super) fn worker_identity(pid: u32) -> Option<String> {
    let stat = std::fs::read_to_string(format!("/proc/{pid}/stat")).ok()?;
    let (_, tail) = stat.rsplit_once(')')?;
    let mut fields = tail.split_whitespace();
    if fields.next()? == "Z" {
        return None;
    }
    let start = fields.nth(18)?;
    let boot = std::fs::read_to_string("/proc/sys/kernel/random/boot_id").ok()?;
    Some(format!("{pid}:{}:{start}", boot.trim()))
}

#[cfg(target_os = "macos")]
pub(super) fn worker_identity(pid: u32) -> Option<String> {
    use nix::libc;
    use std::{ffi::CStr, mem::MaybeUninit, ptr};

    let mut boot = [0_u8; 37];
    let mut length = boot.len();
    let result = unsafe {
        libc::sysctlbyname(
            c"kern.bootsessionuuid".as_ptr(),
            boot.as_mut_ptr().cast(),
            &mut length,
            ptr::null_mut(),
            0,
        )
    };
    if result != 0 || length != boot.len() {
        return None;
    }
    let uuid =
        uuid::Uuid::try_parse_ascii(CStr::from_bytes_with_nul(&boot).ok()?.to_bytes()).ok()?;
    if uuid.is_nil() {
        return None;
    }

    let mut info = MaybeUninit::<libc::proc_bsdinfo>::uninit();
    let size = size_of::<libc::proc_bsdinfo>() as i32;
    let bytes = unsafe {
        libc::proc_pidinfo(
            pid.try_into().ok()?,
            libc::PROC_PIDTBSDINFO,
            0,
            info.as_mut_ptr().cast(),
            size,
        )
    };
    if bytes != size {
        return None;
    }
    let info = unsafe { info.assume_init() };
    if info.pbi_pid != pid
        || !matches!(info.pbi_status, libc::SRUN | libc::SSLEEP | libc::SSTOP)
        || info.pbi_start_tvsec == 0
        || info.pbi_start_tvusec >= 1_000_000
    {
        return None;
    }
    Some(format!(
        "{pid}:macos:{uuid}:{}:{}",
        info.pbi_start_tvsec, info.pbi_start_tvusec
    ))
}

#[cfg(windows)]
pub(super) fn worker_identity(pid: u32) -> Option<String> {
    use std::{
        ffi::c_void,
        os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle},
    };

    #[repr(C)]
    #[derive(Default)]
    struct FileTime {
        low: u32,
        high: u32,
    }
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn OpenProcess(access: u32, inherit: i32, pid: u32) -> *mut c_void;
        fn GetProcessTimes(
            process: *mut c_void,
            creation: *mut FileTime,
            exit: *mut FileTime,
            kernel: *mut FileTime,
            user: *mut FileTime,
        ) -> i32;
        fn WaitForSingleObject(handle: *mut c_void, milliseconds: u32) -> u32;
    }
    const PROCESS_QUERY_LIMITED_INFORMATION: u32 = 0x1000;
    const SYNCHRONIZE: u32 = 0x0010_0000;
    const WAIT_TIMEOUT: u32 = 258;
    let handle = unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, 0, pid) };
    if handle.is_null() {
        return None;
    }
    let process = unsafe { OwnedHandle::from_raw_handle(handle) };
    let mut creation = FileTime::default();
    let mut exit = FileTime::default();
    let mut kernel = FileTime::default();
    let mut user = FileTime::default();
    let read = unsafe {
        GetProcessTimes(
            process.as_raw_handle(),
            &mut creation,
            &mut exit,
            &mut kernel,
            &mut user,
        )
    };
    let start = (u64::from(creation.high) << 32) | u64::from(creation.low);
    if read == 0
        || start == 0
        || unsafe { WaitForSingleObject(process.as_raw_handle(), 0) } != WAIT_TIMEOUT
    {
        return None;
    }
    Some(format!("{pid}:windows:{start}"))
}

#[cfg(not(any(target_os = "linux", target_os = "macos", windows)))]
pub(super) fn worker_identity(_: u32) -> Option<String> {
    None
}

pub(super) fn matches_worker(recorded: &str) -> bool {
    let Some((pid, _)) = recorded.split_once(':') else {
        return false;
    };
    pid.parse().ok().and_then(worker_identity).as_deref() == Some(recorded)
}

#[cfg(test)]
mod tests {
    use super::{matches_worker, worker_identity};
    use std::{
        io::Read,
        process::{Command, Stdio},
    };

    #[test]
    fn same_pid_requires_the_recorded_lifetime() {
        let current = worker_identity(std::process::id()).unwrap();
        assert!(matches_worker(&current));
        assert!(!matches_worker(&format!("{current}-other")));
        assert!(!matches_worker("0:unknown"));
        assert!(!matches_worker("missing"));
    }

    #[test]
    fn finished_worker_loses_its_identity() {
        const CHILD: &str = "ROWDALF_IDENTITY_UNIT_CHILD";
        if std::env::var_os(CHILD).is_some() {
            std::io::stdin().read_exact(&mut [0; 1]).unwrap_err();
            return;
        }
        let mut child = Command::new(std::env::current_exe().unwrap())
            .args(["finished_worker_loses_its_identity", "--test-threads=1"])
            .env(CHILD, "1")
            .stdin(Stdio::piped())
            .stdout(Stdio::null())
            .spawn()
            .unwrap();
        let identity = worker_identity(child.id());
        drop(child.stdin.take());
        assert!(child.wait().unwrap().success());
        assert!(!matches_worker(&identity.unwrap()));
    }
}
