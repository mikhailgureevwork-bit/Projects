[Portfolio](../../README.md) / Home lab 01

# Monitoring a Cisco C891 with a repurposed Raspberry Pi

I replaced the original software on a Raspberry Pi–based industrial IoT gateway and used it as a monitoring host on my lab VLAN. I wanted to see how individual router interfaces behave over time without logging into the router for each reading.

**Result.** I retrieved interface counters from the C891 over SNMP and confirmed that Prometheus could scrape the router, the Pi and Prometheus itself. The three jobs each had one healthy target at the time of the check.

## How the readings reach Prometheus

```mermaid
flowchart TD
    P["Prometheus on the Pi"] -->|"HTTP request for router metrics"| X["SNMP exporter on the Pi"]
    X -->|"SNMP read"| R["Cisco C891 interface counters"]
    P -->|"Host metrics"| N["Node exporter on the Pi"]
    P -->|"Collector metrics"| S["Prometheus metrics endpoint"]
    G["Proposed Grafana dashboard"] -.->|"PromQL queries"| P
```

Arrows follow requests. Responses travel back to the requester. The SNMP exporter translates router counters into metrics Prometheus can store. The Node exporter reports on the Linux host. The third job lets Prometheus monitor its own operation.

The [example scrape job](snmp-scrape.example.yml) shows how the label mapping works. Prometheus passes the router address to the exporter as a target parameter, keeps it as the instance label, then sends the actual HTTP request to the local exporter. The file uses a documentation address and a fictional authentication profile. Credentials belong in the private exporter configuration.

## What I verified

| Check | Evidence from the lab | What it establishes |
|---|---|---|
| Router access | A system description query returned Cisco IOS information. | A direct SNMP read worked from the Pi. |
| Interface collection | The exporter returned `ifHCInOctets` counters with interface names and indices. | The exporter could fetch and translate interface data. |
| Periodic collection | Three targets reported UP in Prometheus. | The latest scrape succeeded for each target. |

![Three successful scrapes. Router 147.5 ms, Pi host 212.7 ms and Prometheus 29.11 ms.](targets.svg)

The timings above come from one target-status snapshot. They measure collection duration. Network latency and long-term availability require separate measurements. Addresses, device identifiers, authentication details and firmware versions are omitted.

## Two problems I worked through

**The Pi lost reachability after reboot.** The router could reach the Pi locally, but the DHCP pool omitted a gateway. Once the default route appeared, external tests still failed. I then compared the firewall policy with the NAT configuration. The [C891 troubleshooting record](../firewalls/README.md) explains the separate faults.

**A successful SNMP query did not give me a working exporter.** The installed exporter configuration was only five lines long and lacked the expected authentication and interface definitions. I checked the exporter version, used a matching configuration and verified that the interface module returned counters before checking Prometheus.

## Turning counters into a traffic graph

An octet is eight bits. A cumulative interface counter alone cannot tell me the current throughput. This example estimates average inbound bits per second per interface over five minutes, allowing for counter resets.

```promql
8 * rate(ifHCInOctets{job="c891"}[5m])
```

For example, an increase of 75 million octets over 300 seconds corresponds to 2 Mbit/s on average. This is a worked example. Interface counters alone cannot identify which applications generated that traffic.

| Question | PromQL |
|---|---|
| Is the router scrape succeeding? | `up{job="c891"}` |
| How long does collection take? | `scrape_duration_seconds{job="c891"}` |
| What is the outbound rate in bits/s? | `8 * rate(ifHCOutOctets{job="c891"}[5m])` |
| How much space is available on the Pi root volume? | `node_filesystem_avail_bytes{job="node",mountpoint="/"}` |

## Storage constraint and next step

After installing Grafana, the 6.7 GiB root filesystem reached 100% usage. A later check showed 97% used with 224 MiB available. Dashboard access remained unverified. On a small host I would keep the collector close to the router and run Grafana on a separate machine with more storage. A retention setting alone cannot guarantee enough space for active writes and the write-ahead log.

The [four-panel Grafana dashboard](c891-dashboard.json) is a new template for this project. It has not been validated on the original device. In Grafana, import the JSON and choose a Prometheus data source with the jobs shown above. Check that the selected time window includes samples and that the job names, interface labels and mount point match the local setup. The template contains no connection credentials.

## Reproduce the monitoring decisions

The [local exporter and alerts exercise](DEMO.md) works without a Cisco device. It uses synthetic data to distinguish a failed scrape from a link reporting down. This is separate from the real SNMP collection above.

**References** · [SNMP exporter](https://github.com/prometheus/snmp_exporter) · [PromQL rate](https://prometheus.io/docs/prometheus/latest/querying/functions/#rate) · [Storage](https://prometheus.io/docs/prometheus/latest/storage/) · [Grafana dashboard import](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/import-dashboards/)
