from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];p=ROOT/'assets/hub/hub.mjs';s=p.read_text(encoding='utf-8')
s="import * as studies from './indicators.mjs';\n"+s
s=s.replace("state.chartSymbol=null;\nconst fmt", "state.chartSymbol=null;state.indicators={volume:true,sma:false,ema:false,bollinger:false,rsi:false,macd:false};state.studySeries=[];state.desk=null;\nconst fmt",1)
a=s.index('function makeChart(){');b=s.index('function updateChart(){',a)
s=s[:a]+'''function makeChart(){
 if(!window.LightweightCharts){$('chart-empty').hidden=false;$('price-chart').hidden=true;return false;}
 if(state.chart)state.chart.remove();state.chartSymbol=null;const L=window.LightweightCharts;
 state.chart=L.createChart($('price-chart'),{autoSize:true,layout:{background:{type:'solid',color:'#ffffff'},textColor:'#8a94a4',fontFamily:'Inter, Arial, sans-serif',fontSize:10,attributionLogo:true,panes:{separatorColor:'#eef0f5',separatorHoverColor:'#e2e7f0',enableResize:true}},grid:{vertLines:{color:'#f0f2f6',style:2},horzLines:{color:'#f0f2f6',style:2}},rightPriceScale:{borderColor:'#edf0f5',scaleMargins:{top:.08,bottom:.14}},timeScale:{borderColor:'#edf0f5',rightOffset:3,timeVisible:false},crosshair:{mode:0,vertLine:{color:'#a9b3c4',width:1,style:3,labelBackgroundColor:'#75849b'},horzLine:{color:'#a9b3c4',width:1,style:3,labelBackgroundColor:'#75849b'}},handleScroll:true,handleScale:true});
 state.series=state.chart.addSeries(state.line?L.AreaSeries:L.CandlestickSeries,state.line?{lineColor:'#5477c3',topColor:'#6389d822',bottomColor:'#6389d800',lineWidth:2}:{upColor:'#089981',downColor:'#f23645',borderVisible:false,wickUpColor:'#089981',wickDownColor:'#f23645'});
 const line=(color,pane=0)=>state.chart.addSeries(L.LineSeries,{color,lineWidth:1,lastValueVisible:false,priceLineVisible:false,crosshairMarkerVisible:false},pane);
 state.smaSeries=[line('#d29a49'),line('#718cc9')];state.volume=state.chart.addSeries(L.HistogramSeries,{priceFormat:{type:'volume'},priceScaleId:'volume',lastValueVisible:false,priceLineVisible:false});state.volume.priceScale().applyOptions({scaleMargins:{top:.88,bottom:0},visible:false});
 state.studySeries=[];let pane=1;
 if(state.indicators.ema)state.studySeries.push({kind:'ema',series:line('#ad73bb')});
 if(state.indicators.bollinger)for(const part of ['upper','middle','lower'])state.studySeries.push({kind:'bollinger',part,series:line(part==='middle'?'#92a8d4':'#7298cf')});
 if(state.indicators.rsi){const series=line('#8a64c6',pane++);series.createPriceLine({price:70,color:'#d3c9e6',lineWidth:1,lineStyle:2,axisLabelVisible:false,title:'70'});series.createPriceLine({price:30,color:'#d3c9e6',lineWidth:1,lineStyle:2,axisLabelVisible:false,title:'30'});state.studySeries.push({kind:'rsi',series});}
 if(state.indicators.macd){state.studySeries.push({kind:'macd',part:'histogram',series:state.chart.addSeries(L.HistogramSeries,{lastValueVisible:false,priceLineVisible:false},pane)});for(const [part,color] of [['line','#668ac9'],['signal','#dd9a63']])state.studySeries.push({kind:'macd',part,series:line(color,pane)});}
 for(const panel of state.chart.panes().slice(1))panel.setHeight(105);
 const rangeDate=t=>typeof t==='object'?`${t.year}-${String(t.month).padStart(2,'0')}-${String(t.day).padStart(2,'0')}`:String(t);
 state.chart.timeScale().subscribeVisibleTimeRangeChange(range=>{if(range)$('chart-context-text').textContent=rangeDate(range.from)+' → '+rangeDate(range.to)+' · closed daily bars';});
 state.chart.subscribeCrosshairMove(param=>{const bar=param.seriesData.get(state.series);if(!bar)return;const stamp=typeof param.time==='object'?`${param.time.year}-${param.time.month}-${param.time.day}`:param.time;$('ohlc-line').textContent=state.line?`${stamp}   CLOSE ${fmt(bar.value,4)}`:`${stamp}   O ${fmt(bar.open)}   H ${fmt(bar.high)}   L ${fmt(bar.low)}   C ${fmt(bar.close)}`;});return true;
}
function updateStudies(bars){
 [50,200].forEach((n,i)=>{state.smaSeries[i].setData(studies.sma(bars,n));state.smaSeries[i].applyOptions({visible:state.indicators.sma});});
 state.volume.applyOptions({visible:state.indicators.volume});state.volume.setData(bars.filter(b=>Number.isFinite(b.volume)).map(b=>({time:b.time,value:b.volume,color:b.close>=b.open?'#08998128':'#f2364525'})));
 const cache={};for(const spec of state.studySeries){if(!cache[spec.kind])cache[spec.kind]=studies[spec.kind](bars,spec.kind==='ema'?20:undefined);let values=spec.part?cache[spec.kind][spec.part]:cache[spec.kind];if(spec.part==='histogram')values=values.map(x=>({...x,color:x.value>=0?'#08998199':'#f2364599'}));spec.series.setData(values);}
 const chips=$('indicator-chips');chips.replaceChildren();for(const [key,title] of Object.entries({volume:'Volume',sma:'SMA 50 / 200',ema:'EMA 20',bollinger:'BB 20, 2',rsi:'RSI 14',macd:'MACD 12, 26, 9'}))if(state.indicators[key]){const chip=node('span','indicator-chip',title);chip.prepend(node('i'));chips.append(chip);}
}
''' +s[b:]
a=s.index(' [50,200].forEach',s.index('function updateChart(){'));b=s.index(' if(visible)',a)
s=s[:a]+" updateStudies(bars);\n"+s[b:]
s=s.replace("$('chart-context-text').textContent=bars.length+' completed daily bars · SMA uses full history';", "$('chart-context-text').textContent=bars.length+' completed daily bars · studies use full history';renderInstrument();")
s=s.replace("if(!bars.length)return;if(!state.chart", "renderInstrument();if(!bars.length)return;if(!state.chart")
s=s.replace("persist();renderWatchlist();renderResearch();renderNews();", "persist();renderWatchlist();renderResearch();renderNews();renderInstrument();if(state.desk==='analysts')loadAnalysts();if(state.desk==='statements')loadStatements();")
a=s.index('function switchDesk(');b=s.index('function openHolding(',a)
s=s[:a]+'''function switchDesk(name){
 const names=['research','news','alerts','analysts','statements'];if(!names.includes(name))return;state.desk=name;
 $('research-drawer').hidden=false;document.querySelector('.watchlist').hidden=true;
 for(const key of names){$('desk-'+key).hidden=key!==name;$('tab-'+key).setAttribute('aria-selected',String(key===name));}
 $('drawer-title').textContent={research:'AI analysis',news:'Financial news',alerts:'Your alerts',analysts:'Analyst research',statements:'Financial statements'}[name];
 if(name==='news')renderNews();if(name==='alerts')renderAlerts();if(name==='analysts')loadAnalysts();if(name==='statements')loadStatements();
}
''' +s[b:]
s=s.replace("if(target.dataset.scroll)$(target.dataset.scroll).scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});", "if(target.dataset.scroll)openDock('holdings');if(target.dataset.dock)openDock(target.dataset.dock);")
s=s.replace("if(target.dataset.symbol)selectSymbol(target.dataset.symbol);", "if(target.dataset.symbol){selectSymbol(target.dataset.symbol);if($('symbol-dialog').open)$('symbol-dialog').close();}")
a=s.index("$('chart-sma').onclick=");b=s.index("$('chart-fullscreen').onclick",a)
s=s[:a]+"$('chart-sma').onclick=openIndicators;$('chart-reset').onclick=rangeChart;\n"+s[b:]
# Extra UI functions stay in the same module, so they share selected-symbol state.
extra='''
function externalLink(text,url,cls=''){const a=node('a',cls,text);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a;}
function renderInstrument(){
 $('toolbar-symbol').textContent=state.symbol;const q=state.quotes.get(state.symbol),box=$('instrument-detail');box.replaceChildren();
 box.append(node('h3','',q?.name||state.symbol),node('div','detail-symbol',state.symbol+' · '+(q?.exchange||'Public market data')),node('div','detail-price',priceLabel(q)),node('div','detail-change '+(q?.changePercent>=0?'positive':'negative'),Number.isFinite(q?.changePercent)?signed(q.changePercent):'Quote unavailable'));
 box.append(node('div','detail-meta',(q?.sessionOpen?'Regular session':'Outside regular session')+' · '+(q?.currency||'native units')),node('div','detail-meta',q?.quoteTime?dateLabel(q.quoteTime):'Waiting for public data'));
 const actions=node('div','detail-actions');for(const [name,label] of [['news','News'],['analysts','Analysts'],['statements','Financials']]){const b=node('button','',label);b.type='button';b.dataset.desk=name;actions.append(b);}box.append(actions);
}
function openDock(name){const dock=$('portfolio-dock'),close=!dock.hidden&&dock.dataset.active===name;dock.hidden=close;dock.dataset.active=close?'':name;$('dock-holdings').hidden=name!=='holdings';$('dock-accounts').hidden=name!=='accounts';$('close-dock').hidden=close;document.querySelectorAll('[data-dock]').forEach(b=>b.setAttribute('aria-expanded',String(!close&&b.dataset.dock===name)));}
function openIndicators(){for(const key of Object.keys(state.indicators))$('indicator-form').elements[key].checked=state.indicators[key];$('indicator-dialog').showModal();}
let searchTimer,searchSequence=0;
function openSearch(){clearTimeout(searchTimer);searchSequence++;$('symbol-query').value='';$('symbol-dialog').showModal();$('symbol-query').focus();const results=$('symbol-results');results.replaceChildren();for(const symbol of state.watchlist)appendSearchResult({symbol,name:state.quotes.get(symbol)?.name||'Watchlist instrument',exchange:state.quotes.get(symbol)?.exchange||'',type:'WATCHLIST'});}
function appendSearchResult(item){const button=node('button','search-result');button.type='button';button.dataset.symbol=item.symbol;const company=node('span','result-name',item.name);company.append(node('span','result-type',item.type));button.append(node('strong','',item.symbol),company,node('small','',item.exchange||''));$('symbol-results').append(button);}
async function searchSymbols(){const query=$('symbol-query').value.trim(),sequence=++searchSequence,box=$('symbol-results');box.replaceChildren(node('p','search-message',query?'Searching public symbol directory…':'Type a company name or ticker.'));if(!query)return;
 try{const result=await api('/api/hub/search?q='+encodeURIComponent(query));if(sequence!==searchSequence)return;box.replaceChildren();for(const item of result.items)appendSearchResult(item);if(!result.items.length)box.append(node('p','search-message','No matching instruments. Try the full company name or an exchange ticker.'));}
 catch(e){if(sequence===searchSequence)box.replaceChildren(node('p','search-message',e.message+'. You can still use a saved watchlist symbol.'));}
}
let analystSequence=0,statementSequence=0;const analystCache=new Map(),statementCache=new Map();
function tradingViewForecast(symbol,exchange){const exchanges={NMS:'NASDAQ',NGM:'NASDAQ',NCM:'NASDAQ',NASDAQ:'NASDAQ',NYQ:'NYSE',NYSE:'NYSE',LSE:'LSE',LONDON:'LSE',PCX:'AMEX'};let venue=exchanges[(exchange||'').toUpperCase()],ticker=symbol;if(symbol.endsWith('.L')){venue='LSE';ticker=symbol.slice(0,-2);}return venue&&/^[A-Z0-9.-]+$/.test(ticker)?'https://www.tradingview.com/symbols/'+venue+'-'+ticker+'/forecast/':'https://www.tradingview.com/symbols/';}
async function loadAnalysts(){const symbol=state.symbol,sequence=++analystSequence,box=$('analyst-content');box.replaceChildren(node('p','data-empty','Loading analyst coverage for '+symbol+'…'));
 try{let data=analystCache.get(symbol);if(!data){data=await api('/api/hub/analysts?symbol='+encodeURIComponent(symbol));analystCache.set(symbol,data);}if(sequence!==analystSequence||symbol!==state.symbol)return;box.replaceChildren();
  const links=node('div','data-links');links.append(externalLink('TradingView forecasts ↗',tradingViewForecast(symbol,state.quotes.get(symbol)?.exchange)),externalLink('Yahoo analysis ↗',data.sourceUrl));box.append(links);
  if(!data.available)box.append(node('p','data-empty','No analyst consensus supplied for this instrument. Coverage varies by exchange and security type.'));
  const grid=node('div','target-grid');for(const [key,label] of [['low','Low target'],['mean','Mean target'],['high','High target']]){const card=node('article');card.append(node('small','',label),node('strong','',fmt(data.targets[key])));grid.append(card);}if(Object.values(data.targets).some(Number.isFinite)){box.append(node('h3','','Analyst price targets · '+(data.currency||'provider units')),grid,node('p','data-meta','Provider aggregate. Target horizon and contributor dates are not supplied consistently.'));}
  const ratings=data.ratings.find(r=>r.period==='0m')||data.ratings[0];if(ratings){box.append(node('h3','','Consensus recommendations · '+ratings.period));const total=['strongBuy','buy','hold','sell','strongSell'].reduce((n,k)=>n+(ratings[k]??0),0);for(const [key,label,color] of [['strongBuy','Strong buy','#089981'],['buy','Buy','#54b49b'],['hold','Hold','#d8b472'],['sell','Sell','#ed9295'],['strongSell','Strong sell','#f23645']]){const row=node('div','rating-row'),bar=node('i');bar.style.width=(total?((ratings[key]??0)/total*110):0)+'px';bar.style.background=color;row.append(node('span','',label),bar,node('strong','',Number.isFinite(ratings[key])?String(ratings[key]):'Unavailable'));box.append(row);}}
  if(data.changes.length)box.append(node('h3','','Recent broker rating changes'));for(const change of data.changes){const row=node('div','rating-change');row.append(node('small','',change.date+' · '+change.firm),node('span','',(change.fromGrade?change.fromGrade+' → ':'')+(change.toGrade||change.action)));box.append(row);}
  box.append(node('p','data-meta','Retrieved '+dateLabel(data.fetchedAt)+' · '+data.source),node('p','',data.scope+' Full broker reports may require access through the publisher.'));
 }catch(e){if(sequence===analystSequence)box.replaceChildren(node('p','data-empty',e.message+'. No analyst values have been invented.'));}
}
async function loadStatements(){const symbol=state.symbol,frequency=$('statement-frequency').value,key=symbol+'|'+frequency,sequence=++statementSequence,box=$('statement-content');box.replaceChildren(node('p','data-empty','Loading '+frequency+' statements for '+symbol+'…'));
 try{let data=statementCache.get(key);if(!data){data=await api('/api/hub/statements?symbol='+encodeURIComponent(symbol)+'&frequency='+frequency);statementCache.set(key,data);}if(sequence!==statementSequence||symbol!==state.symbol)return;box.replaceChildren();
  if(!data.available)box.append(node('p','data-empty','Company statements are unavailable for this instrument. Funds, indices, currencies and crypto may not have company financial statements.'));
  else{box.append(node('p','','Financial currency: '+(data.financialCurrency||'unavailable')+'. '+data.unitNote));const links=node('div','data-links');for(const [kind,label] of [['all','↓ Download all · ZIP'],['income','Income · CSV'],['balance','Balance sheet · CSV'],['cash','Cash flow · CSV']])if(kind==='all'||data.tables[kind].rows.length){const a=node('a','',label);a.href='/api/hub/statements/download?symbol='+encodeURIComponent(symbol)+'&frequency='+frequency+'&kind='+kind;a.download='';links.append(a);}box.append(links);
   for(const kind of ['income','balance','cash']){const info=data.tables[kind];if(!info.rows.length)continue;box.append(node('h3','',info.title));const wrap=node('div','statement-preview'),table=node('table'),head=node('thead'),tr=node('tr');tr.append(node('th','','Metric'));for(const period of info.periods.slice(0,2))tr.append(node('th','',period));head.append(tr);table.append(head);const body=node('tbody');for(const row of info.rows.slice(0,12)){const tr=node('tr');tr.append(node('td','',row.label));for(const v of row.values.slice(0,2))tr.append(node('td','',fmt(v,Math.abs(v??0)<100?2:0)));body.append(tr);}table.append(body);wrap.append(table);box.append(wrap);}}
  if(data.filings.length){box.append(node('h3','','Original company / regulator filings'));for(const filing of data.filings)box.append(externalLink(filing.title+' · '+filing.date+' ↗',filing.url,'filing-link'));}
  box.append(externalLink('View source financials ↗',data.sourceUrl),node('p','data-meta','Retrieved '+dateLabel(data.fetchedAt)+' · '+data.source),node('p','',data.scope));
 }catch(e){if(sequence===statementSequence)box.replaceChildren(node('p','data-empty',e.message+'. No substitute statements are shown.'));}
}
$('open-symbol-search').onclick=openSearch;$('symbol-query').oninput=()=>{clearTimeout(searchTimer);searchSequence++;searchTimer=setTimeout(searchSymbols,300);};
$('symbol-query').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();$('symbol-results').querySelector('button')?.click();}};
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(!$('symbol-dialog').open)openSearch();}});
$('open-indicators').onclick=openIndicators;$('toolbar-alert').onclick=openAlert;
$('indicator-form').onsubmit=e=>{e.preventDefault();for(const key of Object.keys(state.indicators))state.indicators[key]=e.target.elements[key].checked;const range=state.chart?.timeScale().getVisibleRange();makeChart();updateChart();if(range)state.chart.timeScale().setVisibleRange(range);$('indicator-dialog').close();};
$('close-drawer').onclick=()=>{state.desk=null;$('research-drawer').hidden=true;document.querySelector('.watchlist').hidden=false;};
$('close-dock').onclick=()=>openDock($('portfolio-dock').dataset.active);$('statement-frequency').onchange=loadStatements;
const indicatorChips=node('div','indicator-chips');indicatorChips.id='indicator-chips';document.querySelector('.chart-toolbar').append(indicatorChips);
'''
s=s.replace('function clock(){',extra+'\nfunction clock(){')
p.write_text(s,encoding='utf-8');print('Search, study panes, analysts and statement exports wired.')
