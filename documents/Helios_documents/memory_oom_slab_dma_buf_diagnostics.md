# HELIOS / APEX Knowledge Base: Memory, OOM, Slab, and DMA-BUF Diagnostics

## Purpose
Reference material for HELIOS / APEX telemetry analysis, RAG retrieval, and embedded Linux root-cause investigation covering memory exhaustion, Out-Of-Memory (OOM) events, kernel slab growth, and DMA-BUF leaks.

## Core Memory Subsystems and Telemetry Sources
- **Virtual Memory & Page Reclaim:** Exposed via `/proc/meminfo` and `/proc/vmstat`. Tracks `MemTotal`, `MemAvailable`, `AnonPages`, `Cached`, `Buffers`, `PageTables`, and `SwapFree`.
- **Buddy Allocator & Fragmentation:** Exposed via `/proc/buddyinfo` and `/proc/pagetypeinfo`. High-order allocation failures indicate physical memory fragmentation even when total free RAM appears adequate.
- **Pressure Stall Information (PSI):** Exposed via `/proc/pressure/memory` (`some` and `full` averages over 10s, 60s, and 300s). Rising `full` stall percentages indicate tasks are blocked waiting on memory reclaim.
- **Kernel Slab Allocator:** Exposed via `/proc/slabinfo` and `slabtop`. Tracks kernel object caches such as `kmalloc-*`, `dentry`, `inode_cache`, `task_struct`, and `skbuff_head_cache`.
- **DMA-BUF Subsystem:** Exposed via `/sys/kernel/debug/dma_buf/bufinfo` (requires `debugfs` mounted at `/sys/kernel/debug`). Tracks exported zero-copy buffers shared across camera, video, display, and NPU/GPU drivers.

## Useful Read-Only Diagnostic Commands
```bash
cat /proc/meminfo
cat /proc/vmstat | grep -E 'pgfault|pgmajfault|oom_kill|allocstall'
cat /proc/buddyinfo
cat /proc/pressure/memory
slabtop -o -s c | head -n 25
grep -E '^(kmalloc|dentry|inode_cache|task_struct|skbuff)' /proc/slabinfo
cat /sys/kernel/debug/dma_buf/bufinfo 2>/dev/null
dmesg -T | grep -iE 'oom|killed process|out of memory|page allocation failure|dma_buf'
```

## Common Failure Patterns and Root-Cause Hypotheses

### 1. User-Space Memory Leak or Unbounded Buffer Growth
- **Observed Evidence:** Steady decline in `MemAvailable`, rising `AnonPages` or `Shmem` in `/proc/meminfo`, increasing `/proc/pressure/memory` stalls, and eventual `Out of memory: Killed process` entries in `dmesg -T`.
- **Hypotheses:** Application heap leak, unclosed shared memory segments, or frame queue buildup in multimedia/inference pipelines.
- **Safe Next Checks:**
  - Inspect per-process RSS and OOM scores:
    ```bash
    ps -eo pid,comm,rss,vsz --sort=-rss | head -n 15
    for p in /proc/[0-9]*; do [ -r "$p/oom_score" ] && printf '%s %s\n' "$(cat "$p/oom_score")" "$p"; done | sort -rn | head -n 10
    ```
  - Compare `MemAvailable` and process RSS across baseline and workload runs.

### 2. Kernel Slab Cache Leak
- **Observed Evidence:** `Slab` and `SUnreclaim` grow continuously in `/proc/meminfo` while user-space RSS remains flat.
- **Hypotheses:** Driver or kernel subsystem failing to free allocated objects (`kmalloc-*`), excessive negative dentry caching, or leaked socket/file structures.
- **Safe Next Checks:**
  - Capture two `slabtop -o -s c` snapshots separated by a fixed workload interval (e.g., 60 seconds) and compare active object counts (`ACTIVE`) and total cache size (`CACHE SIZE`).
  - Correlate growing slab cache names with recently active drivers in `lsmod` and `dmesg -T`.

### 3. DMA-BUF Zero-Copy Buffer Leak
- **Observed Evidence:** `MemAvailable` drops over time without a corresponding rise in user-space RSS or `SUnreclaim`; `/sys/kernel/debug/dma_buf/bufinfo` shows rising buffer object counts and total exported bytes.
- **Hypotheses:** User-space process failing to `close()` exported `dma_buf` file descriptors, or a multimedia/hardware accelerator driver retaining buffer references after pipeline stop/error.
- **Safe Next Checks:**
  - Check open `anon_inode:dmabuf` file descriptors per process:
    ```bash
    ls -l /proc/[0-9]*/fd 2>/dev/null | grep -i dmabuf | head -n 30
    ```
  - Record exporter name, buffer size, and attachment count from `/sys/kernel/debug/dma_buf/bufinfo`.

### 4. High-Order Page Allocation Failure (Fragmentation)
- **Observed Evidence:** Kernel warnings (`page allocation failure: order:N`) in `dmesg -T` even though `MemFree` is non-zero.
- **Hypotheses:** External physical memory fragmentation preventing contiguous allocations for DMA or driver rings.
- **Safe Next Checks:**
  - Inspect `/proc/buddyinfo` columns from left (order 0 = 4 KB) to right (higher orders) to confirm depletion of higher-order page blocks.

## Interpretation Cautions
- A high `Cached` value in `/proc/meminfo` is normal Linux page cache behavior and is reclaimable; evaluate `MemAvailable` rather than `MemFree` alone.
- Do not modify `/proc/sys/vm/drop_caches`, `oom_score_adj`, or `panic_on_oom` on a target until baseline telemetry and crash logs are preserved.
- `debugfs` (`/sys/kernel/debug/dma_buf/bufinfo`) may be disabled or restricted in production kernel builds.