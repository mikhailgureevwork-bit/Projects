# Lab results

[Portfolio](README.md) / Synthetic examples only. Reproduce with `python lab.py` from the repository root.

## Prometheus link signals

[Method and inputs](homelab/monitoring/README.md) &middot; `python lab.py monitoring`

These are exporter payloads. Prometheus adds its own up metric when scraping.

**healthy**

```text
# HELP lab_link_up Synthetic link state, 1 for up and 0 for down.
# TYPE lab_link_up gauge
lab_link_up{link="access"} 1
lab_link_up{link="uplink"} 1
```

**uplink-down**

```text
# HELP lab_link_up Synthetic link state, 1 for up and 0 for down.
# TYPE lab_link_up gauge
lab_link_up{link="access"} 1
lab_link_up{link="uplink"} 0
```

## Firewall policy

[Method and inputs](homelab/firewalls/README.md) &middot; `python lab.py firewalls`

Only the example policy is evaluated. No traffic is sent.

| From | To | Service | Expected | Actual | Rule | Test |
|---|---|---|---|---|---|---|
| monitor | lab | tcp/9100 | allow | allow | M01 | PASS |
| monitor | lab | udp/9100 | deny | deny | default | PASS |
| monitor | lab | tcp/22 | deny | deny | default | PASS |
| lab | monitor | tcp/9090 | deny | deny | default | PASS |
| lab | personal | tcp/445 | deny | deny | B01 | PASS |
| lab | personal | udp/53 | deny | deny | B01 | PASS |
| personal | lab | tcp/22 | allow | allow | A01 | PASS |
| personal | lab | tcp/443 | deny | deny | B02 | PASS |
| lab | resolver | tcp/53 | allow | allow | D02 | PASS |
| lab | resolver | udp/53 | allow | allow | D01 | PASS |
| personal | resolver | tcp/53 | allow | allow | D04 | PASS |
| personal | resolver | udp/53 | allow | allow | D03 | PASS |
| lab | resolver | tcp/443 | deny | deny | default | PASS |
| outside | personal | tcp/3389 | deny | deny | default | PASS |
| outside | lab | tcp/9100 | deny | deny | default | PASS |

## WAN failover

[Method and inputs](projects/routing/README.md) &middot; `python lab.py routing`

The default route stays available in every scenario.

| Unavailable | Destination | Match | Distance | Action |
|---|---|---|---:|---|
| None | 198.51.100.42 | 198.51.100.0/24 | 1 | wan-a |
| None | 203.0.113.5 | 0.0.0.0/0 | 1 | internet |
| wan-a | 198.51.100.42 | 198.51.100.0/24 | 200 | wan-b |
| wan-a | 203.0.113.5 | 0.0.0.0/0 | 1 | internet |
| wan-a and wan-b | 198.51.100.42 | 198.51.100.0/24 | 250 | discard |
| wan-a and wan-b | 203.0.113.5 | 0.0.0.0/0 | 1 | internet |

## Voice over IP

[Method and inputs](projects/voice/README.md) &middot; `python lab.py voice`

J is the smoothed interarrival jitter. Gap rate is measured over the observed span.

| Stream | Unique / span | Missing | Gap rate | Duplicates | Reordered | Peak J | Final J |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 50 / 50 | 0 | 0.0% | 0 | 0 | 1.45 ms | 1.34 ms |
| impaired | 49 / 50 | 1 | 2.0% | 1 | 1 | 7.79 ms | 4.50 ms |

## Fibre link budget

[Method and inputs](projects/fibre/README.md) &middot; `python lab.py fibre`

Spare includes a 3 dB reserve. A negative value in either margin fails the design.

| Design | Direction | Loss range (dB) | Rx range (dBm) | Spare (dB) | Overload headroom (dB) | Decision |
|---|---|---:|---:|---:|---:|---|
| 1:32 | Downstream | 18.44 to 22.80 | -20.80 to -13.44 | 3.20 | 5.44 | PASS |
| 1:32 | Upstream | 19.64 to 24.00 | -23.00 to -15.64 | 1.00 | 7.64 | PASS |
| 1:64 | Downstream | 21.44 to 25.80 | -23.80 to -16.44 | 0.20 | 8.44 | PASS |
| 1:64 | Upstream | 22.64 to 27.00 | -26.00 to -18.64 | -2.00 | 10.64 | LOW MARGIN |
| Bench | Downstream | 0.44 to 1.05 | 0.95 to 4.56 | 24.95 | -12.56 | OVERLOAD |
| Bench | Upstream | 0.46 to 1.07 | -0.07 to 3.54 | 23.93 | -11.54 | OVERLOAD |
