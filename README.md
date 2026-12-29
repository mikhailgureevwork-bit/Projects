# Network engineering & telecom

I repurposed an industrial Raspberry Pi gateway to monitor my Cisco C891. When the Pi lost SSH access after a reboot, I traced the problem through the DHCP pool, return path, firewall zones and NAT settings. I’m looking for network engineering and telecommunications roles.

[Monitoring case study](homelab/monitoring/README.md) · [Cisco troubleshooting record](homelab/firewalls/README.md) · [All exercise results](RESULTS.md)

[![Prometheus snapshot showing three targets up and their scrape durations](homelab/monitoring/targets.svg)](homelab/monitoring/README.md)

## My home lab

| Project | Evidence | Try it |
|---|---|---|
| [Raspberry Pi, SNMP and Prometheus](homelab/monitoring/README.md) | Retrieved interface counters and verified three healthy scrape targets. | [Simulate a link fault](homelab/monitoring/DEMO.md) |
| [Cisco C891, VLANs and zone-based firewalls](homelab/firewalls/README.md) | Found a missing DHCP gateway and two gaps in the lab VLAN’s NAT configuration. | [Check 15 example traffic flows](homelab/firewalls/README.md#a-proposed-policy-that-can-be-tested-offline) |

The case studies summarise observations from my own equipment. The runnable exercises use **synthetic data** so they can be repeated without access to my network.

## Three engineering exercises

| Question | Finding |
|---|---|
| [Where does traffic go if both WAN links fail?](projects/routing/README.md) | A discard route keeps traffic for the remote site off the internet default route. |
| [Can 50 arrivals still mean a missing voice packet?](projects/voice/README.md) | Yes. A duplicate masks one gap. There are 49 unique sequence numbers in a span of 50. |
| [Can a 12 km fibre path support a 1:64 split?](projects/fibre/README.md) | With these optics the upstream path misses the reserve by 2 dB. A 1:32 split passes in both directions. |

### A closer look at voice traffic

[![Synthetic voice traces. Peak jitter rises from 1.45 ms to 7.79 ms.](projects/voice/jitter.svg)](projects/voice/README.md)

A final reading of **4.50 ms** hides an earlier **7.79 ms** peak. The [packet-by-packet analysis](projects/voice/README.md) explains the calculation and what a single capture can tell us.

## Reproduce the results

[Read all five example outputs](RESULTS.md) directly on GitHub, or run these commands from the repository folder with Python 3.10 or later. No extra packages or hardware are needed.

```sh
python lab.py
python -m unittest discover -s tests -v
```

Use `python3` on macOS or Linux, or `py` on Windows, if that is how Python is installed. To run one example, use `python lab.py voice`. The other choices are `monitoring`, `firewalls`, `routing` and `fibre`.

- [lab.py](lab.py) renders the report. [charts.py](charts.py) rebuilds the voice and fibre figures.
- [Tests](tests/) cover decisions, counter rollover, boundary conditions and consistency between the code, charts and published results.
- The default runs are offline. The [optional Prometheus demo](homelab/monitoring/DEMO.md) listens only on the local computer.
