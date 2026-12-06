"""Merge a public company-directory snapshot into the existing research screen.

Directory only: not a historical membership archive, price feed or broker universe.
"""
from pathlib import Path
from datetime import datetime,timezone
from urllib.request import Request,urlopen
import csv,io,json,hashlib,re,shutil

ROOT=Path(__file__).resolve().parents[1]
URL='https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv'

def merge(existing,raw,stamp):
    rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    if not 450<=len(rows)<=650 or not {'Symbol','Security','GICS Sector'}.issubset(rows[0]):raise ValueError('Unexpected directory schema or size')
    items=[dict(r) for r in existing['items']];lookup={r['symbol']:r for r in items};added=[]
    for r in rows:
        symbol=r['Symbol'].strip().replace('.','-')
        if not re.fullmatch(r'[A-Z0-9][A-Z0-9-]{0,19}',symbol) or not r['Security'].strip():raise ValueError('Unrecognized directory symbol')
        if symbol not in lookup:
            item={'symbol':symbol,'name':r['Security'].strip(),'group':'US broad equities','market':'US','type':'Stock'}
            items.append(item);lookup[symbol]=item;added.append(symbol)
        lookup[symbol].update(sector=r['GICS Sector'],directorySource=URL,directoryRetrievedAt=stamp)
    return {'version':'expanded-'+stamp[:10],'items':items,'directorySource':URL,'directorySHA256':hashlib.sha256(raw).hexdigest(),'directoryRetrievedAt':stamp,'directoryRows':len(rows),'scope':'Public constituents snapshot plus curated US/UK equities and ETFs. Not certified live index membership or a point-in-time backtest universe.'},added

def main():
    path=ROOT/'config/equity-screen-universe.json';old=json.loads(path.read_text(encoding='utf-8'))
    freeze=ROOT/'outputs/felix-backtest-20261109/universe.json'
    if not freeze.exists():freeze.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,freeze)
    with urlopen(Request(URL,headers={'User-Agent':'MarketBriefDaily-research/1.0'}),timeout=20) as response:raw=response.read()
    result,added=merge(old,raw,datetime.now(timezone.utc).isoformat());path.write_text(json.dumps(result,indent=2),encoding='utf-8')
    out=ROOT/'outputs/equity-universe-expansion.json';out.write_text(json.dumps({'before':len(old['items']),'after':len(result['items']),'added':added,'source':URL,'retrievedAt':result['directoryRetrievedAt']},indent=2),encoding='utf-8')
    print(json.dumps({'before':len(old['items']),'after':len(result['items']),'added':len(added)}))
if __name__=='__main__':main()
