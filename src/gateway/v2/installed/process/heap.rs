//! Private macOS worker only. Bound allocation requests from the Rust
//! decoder, parser, history replay and response path, including copies made
//! while growing buffers. Enforce a separate SQLite heap budget.
//!
//! These bounds do not constrain VM mappings, allocator overhead, stacks
//! or every C library. They are not a macOS process-wide memory limit.
use super::{Failure, Result};
use rusqlite::{Connection, ErrorCode};
use std::{
    alloc::{GlobalAlloc, Layout, System},
    ptr,
    sync::atomic::{AtomicUsize, Ordering::SeqCst},
};

struct Budget {
    live: AtomicUsize,
    cap: AtomicUsize,
}

impl Budget {
    const fn new() -> Self {
        Self {
            live: AtomicUsize::new(0),
            cap: AtomicUsize::new(usize::MAX),
        }
    }

    fn restrict(&self, bytes: usize) -> Result<()> {
        if bytes == 0 || self.live.load(SeqCst) > bytes {
            return Err(Failure::Limit);
        }
        self.cap.fetch_min(bytes, SeqCst);
        if self.live.load(SeqCst) > bytes {
            return Err(Failure::Limit);
        }
        Ok(())
    }

    // An allocator must not format errors, allocate bookkeeping storage or
    // unwind. Charge before calling System and undo a failed reservation.
    fn reserve(&self, bytes: usize) -> bool {
        let mut used = self.live.load(SeqCst);
        loop {
            let Some(next) = used.checked_add(bytes) else {
                return false;
            };
            if next > self.cap.load(SeqCst) {
                return false;
            }
            match self.live.compare_exchange_weak(used, next, SeqCst, SeqCst) {
                Ok(_) => {
                    // A restriction may have landed between the first check
                    // and this charge. Never pass that reservation to System.
                    if next <= self.cap.load(SeqCst) {
                        return true;
                    }
                    self.release(bytes);
                    return false;
                }
                Err(actual) => used = actual,
            }
        }
    }

    fn release(&self, bytes: usize) {
        self.live.fetch_sub(bytes, SeqCst);
    }
}

// SAFETY: only System creates and frees blocks. It receives the caller's exact
// layout. The default realloc allocates before releasing the old block so both
// are charged during a copy. A failed allocation returns null unchanged.
unsafe impl GlobalAlloc for Budget {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        if !self.reserve(layout.size()) {
            return ptr::null_mut();
        }
        // SAFETY: the caller supplied a valid nonzero allocation layout.
        let block = unsafe { System.alloc(layout) };
        if block.is_null() {
            self.release(layout.size());
        }
        block
    }

    unsafe fn dealloc(&self, block: *mut u8, layout: Layout) {
        // SAFETY: this block was allocated by System with this layout.
        unsafe { System.dealloc(block, layout) };
        self.release(layout.size());
    }
}

#[global_allocator]
static HEAP: Budget = Budget::new();

fn parts(limit: usize) -> (usize, usize) {
    // Keep 1/8 unassigned. The OS and watchdog checks still apply.
    (limit / 8 * 6, limit / 8)
}

pub(super) fn restrict(limit: usize) -> Result<()> {
    let (rust, sqlite) = parts(limit);
    HEAP.restrict(rust)?;
    let db = Connection::open_in_memory().map_err(|_| Failure::Unavailable)?;
    let set: usize = db
        .pragma_update_and_check(None, "hard_heap_limit", sqlite, |row| row.get(0))
        .map_err(|_| Failure::Unavailable)?;
    if set != sqlite || set == 0 {
        return Err(Failure::Limit);
    }
    Ok(())
}

pub(super) fn verify(limit: usize) -> Result<(usize, usize)> {
    let (rust, sqlite) = parts(limit);
    // Another connection must observe the same process-wide SQLite ceiling.
    let db = Connection::open_in_memory().map_err(|_| Failure::Unavailable)?;
    let actual: usize = db
        .pragma_query_value(None, "hard_heap_limit", |row| row.get(0))
        .map_err(|_| Failure::Unavailable)?;
    if actual != sqlite || HEAP.cap.load(SeqCst) != rust {
        return Err(Failure::Limit);
    }
    Ok((rust, sqlite))
}

pub(super) fn probe(limit: usize) -> Result<()> {
    let (rust, sqlite) = verify(limit)?;
    let mut bytes = Vec::<u8>::new();
    if bytes.try_reserve_exact(rust + 1).is_ok() {
        std::hint::black_box(bytes);
        return Err(Failure::Unavailable);
    }
    // The length of a bare zeroblob can be computed without allocating it.
    // Force SQLite itself to materialize an oversized expression.
    let db = Connection::open_in_memory().map_err(|_| Failure::Unavailable)?;
    let result = db.query_row("SELECT hex(zeroblob(?1))", [sqlite / 2 + 1], |_| Ok(()));
    if result.as_ref().err().and_then(|e| e.sqlite_error_code()) != Some(ErrorCode::OutOfMemory) {
        return Err(Failure::Unavailable);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn limits_charge_overlap_and_cannot_be_raised() {
        let pool = Budget::new();
        assert!(pool.reserve(8));
        assert!(pool.restrict(7).is_err());
        pool.restrict(16).unwrap();
        assert!(pool.reserve(8));
        assert!(!pool.reserve(1));
        pool.release(8);
        pool.restrict(32).unwrap();
        assert!(!pool.reserve(9));
        assert!(!pool.reserve(usize::MAX));
        assert!(pool.reserve(8));
        assert_eq!(parts(128 << 20), (96 << 20, 16 << 20));
    }
}
