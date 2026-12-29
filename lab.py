"""Run any of the five offline examples or generate their combined report."""

import argparse

from homelab.firewalls import check
from homelab.monitoring import exporter
from projects.fibre import budget
from projects.routing import failover
from projects.voice import analyse

SECTIONS = {
    "monitoring": ("Prometheus link signals", "homelab/monitoring", exporter.report,
                   "These are exporter payloads. Prometheus adds its own up metric when scraping."),
    "firewalls": ("Firewall policy", "homelab/firewalls", check.report,
                  "Only the example policy is evaluated. No traffic is sent."),
    "routing": ("WAN failover", "projects/routing", failover.report,
                "The default route stays available in every scenario."),
    "voice": ("Voice over IP", "projects/voice", analyse.report,
              "J is the smoothed interarrival jitter. Gap rate is measured over the observed span."),
    "fibre": ("Fibre link budget", "projects/fibre", budget.report,
              "Spare includes a 3 dB reserve. A negative value in either margin fails the design."),
}


def render(section="all"):
    lines = ["# Lab results", "[Portfolio](README.md) / Synthetic examples only. "
             "Reproduce with `python lab.py` from the repository root."]
    for name, (title, path, report, note) in SECTIONS.items():
        if section in ("all", name):
            lines.extend([f"## {title}", f"[Method and inputs]({path}/README.md) "
                          f"&middot; `python lab.py {name}`", note, report()])
    return "\n\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("section", nargs="?", choices=["all", *SECTIONS], default="all")
    print(render(parser.parse_args().section), end="")
