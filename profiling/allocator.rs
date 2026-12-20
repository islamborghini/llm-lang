// This allocator is appended only to the separate profiling builds.
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

struct ProfileAllocator;

#[global_allocator]
static ALLOCATOR: ProfileAllocator = ProfileAllocator;
static ALLOC: AtomicUsize = AtomicUsize::new(0);
static REALLOC: AtomicUsize = AtomicUsize::new(0);
static DEALLOC: AtomicUsize = AtomicUsize::new(0);
static REQUESTED: AtomicUsize = AtomicUsize::new(0);
static LIVE: AtomicUsize = AtomicUsize::new(0);
static PEAK: AtomicUsize = AtomicUsize::new(0);

fn profile_allocation(ptr: *mut u8, previous: usize, size: usize) -> *mut u8 {
    if !ptr.is_null() {
        let live = LIVE.fetch_add(size.wrapping_sub(previous), Relaxed);
        PEAK.fetch_max(live.wrapping_sub(previous) + size, Relaxed);
    }
    ptr
}

// Each method forwards the caller's allocation contract unchanged to System.
unsafe impl GlobalAlloc for ProfileAllocator {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOC.fetch_add(1, Relaxed);
        REQUESTED.fetch_add(layout.size(), Relaxed);
        profile_allocation(unsafe { System.alloc(layout) }, 0, layout.size())
    }

    unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {
        ALLOC.fetch_add(1, Relaxed);
        REQUESTED.fetch_add(layout.size(), Relaxed);
        profile_allocation(unsafe { System.alloc_zeroed(layout) }, 0, layout.size())
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, size: usize) -> *mut u8 {
        REALLOC.fetch_add(1, Relaxed);
        REQUESTED.fetch_add(size, Relaxed);
        profile_allocation(unsafe { System.realloc(ptr, layout, size) }, layout.size(), size)
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        DEALLOC.fetch_add(1, Relaxed);
        LIVE.fetch_sub(layout.size(), Relaxed);
        unsafe { System.dealloc(ptr, layout) };
    }
}

fn main() {
    profile_workload_main();
    eprintln!(
        "llm-allocator {} {} {} {} {} {}",
        ALLOC.load(Relaxed),
        REALLOC.load(Relaxed),
        DEALLOC.load(Relaxed),
        REQUESTED.load(Relaxed),
        PEAK.load(Relaxed),
        LIVE.load(Relaxed),
    );
}
