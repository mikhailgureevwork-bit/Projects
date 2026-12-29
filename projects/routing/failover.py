"""Model route installation and forwarding separately, without device access."""

import csv
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path

ROUTES = Path(__file__).with_name("routes.csv")


@dataclass(frozen=True)
class Route:
    prefix: IPv4Network
    next_hop: str
    distance: int
    depends_on: str


def load(path=ROUTES):
    routes = []
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            distance = int(row["distance"])
            if not 1 <= distance <= 254:
                raise ValueError("This model accepts administrative distances 1 to 254")
            routes.append(Route(IPv4Network(row["prefix"]), row["next_hop"],
                                distance, row["depends_on"]))
    return routes


def install(routes, unavailable):
    """Keep the lowest-distance eligible route per prefix. No ECMP in this lab."""
    table = {}
    seen = set()
    for route in routes:
        if route.depends_on != "always" and route.depends_on in unavailable:
            continue
        key = route.prefix, route.distance
        if key in seen:
            raise ValueError(f"Tied distances for {route.prefix} are outside this model")
        seen.add(key)
        current = table.get(route.prefix)
        if current is None or route.distance < current.distance:
            table[route.prefix] = route
    return table


def lookup(table, destination):
    address = IPv4Address(destination)
    return max((r for r in table.values() if address in r.prefix),
               key=lambda r: r.prefix.prefixlen, default=None)


def report():
    routes = load()
    rows = ["| Unavailable | Destination | Match | Distance | Action |",
            "|---|---|---|---:|---|"]
    for unavailable in (set(), {"wan-a"}, {"wan-a", "wan-b"}):
        table = install(routes, unavailable)
        label = " and ".join(sorted(unavailable)) or "None"
        for target in ("198.51.100.42", "203.0.113.5"):
            route = lookup(table, target)
            if route is None:
                rows.append(f"| {label} | {target} | - | - | no route |")
            else:
                rows.append(f"| {label} | {target} | {route.prefix} | "
                            f"{route.distance} | {route.next_hop} |")
    return "\n".join(rows)


if __name__ == "__main__":
    print(report())
