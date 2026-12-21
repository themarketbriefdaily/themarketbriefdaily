"""Export the completed isolated research replay as a shareable performance figure."""
import csv,json
from datetime import date
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from backtest_felix_patterns import REPO,load_history
from pathlib import Path
import os

def main():
    out=REPO/'outputs/felix-backtest-20261109';summary=json.loads((out/'summary.json').read_text())
    with (out/'daily-nav.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    dates=[date.fromisoformat(r['date']) for r in rows];nav=np.array([float(r['NAV_USD']) for r in rows])
    cache=Path(os.environ['LOCALAPPDATA'])/'MarketBriefDaily/Research/felix-backtest-20261109'
    source=load_history('SPY',cache,True);bars=[b for b in source['bars'] if rows[0]['date']<=b['time']<=rows[-1]['date']]
    lookup={b['time']:b['close']/bars[0]['open']/1.001*100000 for b in bars};spy=np.array([lookup[r['date']] for r in rows])
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.facecolor':'#080b10','figure.facecolor':'#080b10','text.color':'#e3e6eb','axes.labelcolor':'#bdc8d8','xtick.color':'#a0adbd','ytick.color':'#a0adbd','axes.edgecolor':'#364152','grid.color':'#303a47'})
    fig,(ax,ddax)=plt.subplots(2,1,figsize=(13,8),sharex=True,gridspec_kw={'height_ratios':[2.2,1]},layout='constrained')
    for values,label,color in [(nav,'Pattern strategy','#ffb000'),(spy,'SPY / price return','#61b8ff'),(50000+.5*spy,'50% SPY + 50% cash','#a0a9b5')]:
        ax.plot(dates,values/1000,label=label,color=color,lw=1.6)
        dd=100*(values/np.maximum.accumulate(np.r_[100000,values])[1:]-1);ddax.plot(dates,dd,color=color,lw=1)
    ax.set_title('FELIX PATTERN RESEARCH / NEXT-OPEN REPLAY',loc='left',color='#ffb000',fontweight='bold',pad=22)
    ax.set_ylabel('Portfolio value / USD thousands');ax.legend(facecolor='#111722',edgecolor='#364152',labelcolor='#e3e6eb',loc='upper left');ax.grid(alpha=.5)
    ddax.set_ylabel('Drawdown / %');ddax.grid(alpha=.5);ddax.axhline(0,color='#888',lw=.5)
    ddax.set_xlabel('2017–2026 · Current-universe survivorship bias · Dividends and taxes excluded · Zero cash yield')
    fig.savefig(out/'equity-and-drawdown.png',dpi=160)
    print(out/'equity-and-drawdown.png')
if __name__=='__main__':main()
