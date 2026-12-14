# systemd Services and Boot Diagnostics

## systemd overview
On many embedded Linux distributions, systemd is PID 1 and manages services, mounts, sockets, devices, and boot targets. Some systems use a different init system; verify before applying these commands.

## Service inspection
```bash
systemctl status my-service
systemctl is-enabled my-service
systemctl list-units --type=service --state=failed
journalctl -u my-service -b
journalctl -b -p warning
```

## Service unit example
```ini
[Unit]
Description=Example application
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/bin/example
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
```

After creating or changing a unit:
```bash
sudo systemctl daemon-reload
sudo systemctl enable --now example.service
```

## Boot analysis
```bash
systemd-analyze time
systemd-analyze blame
systemd-analyze critical-chain
journalctl -b
```

## Troubleshooting sequence
1. Check whether the unit exists and is enabled.
2. Inspect `systemctl status`.
3. Read the unit's journal from the current boot.
4. Check executable path, permissions, environment, and dependencies.
5. Validate ordering requirements; `After=` controls ordering but does not itself pull in another unit.
6. Restart only after understanding whether the service owns a critical function.

## Caution
`systemd-analyze blame` reports time spent starting units, not necessarily the true critical path. Use `critical-chain` and boot timestamps to understand dependencies.
