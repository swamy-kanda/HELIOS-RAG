# Linux Storage, ext4, and Block I/O Diagnostics

## Storage stack
Applications issue file operations through the VFS. A filesystem such as ext4 translates them into filesystem operations and block I/O. The block layer schedules requests for the underlying storage device.

## Identify devices and mounts
```bash
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS,ROTA,RO
findmnt
df -hT
df -i
blkid
```

## I/O statistics
```bash
cat /proc/diskstats
iostat -xz 1
```
`iostat` is provided by the `sysstat` package on many distributions. Block-device counters are cumulative; calculate deltas over time. Interpret utilization and latency together and account for device type and workload.

## Kernel and filesystem errors
```bash
dmesg -T | grep -iE 'ext4|I/O error|buffer I/O|mmc|nvme|timeout|reset'
journalctl -k -b
```

## Common symptoms
- `No space left on device`: check both data blocks (`df -h`) and inodes (`df -i`).
- Read-only remount: inspect preceding filesystem or block-device errors; do not immediately force a remount read-write.
- Slow writes: investigate device latency, queueing, writeback, filesystem activity, and workload.
- I/O timeout: inspect controller/device logs, power, cabling, and hardware-specific diagnostics.

## Filesystem repair safety
Do not run `fsck` on a mounted read-write filesystem. Follow the filesystem and vendor recovery procedure, back up important data, and verify the correct partition before repair. Never assume a device path such as `/dev/mmcblk2p2` is the same on every board.
