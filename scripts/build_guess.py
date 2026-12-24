"""Builds data/guess.json for the home page game from data/market-game.json (prices exclude dividends)."""
import datetime as dt, json
from pathlib import Path
R = Path(__file__).resolve().parents[1] / "data"
D = json.loads((R / "market-game.json").read_text(encoding="utf-8")); I = {x["id"]: x for x in D["inst"]}; S = I["SPY"]["p"]
CASES = [("NVDA", "2022-09-02", "Sales of gaming chips had slumped. ChatGPT launched that November and demand for its AI chips took off."),
 ("META", "2021-10-29", "Apple's privacy changes hurt its adverts just as spending on virtual reality soared. Profits fell."),
 ("META", "2022-10-28", "The price already assumed profits would keep falling. The company cut costs and they recovered."),
 ("NFLX", "2021-10-22", "It lost subscribers in early 2022. The price had assumed years of growth, so it fell hard."),
 ("INTC", "2021-10-22", "The P/E looked cheap because profits were about to fall. A low P/E is only cheap if the earnings last."),
 ("XOM", "2020-11-06", "Demand for oil had collapsed in the pandemic. Vaccines arrived and the oil price recovered."),
 ("KO", "2019-10-25", "The pandemic closed the restaurants and stadiums that sell its drinks. The index recovered sooner."),
 ("ZM", "2020-12-04", "Offices reopened and growth slowed. The business was still growing, but not fast enough for the price."),
 ("KO", "2021-10-29", "Interest rates rose and the index fell. People kept buying soft drinks, so steady profits held the price up."),
 ("XOM", "2022-11-04", "Profits were near a peak, which made the P/E look low. The oil price eased and the shares went nowhere."),
 ("NFLX", "2023-10-20", "Charging for shared passwords and a cheaper plan with adverts brought in new subscribers.")]
out = []
for t, day, why in CASES:
    x = I[t]; i = (dt.date.fromisoformat(day) - dt.date(1970, 1, 1)).days - D["d0"]; assert i % 7 == 0, (t, day); i //= 7; s = x.get("s") or 0
    p = x["p"]; f = [r for r in x["f"] if r[0] <= i][-1]; px = p[i - s]
    out.append({"n": x["name"], "b": x["blind"], "d": day, "pe": round(px / f[1], 1) if f[1] and f[1] > 0 else None, "g": f[4],
                "p": [round(v / px * 100, 1) for v in p[max(0, i - 52 - s):i + 53 - s]], "k": min(52, i - s),
                "s": [round(S[i + j] / S[i] * 100, 1) for j in range(53)], "w": why})
    r = out[-1]; assert len(r["p"]) == r["k"] + 53; print(f"{r['n']:12} {day} P/E {r['pe']} growth {r['g']}% past {100/r['p'][0]-1:+.0%} next {r['p'][-1]/100-1:+.0%} index {r['s'][-1]/100-1:+.0%}")
(R / "guess.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
