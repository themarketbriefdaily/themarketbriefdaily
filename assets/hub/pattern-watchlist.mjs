// Versioned full-history research views; no execution or backtest changes.
export const constructive=['horizontal_base','rising_base','recovery','continuation','heartbeat','rising_heartbeat','multiple_bottom'];
export const patternNames={heartbeat:'Heartbeat',rising_heartbeat:'Rising heartbeat',multiple_bottom:'Multiple bottom',horizontal_base:'Heartbeat / horizontal base',rising_base:'Rising base / higher lows',recovery:'Recovery',continuation:'Continuation',deteriorating:'Deteriorating',none:'No setup'};
export function watchRows(records,{pattern='constructive',query='',pinned=[]}={}){
 const pins=new Set(pinned),q=query.trim().toUpperCase();
 return records.filter(r=>{
  if(!r.id||!r.pattern)return false;
  if(q&&!(r.symbol+' '+r.name).toUpperCase().includes(q))return false;
  if(pattern==='pinned')return pins.has(r.symbol);
  if(!r.eligibleForRanking)return false;
  if(['entry_ready','watchlist'].includes(pattern))return r.entryResearch?.state===pattern;
  if(pattern==='history')return (r.historyCount||0)>0;
  const matches=r.historyMatches??r.matches;return pattern==='constructive'?matches?.some(x=>constructive.includes(x)):matches?.includes(pattern);
 }).sort((a,b)=>(b.entryResearch?.shapeScore??b.pattern.score??-1)-(a.entryResearch?.shapeScore??a.pattern.score??-1)||a.symbol.localeCompare(b.symbol));
}
export function chartSeries(scan,count=260,formation=null){
 const all=scan.chart,p=formation||scan.historyPatterns?.selected,offset=count==='pattern'&&p?Math.max(0,p.startIndex-20):count==='all'?0:Math.max(0,all.length-(Number(count)||260)),end=count==='pattern'&&p?Math.min(all.length,p.endIndex+22):all.length;
 return all.slice(offset,end).map((b,i)=>{const index=offset+i;return {...b,sourceIndex:index,ma200:index>=199?all.slice(index-199,index+1).reduce((s,x)=>s+x.close,0)/200:null};});
}
