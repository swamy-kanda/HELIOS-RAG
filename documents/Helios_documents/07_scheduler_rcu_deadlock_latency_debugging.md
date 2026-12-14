# Scheduler, RCU, Deadlock and Kernel Latency Debugging

## 1. Scheduler symptoms

Examples include a task not getting CPU time, high run-queue latency, CPU saturation, and unexpected priority inversion.

```sh
top -H
ps -eLo pid,tid,cls,rtprio,pri,psr,stat,comm
cat /proc/loadavg
cat /proc/schedstat 2>/dev/null
```

Tools such as `perf sched` and ftrace may provide deeper analysis when supported.

## 2. Distinguish CPU saturation from blocked tasks

- High CPU use: task is runnable and consuming CPU.
- Blocked task: task waits for I/O, lock, or another event.
- High load average can include tasks in uninterruptible sleep; it is not simply CPU utilization.

Inspect task states and kernel stacks where permitted:

```sh
ps -eLo pid,tid,stat,wchan:32,comm
```

## 3. RCU stalls

RCU stall warnings can indicate a CPU failing to pass through a quiescent state, long non-preemptible sections, interrupt/softirq problems, or a CPU that is not making progress.

Capture the complete warning, CPU identifiers, stack traces, kernel config, and workload. Do not treat an RCU warning as proof that RCU itself is defective.

## 4. Lockdep and deadlocks

Lockdep can report lock-order inversions and recursive locking. Preserve the full report and identify the lock acquisition paths.

Common causes:
- inconsistent lock ordering;
- sleeping while holding a spinlock;
- waiting for completion while holding a required lock;
- callback re-entry;
- teardown racing with active operations.

## 5. ftrace

When enabled and mounted:

```sh
mount -t tracefs tracefs /sys/kernel/tracing 2>/dev/null
ls /sys/kernel/tracing/
```

Inspect available tracers and events before enabling them. Tracing can create overhead and large logs. Prefer a narrow event filter and short capture window.

## 6. PSI

If Pressure Stall Information is enabled:

```sh
cat /proc/pressure/cpu
cat /proc/pressure/memory
cat /proc/pressure/io
```

PSI reports time tasks spend stalled due to resource pressure. If `/proc/pressure` is absent, check kernel configuration and boot parameters; do not assume the subsystem is available.

## 7. Investigation checklist

- Which process/thread is affected?
- Is it runnable, sleeping, or blocked?
- Which CPU is involved?
- Is there an IRQ/softirq storm?
- Is a lock held indefinitely?
- Are RCU stall messages present?
- Does the issue begin after suspend/resume or CPU frequency changes?
- Does a trace show long critical sections?
