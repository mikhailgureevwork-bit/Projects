"""Compare table-driven test flows to an illustrative first-match policy."""

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("source", "destination", "protocol", "port")
ZONES = {"monitor", "lab", "personal", "resolver", "outside"}


def read_table(path, *, rules):
    label = "action" if rules else "expected"
    header = ["rule", *FIELDS, label] if rules else [*FIELDS, label]
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != header:
            raise ValueError(f"Bad columns in {path.name}")
        rows = list(reader)
    if not rows:
        raise ValueError(f"Empty table in {path.name}")
    ids = set()
    for line, row in enumerate(rows, start=2):
        where = f"{path.name}:{line}"
        if None in row or not all(row.values()) or row[label] not in {"allow", "deny"}:
            raise ValueError(f"Invalid record at {where}")
        if rules:
            if row["rule"] in ids:
                raise ValueError(f"Duplicate rule at {where}")
            ids.add(row["rule"])
        for key in FIELDS:
            value = row[key]
            if rules and value == "*":
                continue
            if key == "port":
                valid = value.isdecimal() and 1 <= int(value) <= 65535 and str(int(value)) == value
            else:
                valid = value in ({"tcp", "udp"} if key == "protocol" else ZONES)
            if not valid:
                raise ValueError(f"Invalid {key} at {where}")
    return rows


def decide(rules, flow):
    for rule in rules:
        if all(rule[k] in ("*", flow[k]) for k in FIELDS):
            return rule["action"], rule["rule"]
    return "deny", "default"


def evaluate(policy=HERE / "policy.csv", checks=HERE / "checks.csv"):
    rules = read_table(policy, rules=True)
    flows = read_table(checks, rules=False)
    return [(flow, *decide(rules, flow)) for flow in flows]


def report():
    results = evaluate()
    rows = ["| From | To | Service | Expected | Actual | Rule | Test |",
            "|---|---|---|---|---|---|---|"]
    for flow, action, rule in results:
        status = "PASS" if action == flow["expected"] else "FAIL"
        rows.append(f"| {flow['source']} | {flow['destination']} | "
                    f"{flow['protocol']}/{flow['port']} | {flow['expected']} | "
                    f"{action} | {rule} | {status} |")
    return "\n".join(rows)


if __name__ == "__main__":
    print(report())
    raise SystemExit(any(f["expected"] != a for f, a, _ in evaluate()))
