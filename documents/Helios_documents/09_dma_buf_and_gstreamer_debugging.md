# DMA-BUF and GStreamer Debugging

## DMA-BUF concept
DMA-BUF is a Linux kernel framework for sharing buffers between device drivers and subsystems. It can support efficient sharing between camera, video, display, and accelerator components without unnecessary copies. Correct synchronization, lifetime management, and importer/exporter compatibility are essential.

## GStreamer overview
A GStreamer pipeline is a graph of elements connected by pads. Sources produce buffers; transforms process them; sinks consume them. Caps negotiation determines compatible media formats and memory features.

## Useful commands
```bash
gst-inspect-1.0 <element>
gst-launch-1.0 -v <pipeline>
```

For more detailed logs:
```bash
GST_DEBUG=2 gst-launch-1.0 -v <pipeline>
```
Increase debug levels selectively for a noisy pipeline.

## Troubleshooting
- Element not found: verify the plugin is installed and visible in `GST_PLUGIN_PATH`.
- Caps negotiation failure: inspect negotiated caps and formats at each link.
- Buffer allocation failure: check allocator support, memory type, and downstream requirements.
- DMA-BUF import failure: check format/modifier support, device compatibility, and buffer lifetime.
- Pipeline stalls: inspect state transitions, queue levels, timestamps, and element logs.

## Diagnostic caution
DMA-BUF behavior is hardware- and driver-dependent. Do not assume every element supports DMA-BUF or that zero-copy is guaranteed. Confirm using verbose pipeline output and platform-specific documentation.
