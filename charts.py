"""Rebuild both synthetic result figures from the same data as lab.py."""

from html import escape
from pathlib import Path

from projects.fibre import budget
from projects.voice import analyse

ROOT = Path(__file__).resolve().parent
NAVY = "#0D2336"
WHITE = "#F2F8FC"
GREY = "#B3C9D7"
GRID = "#2D475A"
MINT = "#5DE0C3"
ORANGE = "#FFB477"


def frame(title, description, height):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
        f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        f'<rect width="960" height="{height}" rx="16" fill="{NAVY}"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]


def label(x, y, text, size=17, fill=GREY, anchor="start", weight=400):
    return (f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(text))}</text>')


def line(x1, y1, x2, y2, colour=GRID, width=1):
    return (f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{colour}" stroke-width="{width}"/>')


def jitter():
    traces = {}
    for name in ("baseline", "impaired"):
        packets = analyse.load(analyse.HERE / f"{name}.csv")
        traces[name] = analyse.analyse(packets).jitter_ms
    ceiling = max(2, (int(max(map(max, traces.values()))) // 2 + 1) * 2)
    count = max(map(len, traces.values()))
    parts = frame("RTP interarrival jitter", "Estimated jitter by packet arrival index, "
                  "comparing two synthetic voice streams.", 356)
    parts += [label(38, 42, "VOICE  /  SYNTHETIC RTP", 15, MINT, weight=700),
              label(38, 80, "Interarrival jitter", 30, WHITE, weight=700)]
    for i, (name, colour) in enumerate([("baseline", MINT), ("impaired", ORANGE)]):
        x = 515 + i * 207
        parts += [line(x, 47, x + 24, 47, colour, 4), label(x + 33, 53, name.title(), 18, WHITE),
                  label(x + 33, 80, f"Peak {max(traces[name]):.2f} ms", 16)]
    for i in range(5):
        y = 282 - 42 * i
        parts += [label(77, y + 6, f"{i * ceiling / 4:g} ms", 15, anchor="end"),
                  line(94, y, 917, y)]
    for i in [1, *range(10, count + 1, 10)]:
        x = 94 + (i - 1) * 823 / max(1, count - 1)
        parts.append(label(x, 308, i, 15, anchor="middle"))
    parts.append(label(504, 337, "Packet arrival number", 16, anchor="middle"))
    for name, colour in (("baseline", MINT), ("impaired", ORANGE)):
        points = [(94 + i * 823 / max(1, count - 1), 282 - 168 * value / ceiling)
                  for i, value in enumerate(traces[name])]
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        parts.append(f'<polyline points="{coords}" fill="none" stroke="{colour}" '
                     'stroke-width="3.5" stroke-linejoin="round"/>')
        x, y = min(points, key=lambda p: p[1])
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="{colour}" '
                     f'stroke="{NAVY}" stroke-width="2"/>')
    return "\n".join(parts + ["</g>", "</svg>", ""])


def margins():
    cases = [(name, direction, result.spare) for name, direction, result in budget.scenarios()
             if name in {"1:32", "1:64"}]
    parts = frame("Spare margin by split and direction",
                  "Spare optical margin after reserve, for two synthetic fibre designs.", 345)
    parts += [label(38, 42, "FIBRE  /  SYNTHETIC DESIGN", 15, MINT, weight=700),
              label(38, 81, f"Spare margin after {budget.RESERVE_DB:g} dB reserve",
                    28, WHITE, weight=700)]
    extent = max(1, int(max(abs(v) for _, _, v in cases)) + 1)
    scale = 302 / extent
    for tick in (-extent, -extent / 2, 0, extent / 2, extent):
        x = 558 + tick * scale
        parts += [line(x, 106, x, 293, GREY if tick == 0 else GRID),
                  label(x, 321, f"{tick:g} dB", 15, anchor="middle")]
    for i, (name, direction, spare) in enumerate(cases):
        y = 132 + i * 46
        x = 558 + float(spare) * scale
        colour = MINT if spare >= 0 else ORANGE
        parts += [label(38, y + 6, name, 18, WHITE, weight=700), label(100, y + 6, direction, 17),
                  line(558, y, x, y, colour, 17),
                  label(x + (12 if spare >= 0 else -12), y + 6, f"{spare:+.2f}", 17,
                        colour, "start" if spare >= 0 else "end", weight=700)]
    return "\n".join(parts + ["</g>", "</svg>", ""])


def figures():
    return {ROOT / "projects/voice/jitter.svg": jitter(),
            ROOT / "projects/fibre/margins.svg": margins()}


if __name__ == "__main__":
    for path, svg in figures().items():
        path.write_text(svg, encoding="utf-8")
