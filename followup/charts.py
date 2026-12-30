"""Draw the evaluation charts as SVG from saved Quick outputs. Standard library only."""
from collections import Counter
from html import escape
from math import sqrt

from .data import load_jsonl
from .evaluate import LABEL_ORDER, RUNS, score

INK, MUTED, GRID, GOOD, BAD, SOFT = "#1f2328", "#59636e", "#d1d9e0", "#1f7a4d", "#c0392b", "#dceee4"


def interval(right, total):
    """Wilson 95% interval. It assumes independent, representative samples, which synthetic data is not."""
    z, p = 1.96, right / total
    middle, spread = p + z * z / (2 * total), z * sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return max(0, (middle - spread) / (1 + z * z / total)), min(1, (middle + spread) / (1 + z * z / total))


def text(x, y, value, size=14, color=INK, anchor="start", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(str(value))}</text>')


def rect(x, y, w, h, fill):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"/>'


def line(x1, y1, x2, y2, color=GRID, width=1, dash=""):
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"'
            + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")


def svg(width, height, title, note, parts):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
            f'aria-label="{escape(title)}" font-family="Arial, Helvetica, sans-serif">{rect(0, 0, width, height, "#ffffff")}'
            + text(24, 34, title, 19, weight="bold") + text(24, 56, note, 13, MUTED) + "".join(parts) + "</svg>\n")


def first_run(title, name):
    files = sorted(RUNS.glob(f"{title}-*.json"))
    return score(name, files[0].read_text(encoding="utf-8"))[0] if files else []


def by_set():
    sets = [("Development, used to write the prompt", first_run("dev", "dev")), ("Held out", first_run("holdout", "holdout")),
            ("Ten harder messages", first_run("fresh", "fresh")), ("Stress set, built to break it", first_run("stress", "stress"))]
    x0, w, parts = 300, 420, []
    for tick in range(0, 101, 20):
        x = x0 + w * tick / 100
        parts += [line(x, 76, x, 290), text(x, 308, f"{tick}%", 12, MUTED, "middle")]
    for i, (name, rows) in enumerate(s for s in sets if s[1]):
        y, right = 104 + i * 52, sum(r["correct"] for r in rows)
        low, high = interval(right, len(rows))
        parts += [text(24, y + 5, name), line(x0 + w * low, y, x0 + w * high, y, GOOD, 5),
                  f'<circle cx="{x0 + w * right / len(rows):.1f}" cy="{y}" r="7" fill="{INK}"/>',
                  text(x0 + w + 24, y + 5, f"{right}/{len(rows)}", weight="bold")]
    return svg(820, 326, "Correct labels per test set", "Dot: result of the first run. Green line: 95% interval if the messages were representative. They are synthetic.", parts)


def by_category(rows):
    kind = {m["message_id"]: m["category"] for m in load_jsonl("data/replies_stress.jsonl")}
    total, right = Counter(kind[r["message_id"]] for r in rows), Counter(kind[r["message_id"]] for r in rows if r["correct"])
    parts = []
    for i, name in enumerate(sorted(total, key=lambda k: (right[k] / total[k], k))):
        y, share = 80 + i * 34, right[name] / total[name]
        parts += [text(24, y + 16, name.replace("_", " ")), rect(270, y, 420, 22, "#f3d9d5"), rect(270, y, 420 * share, 22, GOOD),
                  text(706, y + 16, f"{right[name]}/{total[name]}", weight="bold")]
    return svg(820, 96 + 34 * len(total), "Stress set: correct labels per trap", "Green: correct. Red: wrong or missing. Weakest first.", parts)


def confusion(rows):
    columns = [*LABEL_ORDER, "missing"]
    grid = Counter((r["expected"], r["label"] if r["label"] in LABEL_ORDER else "missing") for r in rows if r["expected"])
    parts, x0, y0, w, h = [], 190, 112, 100, 46
    parts.append(text(x0 + 3 * w, 84, "Label from Quick", 13, MUTED, "middle"))
    for c, name in enumerate(columns):
        parts.append(text(x0 + c * w + w / 2, 104, name, 13, anchor="middle"))
    for r, want in enumerate(LABEL_ORDER):
        parts.append(text(x0 - 12, y0 + r * h + 28, want, 13, anchor="end"))
        for c, got in enumerate(columns):
            n = grid[want, got]
            serious = got in ("repayment", "renewal") and got != want
            fill = SOFT if got == want else "#ffffff" if not n else "#f3c6bf" if serious else "#fbeecb"
            parts += [rect(x0 + c * w, y0 + r * h, w - 3, h - 3, fill if n or got == want else "#f6f8fa"),
                      text(x0 + c * w + w / 2, y0 + r * h + 28, n or "", 16, anchor="middle", weight="bold" if n else "normal")]
    return svg(820, 368, "Stress set: expected label against Quick's label", "Rows: expected. Green: correct. Yellow: wrong, but no plan is shown. Red: a plan the customer did not state.", parts)


def sample_size():
    """If no error is seen in n representative messages, how high can the real error rate still be?"""
    x0, y0, w, h, most, top = 70, 300, 690, 215, 350, 0.25
    bound = lambda n: 1 - 0.05 ** (1 / n)
    at = lambda n: (x0 + w * n / most, y0 - h * min(bound(n), top) / top)
    parts = [line(x0, y0 - h * t / 25, x0 + w, y0 - h * t / 25) + text(x0 - 10, y0 - h * t / 25 + 4, f"{t}%", 12, MUTED, "end") for t in range(0, 26, 5)]
    parts += [text(x0 + w * n / most, y0 + 20, n, 12, MUTED, "middle") for n in range(0, 351, 50)]
    parts.append(f'<polyline fill="none" stroke="{GOOD}" stroke-width="3" points="' + " ".join("%.1f,%.1f" % at(n) for n in range(11, most + 1)) + '"/>')
    for n in (22, 59, 149, 299):
        x, y = at(n)
        parts += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{INK}"/>', text(x + 9, y - 11, f"{n}: up to {bound(n):.0%}", weight="bold")]
    parts.append(text(x0 + w / 2, y0 + 42, "Messages tested, all of them correct", 13, MUTED, "middle"))
    return svg(820, 360, "Zero errors does not mean a zero error rate", "Highest real error rate that still fits a perfect score, with 95% confidence.", parts)


def draw():
    charts = {"accuracy-by-set": by_set(), "sample-size": sample_size()}
    rows = first_run("stress", "stress")
    if rows:
        charts.update({"stress-by-trap": by_category(rows), "stress-confusion": confusion(rows)})
    return {f"docs/charts/{name}.svg": body for name, body in charts.items()}
