# HELIOS Kernel Debugging Knowledge Pack

This pack contains 12 Markdown reference documents for Linux kernel and embedded Linux debugging.

## Contents
- `01_kernel_debugging_fundamentals.md`
- `02_dmesg_journalctl_pstore_crash_logs.md`
- `03_kernel_panic_oops_lockups.md`
- `04_device_tree_driver_probe_debugging.md`
- `05_driver_debugging_irq_workqueue_dma.md`
- `06_memory_leaks_slab_oom_page_faults.md`
- `07_scheduler_rcu_deadlock_latency_debugging.md`
- `08_storage_block_mmc_ext4_kernel_debugging.md`
- `09_networking_kernel_debugging.md`
- `10_ftrace_perf_dynamic_debug_debugfs.md`
- `11_yocto_kernel_debug_build_workflow.md`
- `12_kernel_debug_case_studies_and_rca_template.md`

## Ingestion
Copy the Markdown files into the configured HELIOS RAG document directory:
`documents/Helios_documents/`

Then run from the HELIOS_RAG project root:
```bash
source rag_env/bin/activate
python update_vector_db.py
```

## Notes
- These are general technical reference notes, not vendor-specific manuals.
- Kernel options and debug interfaces vary by kernel version, architecture, BSP, and configuration.
- Preserve matching build artifacts and logs when debugging crashes.
- Use tracing and intrusive debug options only in a controlled development environment.
