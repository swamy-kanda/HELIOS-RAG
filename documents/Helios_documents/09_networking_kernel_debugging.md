# Linux Kernel Networking Debugging

## 1. Establish the network state

```sh
ip -details link
ip addr
ip route
ip neigh
ss -s
```

Check link state, address assignment, routes, neighbour resolution, and socket states before investigating deeper kernel paths.

## 2. Kernel and driver messages

```sh
dmesg -T | grep -iE 'net|eth|wlan|firmware|link|timeout|reset'
```

Look for firmware load failures, PHY negotiation errors, queue timeouts, watchdog resets, and interface resets.

## 3. Interface counters

```sh
ip -s link show
cat /proc/net/dev
ethtool -S eth0 2>/dev/null
```

Compare counters before and after a controlled test. CRC, drop, timeout, and carrier counters point to different fault areas.

## 4. Packet capture

If `tcpdump` is available:

```sh
tcpdump -ni eth0 -s 0 -w /tmp/network-debug.pcap
```

Capture only with authorization. Packet captures can contain credentials or private user data; protect and delete them according to policy.

## 5. Kernel networking tools

Depending on build configuration and installed packages:
- `nstat` for protocol statistics;
- `ss` for socket state;
- `tc` for traffic control;
- `ethtool` for NIC diagnostics;
- `dropwatch` for packet-drop locations;
- ftrace/perf for deeper tracing.

## 6. Common fault domains

- PHY/link negotiation;
- MAC or bus driver;
- DMA ring exhaustion;
- interrupt moderation or IRQ handling;
- NAPI polling;
- packet filtering and routing;
- socket/application behaviour;
- firmware or power-management transitions.

## 7. Triage sequence

1. Does the interface exist?
2. Is carrier/link up?
3. Is the address correct?
4. Is the route correct?
5. Does neighbour resolution work?
6. Can the host reach its gateway?
7. Are packets seen on the interface?
8. Are RX/TX counters increasing or errors accumulating?
9. Do kernel logs show resets, timeouts, or firmware errors?
