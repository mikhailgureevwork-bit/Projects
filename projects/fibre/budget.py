"""Screen illustrative fibre paths for low power, reserve and overload."""

import csv
from dataclasses import dataclass
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAIR_DB = (D("0.20"), D("0.50"))
SPLICE_DB = (D("0.03"), D("0.10"))
RESERVE_DB = D("3.00")


@dataclass(frozen=True)
class Budget:
    loss_min: D
    loss_max: D
    rx_low: D
    rx_high: D
    spare: D
    headroom: D

    @property
    def status(self):
        issues = []
        if self.spare < 0:
            issues.append("LOW MARGIN")
        if self.headroom < 0:
            issues.append("OVERLOAD")
        return " + ".join(issues) or "PASS"


def rows(filename):
    with (HERE / filename).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def interval(data, low, high, *, signed=False):
    a, b = D(data[low]), D(data[high])
    if not (a.is_finite() and b.is_finite() and a <= b and (signed or a >= 0)):
        raise ValueError(f"Invalid interval for {low} and {high}")
    return a, b


def calculate(path, optics, reserve=RESERVE_DB):
    km = D(path["km"])
    pairs, splices = int(path["pairs"]), int(path["splices"])
    if not km.is_finite() or min(km, pairs, splices, reserve) < 0:
        raise ValueError("Distance, component counts and reserve must be non-negative")
    split = interval(path, "split_min_db", "split_max_db")
    fibre = interval(optics, "fibre_min_db_km", "fibre_max_db_km")
    tx_min, tx_max = interval(optics, "tx_min_dbm", "tx_max_dbm", signed=True)
    sensitivity, overload = interval(optics, "sensitivity_dbm", "overload_dbm", signed=True)
    loss_min, loss_max = (
        km * fibre[i] + pairs * PAIR_DB[i] + splices * SPLICE_DB[i] + split[i]
        for i in (0, 1)
    )
    rx_low = tx_min - loss_max
    rx_high = tx_max - loss_min
    return Budget(loss_min, loss_max, rx_low, rx_high,
                  rx_low - sensitivity - reserve, overload - rx_high)


def scenarios():
    optics = rows("optics.csv")
    for path in rows("paths.csv"):
        for direction in optics:
            yield path["design"], direction["direction"], calculate(path, direction)


def report():
    table = ["| Design | Direction | Loss range (dB) | Rx range (dBm) | Spare (dB) | "
             "Overload headroom (dB) | Decision |", "|---|---|---:|---:|---:|---:|---|"]
    for name, direction, result in scenarios():
        table.append(f"| {name} | {direction} | {result.loss_min:.2f} to {result.loss_max:.2f} | "
                     f"{result.rx_low:.2f} to {result.rx_high:.2f} | {result.spare:.2f} | "
                     f"{result.headroom:.2f} | {result.status} |")
    return "\n".join(table)


if __name__ == "__main__":
    print(report())
