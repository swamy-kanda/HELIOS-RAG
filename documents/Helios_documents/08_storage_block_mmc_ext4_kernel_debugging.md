# Storage, Block Layer, MMC and ext4 Kernel Debugging

## 1. Identify storage topology

```sh
lsblk -o NAME,MAJ:MIN,SIZE,TYPE,FSTYPE,MOUNTPOINTS
cat /proc/partitions
dmesg -T | grep -iE 'mmc|sdhci|ext4|I/O error|timeout|reset'
```

Record device, partition, filesystem, mount options, and whether the storage is removable or soldered down.

## 2. Block-layer symptoms

Look for:
- request timeouts;
- I/O errors;
- command queue issues;
- controller resets;
- slow flush/fsync;
- queue saturation;
- device disappearance.

Where available:
```sh
cat /sys/block/mmcblk0/stat
cat /sys/block/mmcblk0/queue/scheduler
```

Replace `mmcblk0` with the actual device. Block statistics are cumulative; compare deltas over a known interval.

## 3. MMC/SDHCI debugging

Capture controller and card messages:

```sh
dmesg -T | grep -iE 'mmc|sdhci|card|tuning|voltage|timeout|crc'
```

Possible causes include signal integrity, power/voltage instability, clock/timing configuration, DT pinctrl, controller driver defects, card/media failure, or suspend/resume sequencing.

## 4. ext4 errors

```sh
dmesg -T | grep -i ext4
findmnt -t ext4
```

Do not run `fsck` on a mounted writable filesystem. For repair, use a controlled maintenance or recovery environment with the filesystem unmounted and a verified backup.

## 5. I/O latency tracing

If block tracepoints and tracefs are available, inspect events under:

```sh
/sys/kernel/tracing/events/block/
```

Use a short, filtered capture. Correlate request issue/completion timestamps with application `fsync()` or write latency.

## 6. Embedded root filesystem considerations

For eMMC-based rootfs, monitor:
- filesystem free space and inode availability;
- writeback and dirty-page behaviour;
- journal activity;
- read/write errors and timeouts;
- storage temperature and power integrity where measurable;
- OTA update and rollback behaviour.

Avoid making wear or health conclusions from generic block counters alone; use vendor-supported health data where available.
