# Hospital SDN — Group 2

**SWDENET Midterm · Case C — Hospital / Medical Center**

This Mininet lab models a hospital with five OpenFlow 1.3 switches and 20 hosts. The demo covers link performance, Spanning Tree Protocol (STP) failover, and REST-based firewall controls for a simulated electronic health records (EHR) server.

[Watch or download the demo recording](../../releases/tag/midterm-demo)

## Team

| Member | Module | Contribution |
| --- | --- | --- |
| Datu Hadiz Hamza | 3A | Topology, link performance, and STP failover |
| Lancine Diare | 3B | REST telemetry, firewall controls, and timed quarantine |
| Annika | 1 and 2 | Architecture, OpenFlow analysis, documentation, and video |

## Architecture and topology

- **Application plane** — The Python console uses Ryu's Northbound REST API on `127.0.0.1:8080`.
- **Control plane** — Ryu handles OpenFlow 1.3 switching and translates flow changes into OpenFlow messages.
- **Data plane** — Mininet and Open vSwitch emulate the hospital network. The switches connect to Ryu on `127.0.0.1:6653`.

| Switch / DPID | Hospital zone | Hosts | Access link |
| --- | --- | --- | --- |
| `s1` / `1` | EHR data center | `ehr1`–`ehr4` | 100 Mbps, 2 ms |
| `s2` / `2` | Emergency room | `er1`–`er4` | 20 Mbps, 5 ms |
| `s3` / `3` | Diagnostics lab | `lab1`–`lab4` | 20 Mbps, 5 ms |
| `s4` / `4` | Pharmacy and billing | `pharm1`–`pharm4` | 20 Mbps, 5 ms |
| `s5` / `5` | Public waiting area | `wait1`–`wait4` | 5 Mbps, 20 ms |

All hosts share `10.10.0.0/24` in the lab. Each backbone link is configured at 100 Mbps with 2 ms delay. The extra `s2–s3` link provides an alternate path to the core. Check the elected root bridge and blocked port in each run.

## Run the lab

Use separate terminals in the same VM. The lab uses Mininet, Open vSwitch, Python 2.7, Ryu, `curl`, `iperf`, and `tcpdump`.

**Terminal 1 — Start Ryu**

```bash
ryu-manager --ofp-tcp-listen-port 6653 --wsapi-port 8080 \
  ryu.app.simple_switch_13 ryu.app.ofctl_rest
```

**Terminal 4 — Start a new capture before launching Mininet**

```bash
sudo tcpdump -i lo -s 0 -w hospital-sdn-live.pcap 'tcp port 6653'
```

**Terminal 2 — Start Mininet and wait for STP convergence**

```bash
sudo python2.7 midterm_topo.py
```

**Terminal 3 — Verify the five connected switches and launch the console**

```bash
curl -fsS http://127.0.0.1:8080/stats/switches
python2.7 midterm_sdn_app.py
```

## Demo checklist

1. **Topology and performance.** Run `nodes`, `net`, and `links` at the Mininet prompt. Compare ping RTT and `iperf` throughput from `er1` and `wait1` to `ehr1`.
2. **STP and failover.** Inspect each bridge with `sh ovs-appctl stp/show s1`, substituting the switch name as needed. With the direct `s1–s2` link forwarding, start an ER-to-EHR ping and run `link s1 s2 down`. Verify connectivity after convergence while that link is still down. Restore it with `link s1 s2 up`.
3. **OpenFlow analysis.** Open the PCAP in Wireshark and filter with `openflow_v4`. Inspect Hello, Features Reply, Packet-In, and Flow-Mod. Use `sh ovs-ofctl -O OpenFlow13 dump-flows s5` while the firewall rule is active.
4. **Telemetry and firewall.** Use menu option `1` for flow counts and port counters. In option `2`, block `10.10.0.17` (`wait1`) from reaching `10.10.0.1` (`ehr1`) on DPID `5`, with priority `10000` and timeout `0`. Confirm `er1` can still reach `ehr1`. Use option `3` with the same DPID and IP pair to lift the block.
5. **Automatic quarantine.** Confirm the `wait1` ingress port with `sh ovs-ofctl -O OpenFlow13 show s5`. Select option `4` with DPID `5`, the confirmed port, and the same IP pair. Show the alert, packet loss during the 15-second rule, and a successful ping after expiry.

## Repository files

| File | Purpose |
| --- | --- |
| [midterm_topo.py](midterm_topo.py) | Builds the five-switch topology, generates 20 hosts, and enables STP |
| [midterm_sdn_app.py](midterm_sdn_app.py) | Interactive REST console for telemetry, firewall rules, and quarantine |
| [midterm_capture.pcap](midterm_capture.pcap) | Recorded OpenFlow traffic for packet analysis |
| [er_failover.log](er_failover.log) | Raw ER-to-EHR ping output to compare with the link-down event shown in the video |
| [Demo recording](../../releases/tag/midterm-demo) | Recorded walkthrough and live test evidence |

[CC0 1.0 license](LICENSE)
