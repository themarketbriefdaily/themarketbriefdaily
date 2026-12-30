"""Draws the page covers in assets/covers/ from the site's own data. Run after quant_compute.py."""
import base64, csv, json, math
from xml.sax.saxutils import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/covers"
W, H, G, B, P, S, M, Q = 800, 400, "#8C9DFF", "#FF9478", "#F3F5FC", "#FFD23F", "#46549E", "#C4CCF2"
FONT = base64.b64encode((ROOT / "assets/fonts/instrument-cover.woff2").read_bytes()).decode()  # an <img> SVG can't use the page's font


def txt(x, y, s, fill=Q, size=28, anchor="start"): return f'<text x="{x:.0f}" y="{y:.0f}" fill="{fill}" font-size="{size}" text-anchor="{anchor}">{escape(str(s))}</text>'
def svg(name, title, body): (OUT / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><style>@font-face{{font-family:c;src:url(data:font/woff2;base64,{FONT})}}text{{font-family:c,sans-serif;font-weight:600;letter-spacing:-.01em}}</style><rect width="{W}" height="{H}" fill="#0B1638"/>{txt(40, 62, title, P, 31)}{body}</svg>', encoding="utf-8")
def path(xs, ys): return "".join(f"{'L' if i else 'M'}{x:.1f} {y:.1f}" for i, (x, y) in enumerate(zip(xs, ys)))


def lines(name, title, series, x=("", "")):
    """series: [(values, colour, width, opacity, label)]; labels sit at the right-hand end of each line"""
    al = [v for s in series for v in s[0]]; lo, hi = min(al), max(al); Y = lambda v: 326 - (v - lo) / (hi - lo) * 216
    R, b = 782 - 15.5 * max(len(s[4]) for s in series), '<path d="M40 340H760" stroke="#fff" stroke-opacity=".22"/>'
    ends = sorted((Y(s[0][-1]), i) for i, s in enumerate(series)); at = {}; last = -99
    for y, i in ends: last = at[i] = max(y, last + 34)
    over = max(0, last - 326); at = {i: y - over for i, y in at.items()}
    for i, (v, c, w, o, lab) in list(enumerate(series))[::-1]:
        xs = [40 + j * (R - 60) / (len(v) - 1) for j in range(len(v))]; ys = [Y(q) for q in v]; d = path(xs, ys)
        if i == 0: b += f'<path d="{d}L{xs[-1]:.1f} 340L40 340Z" fill="{c}" fill-opacity=".1"/>'
        b += f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w + 1}" stroke-opacity="{o}" stroke-linejoin="round"/>'
        b += txt(R, at[i] + 9, lab, c if o == 1 else Q)
    svg(name, title, b + txt(40, 380, x[0], Q, 25) + txt(R - 20, 380, x[1], Q, 25, "end"))


def bars(name, title, vals, labels, fmt, hot, line=None):
    """hot: index of the bar to pick out; line: (value, label) drawn across the bars"""
    hi = max(vals + ([line[0]] if line else [])); Y = lambda v: 340 - v / hi * 196; s = 720 / len(vals); b = '<path d="M40 340H760" stroke="#fff" stroke-opacity=".22"/>'
    for i, (v, l) in enumerate(zip(vals, labels)):
        cx = 40 + (i + .5) * s; c = S if i == hot else M
        b += f'<rect x="{cx - s * .39:.1f}" y="{Y(v):.1f}" width="{s * .78:.1f}" height="{340 - Y(v):.1f}" fill="{c}"/>'
        inside = line and 340 - Y(v) > 60   # keeps the figures clear of the dashed line
        b += txt(cx, 322 if inside else Y(v) - 12, fmt(v), ("#0B1638" if i == hot else P) if inside else (S if i == hot else P), 28, "middle") + txt(cx, 380, l, P if i == hot else Q, 25 if max(map(len, labels)) * 13.5 < s else 21, "middle")
    if line: b += f'<path d="M40 {Y(line[0]):.1f}H760" stroke="{B}" stroke-width="3" stroke-dasharray="9 8"/>' + txt(40, Y(line[0]) - 14, line[1], B, 27)
    svg(name, title, b)


# the made-up portfolio in the tracker, February 2022 to December 2026
EX = [69.5, 69.7, 68.4, 70.3, 70.6, 72.1, 72.6, 71.9, 71.3, 71.8, 70.3, 69.0, 70.4, 68.9, 80.2, 81.6, 81.6, 82.5, 83.6, 84.7, 86.3, 84.7, 85.9, 84.0, 82.8, 82.2, 82.2, 92.0, 93.0, 93.2, 93.0, 92.2, 91.6, 90.6, 92.4, 92.4, 95.2, 98.7, 98.2, 98.0, 99.6, 114.0, 114.0, 115.7, 117.1, 115.6, 116.3, 117.8, 124.5, 123.8, 137.4, 136.1, 136.6, 137.7, 140.0, 140.4, 139.2, 141.3, 144.2, 143.2, 141.0, 141.3, 143.0, 139.7, 140.0, 144.8, 145.5, 142.5, 143.7, 145.4, 146.2, 148.8, 172.3, 174.8, 184.0, 182.2, 189.7, 193.4, 198.8, 202.6, 200.9, 193.6, 199.6, 203.4, 207.0, 213.6, 222.2, 232.2, 216.5, 218.5, 213.7, 208.6, 203.7, 217.1, 215.2, 205.1, 211.3, 214.8, 219.2, 224.2, 229.3, 225.9, 236.6, 238.9, 236.4, 234.2, 234.3, 239.0, 236.0, 246.0, 231.3, 239.0, 238.8, 223.6, 217.1, 224.4, 219.0, 234.5, 231.7, 240.7, 251.6, 249.7, 254.3, 257.2, 256.9, 264.2, 270.4, 272.3, 282.6, 281.0, 277.5, 279.1, 279.8, 284.3, 291.2, 298.9, 296.2, 308.6, 304.7, 304.0, 303.8, 303.3, 298.9, 306.5, 306.6, 310.7, 311.3, 304.3, 316.8, 329.1, 322.9, 322.7, 307.4, 314.8, 327.2, 334.4, 334.5, 349.3, 341.5, 337.8, 337.7, 330.6, 331.4, 335.5, 337.4, 342.1, 351.9, 344.3, 350.7, 347.9, 356.5, 356.7, 360.3, 353.9, 343.1, 325.7, 313.3, 317.9, 310.9, 314.5]
EXI = [69.5, 69.4, 66.9, 68.7, 69.5, 71.2, 72.1, 70.8, 70.0, 70.5, 68.9, 67.3, 69.1, 66.8, 77.9, 79.1, 79.8, 82.0, 83.2, 85.1, 86.5, 84.4, 85.9, 83.6, 81.9, 81.4, 81.9, 91.7, 91.7, 91.7, 91.4, 89.4, 88.1, 88.0, 89.6, 89.0, 90.7, 93.7, 93.9, 91.5, 92.6, 104.6, 104.5, 106.2, 107.7, 106.2, 105.8, 107.0, 109.4, 110.4, 122.0, 121.0, 122.3, 122.2, 124.4, 124.9, 123.6, 123.3, 125.9, 126.2, 125.0, 123.6, 126.0, 122.5, 122.8, 126.2, 127.1, 126.5, 128.7, 131.4, 131.2, 130.5, 152.2, 153.0, 157.4, 156.2, 159.2, 158.5, 160.9, 163.8, 162.2, 159.3, 160.5, 164.1, 165.2, 162.8, 165.8, 169.5, 165.6, 166.1, 163.4, 161.9, 159.8, 163.8, 162.1, 159.8, 162.4, 163.6, 165.8, 169.4, 170.1, 168.0, 178.0, 179.4, 179.9, 180.1, 178.7, 179.8, 180.2, 185.5, 182.0, 182.6, 181.3, 171.6, 163.6, 169.4, 166.1, 177.5, 179.6, 187.1, 194.1, 190.8, 193.0, 194.2, 193.7, 198.9, 201.7, 202.9, 209.3, 206.8, 205.9, 207.4, 208.4, 212.2, 214.4, 217.4, 213.6, 223.4, 221.5, 220.2, 222.4, 222.3, 218.5, 220.6, 222.4, 223.8, 219.0, 217.8, 224.3, 228.7, 228.8, 225.4, 219.1, 221.8, 232.0, 235.2, 240.2, 247.5, 248.2, 248.5, 249.2, 247.5, 249.8, 248.5, 247.6, 253.5, 255.2, 248.9, 251.9, 251.4, 257.1, 255.6, 261.0, 255.9, 251.3, 249.6, 247.3, 249.6, 247.0, 248.4]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    R = [r for r in csv.DictReader(open(ROOT / "data/quant/returns.csv")) if r["date"] >= "2008-01-01"]
    def growth(k, rows):
        n, o = 1.0, [1.0]
        for r in rows: n *= 1 + float(r[k]); o.append(n)
        return o
    lg = lambda v: [math.log(x) for x in v[::10] + [v[-1]]]
    lines("v5c", "Growth since 2008 on a log scale, backtest", [(lg(growth("v5c", R)), G, 3, 1, "v5c"), (lg(growth("spy", R)), B, 2.5, 1, "S&P 500")], ("2008", R[-1]["date"][:4]))
    d = {"l1": [0, -0.38, -1.25, 1.85, 1.36, 2.77, 3.0, -0.51, -0.48, 0.27, 0.33, 6.41, 7.48, 8.69, 5.26, 4.08, 3.8, 5.09, 7.14, 3.52, 3.79, 5.3, 8.77, 9.19, 8.14, 10.22, 10.02, 10.86, 8.13, 9.07, 7.82, 8.58, 5.77, 3.59, 6.59, 6.22, 5.04, 5.42, 6.13, 7.02, 6.09, 5.28, 5.34, 8.03, 7.8], "l0": [0, -0.38, -1.25, 1.73, 1.38, 2.91, 3.25, -0.27, -0.23, 0.52, 0.73, 6.93, 7.98, 9.2, 5.75, 4.56, 4.28, 5.59, 7.64, 4.01, 4.27, 5.8, 9.28, 9.51, 8.46, 10.55, 10.34, 11.19, 8.45, 9.39, 8.13, 8.9, 6.09, -2.35, -1.49, -1.84, -2.92, -2.61, -1.96, -1.12, -1.98, -2.73, -2.67, -0.19, -0.37], "l2": [0, -0.38, -1.25, 1.89, 1.49, 2.84, 3.0, -0.51, -0.48, 0.27, 0.33, 5.99, 7.0, 8.29, 4.87, 3.69, 3.42, 4.71, 6.75, 3.14, 3.4, 4.92, 8.37, 9.55, 8.45, 10.54, 10.34, 11.18, 8.44, 9.39, 8.13, 8.9, 6.08, 2.64, 8.09, 7.48, 6.3, 6.66, 7.38, 8.22, 7.28, 6.67, 6.74, 9.46, 9.22], "l3": [0, -0.38, -1.25, 1.89, 1.57, 2.9, 3.22, -0.16, -0.12, 0.63, 0.69, 5.81, 6.98, 8.22, 4.8, 3.62, 3.34, 4.63, 6.67, 3.07, 3.33, 4.84, 8.29, 9.48, 7.4, 9.47, 9.27, 10.11, 7.39, 8.33, 7.08, 7.84, 5.05, 1.73, 3.41, 2.73, 1.64, 1.96, 2.65, 3.43, 2.53, 1.87, 1.93, 4.52, 4.3]}   # fixed study to 22 Dec 2026
    lines("delay", "v5c return since June, by trading delay", [(d["l1"], G, 3, 1, "1 day"), (d["l0"], B, 3, 1, "None"), (d["l2"], G, 2, .55, "2 days"), (d["l3"], G, 2, .35, "3 days")], ("June 2026", "December"))
    t, c = 0.0, [0.0]
    for r in csv.DictReader(open(ROOT / "outputs/gotobi-standard-1.3/gotobi-trades.csv")): t += float(r["netPips"]); c.append(t)
    lines("gotobi", "Total pips after costs, backtest", [(c, G, 3, 1, f"{c[-1]:,.0f} pips")], ("2019", "2026"))
    px = json.loads((ROOT / "data/px/TMDX.json").read_text(encoding="utf-8")); day, cl = px["d0"], []
    for gap, p in zip([0] + px["d"], px["p"]):
        day += gap
        if day >= 20605: cl.append(p)   # 1 June 2026, the day I bought
    lines("transmedics", "TransMedics share price since I bought", [(cl, G, 3, 1, f"${cl[-1]:.0f}")], (f"${cl[0]:.0f} on 1 June 2026", "Now"))
    bars("nvidia", "Price to forecast earnings, 7 Dec 2026", [31.0, 24.1, 16.1, 14.8, 12.9, 7.9], ["Intel", "AMD", "Broadcom", "TSMC", "Qualcomm", "Nvidia"], lambda v: f"{v:.1f}x", 5)
    bars("staples", "Largest holdings, share of the fund", [20.75, 11.35, 9.52, 9.31, 5.54], ["Nestlé", "Unilever", "L'Oréal", "BAT", "AB InBev"], lambda v: f"{v:.1f}%", 0)
    bars("shell", "Value per share at each oil price", [12.4, 21.6, 30.8, 39.9, 49.1, 58.3], ["$50", "$60", "$70", "$80", "$90", "$100"], lambda v: f"${v:.0f}", 2, (46.81, "Share price $46.81"))
    bars("unilever", "Value per share at each profit margin", [38.4, 41.2, 44.0, 46.7, 49.5], ["18%", "19%", "20%", "21%", "22%"], lambda v: f"£{v:.0f}", 2, (50.11, "Share price £50.11"))
    bars("harbour", "Yearly return in each case, buying at £180m", [18.0, 5.5, 4.4, 1.4], ["Base case", "Growth stalls", "Margins fall", "Recession"], lambda v: f"{v:.1f}%", 0, (20, "Target 20%"))
    bars("regimes", "Forecast accuracy (R²) by days ahead", [.30, .52, .66, .81], ["5 days", "10 days", "21 days", "63 days"], lambda v: f"{v:.2f}", 3)
    lines("tracker", "An example portfolio against an index fund", [(EX, S, 4, 1, "Portfolio"), (EXI, G, 3, 1, "S&P 500 fund")], ("2022", "2026"))


if __name__ == "__main__":
    main()
