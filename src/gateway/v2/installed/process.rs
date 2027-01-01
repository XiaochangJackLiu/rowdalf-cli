//! A worker handles one invocation and can only lower its own ceilings.
use super::{Failure, Result, memory};
use nix::sys::resource::{Resource, setrlimit};

#[cfg(target_os = "macos")]
mod heap;

pub(super) fn start() -> Result<()> {
    setrlimit(Resource::RLIMIT_CORE, 0, 0).map_err(|_| Failure::Unavailable)?;
    restrict(128 << 20)
}

pub(super) fn restrict(limit: usize) -> Result<()> {
    if limit == 0 || limit > 128 << 20 {
        return Err(Failure::Limit);
    }
    memory(limit)?;
    #[cfg(target_os = "macos")]
    heap::restrict(limit)?;
    // On Linux, enforce the budget before native libraries and allocators
    // can grow the address space. Recheck the effective soft and hard caps.
    // macOS RSS measurements are evidence only, not this OS-level guarantee.
    #[cfg(target_os = "linux")]
    {
        use nix::sys::resource::getrlimit;

        let resource = Resource::RLIMIT_AS;
        let (soft, hard) = getrlimit(resource).map_err(|_| Failure::Unavailable)?;
        let cap = soft.min(hard).min(limit as u64);
        setrlimit(resource, cap, cap).map_err(|_| Failure::Unavailable)?;
        if getrlimit(resource).map_err(|_| Failure::Unavailable)? != (cap, cap) {
            return Err(Failure::Unavailable);
        }
    }
    Ok(())
}

// Lowering a Linux limit cannot remove an existing mapping. Check actual
// use before history access and native decoding. Measurements stay on the supervisor's
// enrollment channel. There is no process-wide cap claim for macOS.
pub(super) fn usage(limit: usize) -> Result<serde_json::Value> {
    let peak = super::peak_bytes()?;
    if peak > limit {
        return Err(Failure::Limit);
    }
    #[cfg(target_os = "linux")]
    {
        use nix::sys::resource::getrlimit;

        let (soft, hard) = getrlimit(Resource::RLIMIT_AS).map_err(|_| Failure::Unavailable)?;
        let status = std::fs::read_to_string("/proc/self/status")?;
        let mapped = status
            .lines()
            .find_map(|line| line.strip_prefix("VmSize:"))
            .and_then(|size| size.trim().strip_suffix(" kB"))
            .and_then(|size| size.trim().parse::<u64>().ok())
            .and_then(|kb| kb.checked_mul(1024))
            .ok_or(Failure::Unavailable)?;
        if mapped == 0 || mapped > soft || soft != hard || hard > limit as u64 {
            return Err(Failure::Limit);
        }
        Ok(serde_json::json!({"peak":peak, "mapped":mapped, "cap":hard}))
    }
    #[cfg(target_os = "macos")]
    {
        let (rust, sqlite) = heap::verify(limit)?;
        Ok(serde_json::json!({"peak":peak, "mapped":null, "cap":null,
                              "rust_heap":rust, "sqlite_heap":sqlite}))
    }
}

// Exercise the unrecoverable path separately. This is reachable only through
// a signed interruption in a disposable private qualification worker.
#[cfg(target_os = "macos")]
pub(super) fn allocation_abort(limit: usize) -> Result<()> {
    let (rust, _) = heap::verify(limit)?;
    std::hint::black_box(Vec::<u8>::with_capacity(rust + 1));
    Err(Failure::Unavailable)
}

// Signed first-row negative control only. With existing mappings a request
// for the entire address budget must fail, even if ordinary queries fit.
// The controller distinguishes a missed probe from the expected interruption.
pub(super) fn interrupt(limit: usize) -> Result<()> {
    memory(limit)?;
    #[cfg(target_os = "macos")]
    heap::probe(limit)?;
    #[cfg(target_os = "linux")]
    {
        let mut allocation = Vec::<u8>::new();
        if allocation.try_reserve_exact(limit).is_ok() {
            std::hint::black_box(allocation);
            return Err(Failure::Unavailable);
        }
    }
    Err(Failure::Interrupted)
}
