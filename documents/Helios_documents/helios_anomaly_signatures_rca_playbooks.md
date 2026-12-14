# HELIOS / APEX Knowledge Base: Anomaly Signatures, Threshold Correlation, and RCA Playbooks

## Purpose
Reference material for mapping HELIOS / APEX anomaly detector outputs (`anomaly_score`, `threshold`, `affected_subsystem`) and multi-metric deviations into ranked root-cause hypotheses and safe diagnostic actions.

## Anomaly Correlation Rules

### Signature 1: Thermal Throttling & CPU Frequency Drop
- **Telemetry Pattern:**
  - `anomaly_score > threshold` in CPU/Thermal subsystem.
  - `/sys/class/thermal/thermal_zone*/temp` approaching passive/critical trip points.
  - `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq` drops significantly below baseline workload frequency while `/proc/loadavg` rises.
- **Ranked Hypotheses:**
  1. **High confidence:** Thermal governor throttling CPU frequency due to sustained compute/NPU workload or inadequate heatsink/airflow.
  2. **Medium confidence:** Thermal zone sensor misconfiguration or locked `powersave` governor in `/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor`.
- **Safe Read-Only Commands:**
  ```bash
  for z in /sys/class/thermal/thermal_zone*; do [ -r "$z/type" ] && printf '%s (%s): %s\n' "$z" "$(cat "$z/type")" "$(cat "$z/temp" 2>/dev/null)"; done
  for c in /sys/devices/system/cpu/cpu*/cpufreq; do [ -r "$c/scaling_cur_freq" ] && printf '%s: gov=%s cur=%s max=%s\n' "$c" "$(cat "$c/scaling_governor")" "$(cat "$c/scaling_cur_freq")" "$(cat "$c/scaling_max_freq")"; done
  ```

### Signature 2: Interrupt Storm or Driver Probe Deferral Loop
- **Telemetry Pattern:**
  - Sudden spike in interrupt delta rate in `/proc/interrupts` for a specific IRQ line, or high `%si` (softirq) / `%hi` (hardirq) CPU time in `/proc/stat`.
  - Repeated `probe deferral` or bus timeout entries in `dmesg -T`.
- **Ranked Hypotheses:**
  1. **High confidence:** Peripheral asserting a level-triggered interrupt continuously because the driver failed to clear the hardware status register or lost bus communication (I2C/SPI timeout).
  2. **Medium confidence:** Missing supplier regulator/clock/pinctrl preventing dependent peripheral initialization.
- **Safe Read-Only Commands:**
  ```bash
  cat /proc/interrupts
  cat /sys/kernel/debug/devices_deferred 2>/dev/null
  dmesg -T | grep -iE 'irq|nobody cared|defer|timeout|nack' | tail -n 50
  ```

### Signature 3: HELIOS Pipeline / Model Inference Drift or Schema Rejection
- **Telemetry Pattern:**
  - `runtime_live_ai.py` logs missing features, schema validation failures, or erratic `anomaly_score` jumps immediately after a BSP/kernel update.
- **Ranked Hypotheses:**
  1. **High confidence:** Kernel or driver update changed `/sys` or `/proc` metric paths, units (e.g., Celsius vs. millidegrees Celsius), or feature ordering relative to the scaler saved during `Edge_model.py` training.
  2. **Medium confidence:** Target workload differs from the healthy baseline profile used to calibrate the model threshold.
- **Safe Read-Only Commands:**
  - Verify active kernel release (`uname -r`), board revision, and collector status (`collection_status` and `error_message` fields in raw telemetry logs).
  - Confirm `trained_model.tflite`, scaler, and threshold artifact versions match the active feature schema.

## Chatbot Diagnostic Response Checklist
When answering an anomaly or fault query, HELIOS should always structure output as:
1. **Summary:** Concise statement of the observed deviation and primary affected subsystem.
2. **Observed Evidence:** Exact metrics, timestamps, and log signatures from the user or retrieved documents.
3. **Ranked Hypotheses:** Ordered by likelihood with supporting technical rationale.
4. **Confidence & Limitations:** State what cannot be confirmed without physical/hardware inspection or missing board/kernel metadata.
5. **Safe Next Commands:** Read-only `/proc`, `/sys`, `dmesg`, or `journalctl` commands to validate the top hypothesis.
6. **Information Still Needed:** Request board model/revision, `uname -r`, active DTB/image build ID, and workload state if omitted.