export const validSymbol = value => typeof value === 'string' && /^[A-Z0-9^][A-Z0-9.^=\-]{0,19}$/.test(value);
export function holding(value) {
  const symbol=String(value.symbol||'').trim().toUpperCase(), quantity=Number(value.quantity), cost=Number(value.average_cost_gbp);
  if(!validSymbol(symbol)||!Number.isFinite(quantity)||quantity<=0||quantity>1e12||!Number.isFinite(cost)||cost<0||cost>1e12)throw Error('Each holding needs a valid symbol, positive quantity and a non-negative average cost in GBP.');
  if(String(value.quantity).trim()===''||String(value.average_cost_gbp).trim()==='')throw Error('Quantity and GBP cost cannot be blank.');
  return {id:value.id||crypto.randomUUID(),symbol,quantity,average_cost_gbp:cost,account:String(value.account||'Personal').trim().slice(0,50)||'Personal'};
}
export function parseCSV(text){
  if(text.length>1000000)throw Error('CSV must be smaller than 1 MB.');
  const rows=[];let row=[],cell='',quoted=false;
  text=text.replace(/^\uFEFF/,'');
  for(let i=0;i<text.length;i++){
    const c=text[i];
    if(c==='"'){if(quoted&&text[i+1]==='"'){cell+='"';i++;}else quoted=!quoted;}
    else if(c===','&&!quoted){row.push(cell);cell='';}
    else if((c==='\n'||c==='\r')&&!quoted){if(c==='\r'&&text[i+1]==='\n')i++;row.push(cell);if(row.some(x=>x.trim()))rows.push(row);row=[];cell='';}
    else cell+=c;
  }
  if(quoted)throw Error('CSV has an unclosed quoted field.');
  row.push(cell);if(row.some(x=>x.trim()))rows.push(row);
  if(rows.length<2||rows.length>501)throw Error('Import 1–500 holdings.');
  const headers=rows.shift().map(x=>x.trim().toLowerCase());
  for(const name of ['symbol','quantity','average_cost_gbp'])if(!headers.includes(name))throw Error('Required CSV columns: symbol, quantity, average_cost_gbp; optional: account.');
  if(new Set(headers).size!==headers.length)throw Error('CSV column names must be unique.');
  return rows.map((values,i)=>{
    if(values.length!==headers.length)throw Error(`CSV row ${i+2} has the wrong number of fields.`);
    try{return holding(Object.fromEntries(headers.map((key,j)=>[key,values[j]])));}catch(e){throw Error(`Row ${i+2}: ${e.message}`);}
  });
}
export function gbpPrice(quote,fx){
  if(!quote||!Number.isFinite(quote.price)||quote.price<=0)return null;
  if(quote.currency==='GBp'||quote.currency==='GBX')return quote.price/100;
  if(quote.currency==='GBP')return quote.price;
  if(quote.currency==='USD'&&Number.isFinite(fx?.price)&&fx.price>0)return quote.price/fx.price;
  return null;
}
export function portfolio(holdings,quotes,fx){
  const rows=holdings.map(h=>{
    const quote=quotes.get(h.symbol),price=gbpPrice(quote,fx),value=price===null?null:h.quantity*price,cost=h.quantity*h.average_cost_gbp;
    return {...h,quote,value,cost,pnl:value===null?null:value-cost};
  });
  return {rows,value:rows.reduce((s,r)=>s+(r.value??0),0),cost:rows.reduce((s,r)=>s+r.cost,0),
    pnl:rows.filter(r=>r.value!==null).reduce((s,r)=>s+r.pnl,0),unpriced:rows.filter(r=>r.value===null).length};
}
export function csvCell(value){let s=String(value);if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';}
export function freshForAlerts(quote,now=Date.now()){const stamp=Date.parse(quote?.quoteTime);return !quote?.stale&&Number.isFinite(quote?.price)&&Number.isFinite(stamp)&&now-stamp>=-300000&&now-stamp<=1800000;}
export function movingAverage(bars,n){let sum=0;const values=[];for(let i=0;i<bars.length;i++){sum+=bars[i].close;if(i>=n)sum-=bars[i-n].close;if(i>=n-1)values.push({time:bars[i].time,value:sum/n});}return values;}
