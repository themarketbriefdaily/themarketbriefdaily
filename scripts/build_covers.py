"""Draws the page covers in assets/covers/ from the site's own data. Run after quant_compute.py."""
import csv, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/covers"
W, H, G, B, P = 800, 420, "#6FCF9F", "#E0AE5A", "#F2F4F3"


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
    d = {"l1": [0, -0.35, -1.19, 1.94, 1.47, 2.92, 3.19, -0.28, -0.2, 0.6, 0.7, 6.87, 8.0, 9.27, 5.89, 4.76, 4.54, 5.9, 8.03, 4.46, 4.79, 6.38, 9.95, 10.43, 9.37, 11.5, 11.3, 12.16, 9.4, 10.37, 9.11, 9.9, 7.07, 4.87, 7.91, 7.5, 6.29, 6.65, 7.35, 8.23, 7.27, 6.43, 6.48, 9.17, 8.94], "l0": [0, -0.35, -1.19, 1.82, 1.49, 3.06, 3.45, -0.03, 0.05, 0.85, 1.12, 7.39, 8.5, 9.8, 6.39, 5.26, 5.04, 6.41, 8.55, 4.96, 5.29, 6.89, 10.47, 10.75, 9.69, 11.82, 11.62, 12.48, 9.72, 10.69, 9.43, 10.21, 7.37, -1.15, -0.29, -0.67, -1.79, -1.49, -0.85, -0.02, -0.9, -1.68, -1.64, 0.85, 0.67], "l2": [0, -0.35, -1.19, 1.98, 1.61, 2.98, 3.19, -0.29, -0.21, 0.59, 0.69, 6.44, 7.5, 8.86, 5.49, 4.36, 4.15, 5.51, 7.63, 4.06, 4.39, 5.98, 9.54, 10.8, 9.7, 11.83, 11.63, 12.5, 9.73, 10.7, 9.44, 10.22, 7.38, 3.91, 9.43, 8.8, 7.58, 7.92, 8.63, 9.46, 8.49, 7.85, 7.9, 10.63, 10.39], "l3": [0, -0.35, -1.19, 1.98, 1.68, 3.05, 3.4, 0.06, 0.14, 0.94, 1.05, 6.24, 7.48, 8.78, 5.4, 4.28, 4.06, 5.42, 7.54, 3.98, 4.31, 5.9, 9.45, 10.72, 8.65, 10.76, 10.56, 11.42, 8.68, 9.64, 8.39, 9.17, 6.36, 3.0, 4.71, 4.02, 2.88, 3.19, 3.87, 4.64, 3.71, 3.02, 3.06, 5.67, 5.44]}   # fixed study to 22 Dec 2026
    lines("delay", [(d["l1"], G, 3, 1), (d["l0"], B, 3, 1), (d["l2"], G, 2, .55), (d["l3"], G, 2, .35)])
    t, c = 0.0, [0.0]
    for r in csv.DictReader(open(ROOT / "outputs/gotobi-standard-1.3/gotobi-trades.csv")): t += float(r["netPips"]); c.append(t)
    lines("gotobi", [(c, G, 3, 1)])
    m = {}
    for r in R: m[r["date"][:7]] = m.get(r["date"][:7], 1) * (1 + float(r["v5c"]))
    ms = sorted(v - 1 for v in m.values()); bars("research", ms, [G if v >= 0 else B for v in ms])
    bars("shell", [11.8, 21.0, 30.8, 39.3, 48.5, 57.6], ["#3C7A63", "#3C7A63", G, "#3C7A63", "#3C7A63", "#3C7A63"], 46.81)
    bars("unilever", [38.4, 41.2, 44.0, 46.7, 49.5], ["#3C7A63", "#3C7A63", G, "#3C7A63", "#3C7A63"], 50.11)
    bars("harbour", [100.4, 185.4, 240.8, 235.4, 230.1], ["#3C7A63", "#3C7A63", "#3C7A63", "#3C7A63", G])
    bars("regimes", [.30, .52, .66, .81], ["#3C7A63", "#3C7A63", "#3C7A63", G])


if __name__ == "__main__":
    main()
