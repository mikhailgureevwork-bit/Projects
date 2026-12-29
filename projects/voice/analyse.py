"""Analyse short, single-stream RTP header extracts in arrival order."""

import csv
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Packet:
    sequence: int
    timestamp: int
    arrival_ms: float


@dataclass(frozen=True)
class Summary:
    span: int
    unique: int
    duplicates: int
    reordered: int
    jitter_ms: tuple[float, ...]

    @property
    def missing(self):
        return self.span - self.unique

    @property
    def gap_percent(self):
        return 100 * self.missing / self.span


def load(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return [Packet(int(row["sequence"]), int(row["rtp_timestamp"]),
                       float(row["arrival_ms"])) for row in csv.DictReader(stream)]


def signed_delta(current, prior, bits):
    """Shortest signed difference, including counter rollover."""
    half = 1 << (bits - 1)
    return (current - prior + half) % (2 * half) - half


def analyse(packets, clock_hz=8000):
    if not packets or not isfinite(clock_hz) or clock_hz <= 0:
        raise ValueError("Provide packets and a positive clock rate")
    seen = set()
    duplicates = reordered = 0
    highest = 0
    previous = None
    jitter = 0.0
    series = []
    for packet in packets:
        if not (0 <= packet.sequence < 2**16 and 0 <= packet.timestamp < 2**32):
            raise ValueError("RTP counter outside its unsigned range")
        if not isfinite(packet.arrival_ms) or packet.arrival_ms < 0:
            raise ValueError("Expected finite, non-negative arrival times")
        index = signed_delta(packet.sequence, packets[0].sequence, 16)
        if index in seen:
            duplicates += 1
        else:
            if index < highest:
                reordered += 1
            highest = max(index, highest)
            seen.add(index)
        # RFC 3550 section 6.4.1, with both time differences expressed in ms.
        # All observed arrivals enter the estimator, even duplicate arrivals.
        if previous is not None:
            elapsed = packet.arrival_ms - previous.arrival_ms
            if elapsed < 0:
                raise ValueError("Rows must be in arrival order")
            ticks = signed_delta(packet.timestamp, previous.timestamp, 32)
            difference = elapsed - ticks * 1000 / clock_hz
            jitter += (abs(difference) - jitter) / 16
        series.append(jitter)
        previous = packet
    span = highest - min(seen) + 1
    if span > 32768:
        raise ValueError("Split the input into shorter contiguous captures")
    return Summary(span, len(seen), duplicates, reordered, tuple(series))


def report():
    rows = ["| Stream | Unique / span | Missing | Gap rate | Duplicates | Reordered | Peak J | Final J |",
            "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name in ("baseline", "impaired"):
        result = analyse(load(HERE / f"{name}.csv"))
        rows.append(f"| {name} | {result.unique} / {result.span} | {result.missing} | "
                    f"{result.gap_percent:.1f}% | {result.duplicates} | {result.reordered} | "
                    f"{max(result.jitter_ms):.2f} ms | {result.jitter_ms[-1]:.2f} ms |")
    return "\n".join(rows)


if __name__ == "__main__":
    print(report())
