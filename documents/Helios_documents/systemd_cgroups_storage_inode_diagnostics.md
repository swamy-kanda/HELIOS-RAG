# HELIOS / APEX Knowledge Base: Systemd Services, Cgroup Throttling, and Storage/Filesystem Diagnostics

## Purpose
Reference material for HELIOS / APEX telemetry analysis and root-cause investigation covering `systemd` service failures, cgroup v2 resource throttling, filesystem read-only remounts, and inode depletion.

## 1. Systemd Service Health & Restart Loops

### Useful Read-Only Commands
```bash
systemctl --failed --no-pager
systemctl status <service-name> --no-pager
systemctl show <service-name> -p ActiveState,SubState,Result,ExecMainStatus,NRestarts
journalctl -u <service-name> -b --no-pager | tail -n 150
systemd-analyze blame | head -n 20
```

### Common Failure Patterns
- **Restart Loop (`StartLimitHit` / `NRestarts` climbing):** Service exits repeatedly due to missing `/dev` node, configuration error, dependency race, or killed child process.
- **Dependency Ordering Failure:** Service starts before a required mount point, network interface, or driver node is ready.
- **Watchdog Timeout (`Result=watchdog`):** Service failed to send `sd_notify("WATCHDOG=1")` within `WatchdogSec` due to CPU starvation, I/O stall, or deadlock.

## 2. Cgroup v2 CPU and Memory Throttling

### Telemetry Sources
- **CPU Cgroup Stats:** `/sys/fs/cgroup/<slice>/<service>/cpu.stat` (or root `/sys/fs/cgroup/cpu.stat`). Key metrics: `usage_usec`, `nr_periods`, `nr_throttled`, `throttled_usec`.
- **Memory Cgroup Stats:** `/sys/fs/cgroup/<slice>/<service>/memory.current`, `memory.max`, `memory.high`, and `memory.events` (`low`, `high`, `max`, `oom`, `oom_kill`).

### Useful Read-Only Commands
```bash
systemd-cgtop -n 1
cat /sys/fs/cgroup/cpu.stat
find /sys/fs/cgroup -maxdepth 3 -name "cpu.stat" -exec grep -H "nr_throttled" {} + 2>/dev/null
find /sys/fs/cgroup -maxdepth 3 -name "memory.events" -exec grep -H "oom" {} + 2>/dev/null
```

### Interpretation Rules
- Compute throttle ratio as `nr_throttled / nr_periods` over a fixed sampling window rather than reading cumulative counters since boot.
- Rising `high` or `max` counters in `memory.events` indicate the service is hitting its cgroup memory ceiling and experiencing forced reclaim even if system-wide RAM is available.

## 3. Storage, Filesystem Corruption, and Inode Depletion

### Useful Read-Only Commands
```bash
df -h
df -i
mount | grep -E 'ext4|f2fs|squashfs|overlay|vfat'
cat /proc/mounts
dmesg -T | grep -iE 'ext4|f2fs|mmcblk|nvme|blk_update_request|i/o error|remount|journal'
journalctl --disk-usage
```

### Common Failure Patterns
- **Inode Depletion (`df -i` shows 100% `IUse%` while `df -h` shows free blocks):**
  - **Symptoms:** Applications fail with `ENOSPC` ("No space left on device") when creating temporary files, sockets, or logs despite gigabytes of free disk space.
  - **Hypotheses:** Millions of tiny files accumulating in `/tmp`, `/var/log`, spool directories, or telemetry buffer folders.
  - **Safe Next Checks:** Identify directories with the highest file counts using read-only traversal:
    ```bash
    find /var /tmp -xdev -printf '%h\n' 2>/dev/null | sort | uniq -c | sort -rn | head -n 15
    ```
- **Read-Only Filesystem Remount (`ro` in `/proc/mounts`):**
  - **Symptoms:** Writes fail with `EROFS` ("Read-only file system").
  - **Hypotheses:** Underlying eMMC/SD/NVMe media I/O error (`blk_update_request: I/O error`), power loss during write, or `ext4` metadata inconsistency triggering `errors=remount-ro`.
  - **Safe Next Checks:** Inspect `dmesg -T` for the earliest block-layer or `EXT4-fs error` message before remount occurred.

## Interpretation Cautions
- Never run `fsck` on a mounted read-write filesystem; doing so causes severe metadata corruption.
- Distinguish between transient application write errors caused by a `ro` remount and permanent storage hardware wear.