[Monitoring case study](README.md) / Offline example

# When the link goes quiet

## Separating two failure modes

Prometheus collects metrics by requesting them from an endpoint. This request is called a **scrape**. A working endpoint can report a failed link. If the endpoint stops responding, the collector loses visibility into that link.

This is a stand-alone reconstruction of the monitoring logic. The exporter below serves simulated measurements on one computer. The device software and the original network layout remain private.

```mermaid
flowchart TD
    A["Prometheus attempts a scrape"] --> B{"Did it succeed?"}
    B -->|No| C["Check the exporter and scrape path"]
    B -->|Yes| D{"What does the link gauge report?"}
    D -->|0| E["Investigate the reported link"]
    D -->|1| F["Link reports up"]
    D -->|Missing| G["Check metric name and labels"]
```

| Observation | Interpretation | First check |
|---|---|---|
| `up = 1` and `lab_link_up = 1` | The scrape worked and the link reports up. | Check service metrics if users still see a fault. |
| `up = 1` and `lab_link_up = 0` | The exporter is responding and reports a link fault. | Verify the link at both ends. |
| `up = 0` | The scrape failed. Current link state is unknown. | Read the target error and check the exporter process. |
| No matching `up` series | The job or label selection may be wrong. | Confirm the loaded target and query labels. |

## Run the example

Run commands from the repository root. Start with `python lab.py monitoring` to print both payloads without opening a port. [View sample output](../../RESULTS.md#prometheus-link-signals).

For the optional live version, start this [Python exporter](exporter.py) in a terminal.

```sh
python homelab/monitoring/exporter.py --serve --case healthy
```

Visit [the local metrics endpoint](http://127.0.0.1:9710/metrics). You should see two gauges set to `1`. Keep the terminal open. To run the collector, use the [Prometheus binaries](https://prometheus.io/download/) in a second terminal on the same host, with `prometheus` and `promtool` on your PATH.

```sh
promtool check config homelab/monitoring/prometheus.yml
prometheus --config.file=homelab/monitoring/prometheus.yml --web.listen-address=127.0.0.1:9090 --storage.tsdb.path=./demo-data
```

Open [Prometheus](http://127.0.0.1:9090) and enter these expressions separately in the query view.

```promql
up{job="iot-demo"}
```

```promql
lab_link_up{job="iot-demo",link="uplink"}
```

1. **Simulate a link fault.** Stop only the exporter with Ctrl+C. Restart it with `python homelab/monitoring/exporter.py --serve --case uplink-down`. After the next successful scrape, `up` should be 1 and the uplink gauge 0.
2. **Simulate lost visibility.** Stop the exporter again and leave it stopped. The next failed scrape should set `up` to 0.
3. **Recover.** Restart the healthy exporter, wait for a successful scrape and verify both values return to 1. Stop both programs with Ctrl+C when finished.

[Scrape configuration](prometheus.yml) and [alert rules](alerts.yml) use 15-second intervals and a one-minute wait before firing. Allow extra time for the next scrape and rule evaluation. Inspect the Alerts view. The example sends no external notifications. A missing target or a missing gauge needs a separate absence check in a larger deployment.

Keep the demo on loopback. Keep the local `demo-data` directory out of commits.

**Technical references** · [Jobs and instances](https://prometheus.io/docs/concepts/jobs_instances/) · [Alert rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) · [Security model](https://prometheus.io/docs/operating/security/)
