//! A worker handles one invocation and can only lower its own ceilings.
use super::{Failure, Result, memory};
use nix::sys::resource::{Resource, setrlimit};

pub(super) fn start() -> Result<()> {
    setrlimit(Resource::RLIMIT_CORE, 0, 0).map_err(|_| Failure::Unavailable)?;
    restrict(128 << 20)
}

pub(super) fn restrict(limit: usize) -> Result<()> {
    memory(limit)?;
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
