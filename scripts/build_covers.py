"""Draws the page covers in assets/covers/ from the site's own data. Run after quant_compute.py."""
import csv, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/covers"
W, H, G, B, P = 800, 420, "#8C9DFF", "#FF9478", "#F3F5FC"


def svg(name, body): (OUT / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="none">{body}</svg>', encoding="utf-8")
def path(xs, ys): return "".join(f"{'L' if i else 'M'}{x:.1f} {y:.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
def rules(n=5): return "".join(f'<path d="M0 {20 + i * (H - 40) / (n - 1):.0f}H{W}" stroke="#fff" stroke-opacity=".1"/>' for i in range(n))


def lines(name, series, extra=""):
    """series: [(values, colour, width, opacity)], first one gets the soft fill"""
    al = [v for s in series for v in s[0]]; lo, hi = min(al), max(al); Y = lambda v: H - 24 - (v - lo) / (hi - lo) * (H - 60); b = rules()
    for i, (v, c, w, o) in list(enumerate(series))[::-1]:
        xs = [j * (W - 14) / (len(v) - 1) for j in range(len(v))]; ys = [Y(x) for x in v]; d = path(xs, ys)
        if i == 0: b += f'<path d="{d}L{xs[-1]:.1f} {H}L0 {H}Z" fill="{c}" fill-opacity=".1"/>'
        b += f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-opacity="{o}" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        if o == 1: b += f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="5" fill="{c}"/>'
    svg(name, b + extra)


def bars(name, vals, cols, line=None):
    hi, lo = max(vals + ([line] if line else [])), min(0, min(vals)); Y = lambda v: H - 14 - (v - lo) / (hi - lo) * (H - 50); s = W / len(vals); b = rules()
    for i, (v, c) in enumerate(zip(vals, cols)):
        a, z = sorted((Y(v), Y(0))); b += f'<rect x="{i * s + s * .12:.1f}" y="{a:.1f}" width="{s * .76:.1f}" height="{max(1, z - a):.1f}" fill="{c}"/>'
    if line: b += f'<path d="M0 {Y(line):.1f}H{W}" stroke="{P}" stroke-width="2" stroke-dasharray="7 6"/>'
    svg(name, b)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    R = [r for r in csv.DictReader(open(ROOT / "data/quant/returns.csv")) if r["date"] >= "2008-01-01"]
    def growth(k, rows):
        n, o = 1.0, [1.0]
        for r in rows: n *= 1 + float(r[k]); o.append(n)
        return o
    lg = lambda v: [math.log(x) for x in v[::10] + [v[-1]]]
    lines("v5c", [(lg(growth("v5c", R)), G, 3, 1), (lg(growth("spy", R)), B, 2.5, 1)])
    new = [r for r in R if r["date"] >= "2026-06-18"]
    lines("factsheet", [(growth("v5c", new), G, 3, 1), (growth("spy", new), B, 2.5, 1)])
    d = {"l1": [0, -0.38, -1.25, 1.85, 1.36, 2.77, 3.0, -0.51, -0.48, 0.27, 0.33, 6.41, 7.48, 8.69, 5.26, 4.08, 3.8, 5.09, 7.14, 3.52, 3.79, 5.3, 8.77, 9.19, 8.14, 10.22, 10.02, 10.86, 8.13, 9.07, 7.82, 8.58, 5.77, 3.59, 6.59, 6.22, 5.04, 5.42, 6.13, 7.02, 6.09, 5.28, 5.34, 8.03, 7.8], "l0": [0, -0.38, -1.25, 1.73, 1.38, 2.91, 3.25, -0.27, -0.23, 0.52, 0.73, 6.93, 7.98, 9.2, 5.75, 4.56, 4.28, 5.59, 7.64, 4.01, 4.27, 5.8, 9.28, 9.51, 8.46, 10.55, 10.34, 11.19, 8.45, 9.39, 8.13, 8.9, 6.09, -2.35, -1.49, -1.84, -2.92, -2.61, -1.96, -1.12, -1.98, -2.73, -2.67, -0.19, -0.37], "l2": [0, -0.38, -1.25, 1.89, 1.49, 2.84, 3.0, -0.51, -0.48, 0.27, 0.33, 5.99, 7.0, 8.29, 4.87, 3.69, 3.42, 4.71, 6.75, 3.14, 3.4, 4.92, 8.37, 9.55, 8.45, 10.54, 10.34, 11.18, 8.44, 9.39, 8.13, 8.9, 6.08, 2.64, 8.09, 7.48, 6.3, 6.66, 7.38, 8.22, 7.28, 6.67, 6.74, 9.46, 9.22], "l3": [0, -0.38, -1.25, 1.89, 1.57, 2.9, 3.22, -0.16, -0.12, 0.63, 0.69, 5.81, 6.98, 8.22, 4.8, 3.62, 3.34, 4.63, 6.67, 3.07, 3.33, 4.84, 8.29, 9.48, 7.4, 9.47, 9.27, 10.11, 7.39, 8.33, 7.08, 7.84, 5.05, 1.73, 3.41, 2.73, 1.64, 1.96, 2.65, 3.43, 2.53, 1.87, 1.93, 4.52, 4.3]}   # fixed study to 22 Dec 2026
    lines("delay", [(d["l1"], G, 3, 1), (d["l0"], B, 3, 1), (d["l2"], G, 2, .55), (d["l3"], G, 2, .35)])
    t, c = 0.0, [0.0]
    for r in csv.DictReader(open(ROOT / "outputs/gotobi-standard-1.3/gotobi-trades.csv")): t += float(r["netPips"]); c.append(t)
    lines("gotobi", [(c, G, 3, 1)])
    m = {}
    for r in R: m[r["date"][:7]] = m.get(r["date"][:7], 1) * (1 + float(r["v5c"]))
    ms = sorted(v - 1 for v in m.values()); bars("research", ms, [G if v >= 0 else B for v in ms])
    lines("transmedics", [([67.5, 71.4, 74.3, 72.9, 73.2, 73.8, 68.4, 67.8, 71.1, 71.2, 75.4, 73.5, 71.1, 76.3, 76.5, 76.5, 88.4, 89.6, 90.7, 94.8, 92.2, 84.9, 87.0, 86.4, 85.9, 86.7, 88.1, 85.3, 83.4, 83.0, 79.0, 79.1, 70.8, 72.4, 70.6, 67.1, 67.3, 88.2, 92.0, 92.2, 94.0, 93.4, 96.0, 95.8, 93.8, 90.3, 90.4, 95.5], G, 3, 1)])   # closes, 1 Jun to 21 Dec 2026
    bars("nvidia", [31.0, 24.1, 16.1, 14.8, 12.9, 7.9], ["#46549E"] * 5 + [G])   # forward P/E, 7 Dec 2026: Intel, AMD, Broadcom, TSMC, Qualcomm, Nvidia
    bars("staples", [20.75, 11.35, 9.52, 9.31, 5.54], [G] + ["#46549E"] * 4)   # largest holdings, 18 Dec 2026
    bars("shell", [11.8, 21.0, 30.8, 39.3, 48.5, 57.6], ["#46549E", "#46549E", G, "#46549E", "#46549E", "#46549E"], 46.81)
    bars("unilever", [38.4, 41.2, 44.0, 46.7, 49.5], ["#46549E", "#46549E", G, "#46549E", "#46549E"], 50.11)
    bars("harbour", [100.4, 185.4, 240.8, 235.4, 230.1], ["#46549E", "#46549E", "#46549E", "#46549E", G])
    bars("regimes", [.30, .52, .66, .81], ["#46549E", "#46549E", "#46549E", G])


if __name__ == "__main__":
    main()
