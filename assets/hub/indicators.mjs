// Closed-bar calculations; no future values or gap-filling.
export function sma(bars, period) {
 const out=[];let sum=0;
 for(let i=0;i<bars.length;i++){sum+=bars[i].close;if(i>=period)sum-=bars[i-period].close;if(i>=period-1)out.push({time:bars[i].time,value:sum/period});}return out;
}
export function ema(bars, period) {
 if(bars.length<period)return [];let value=bars.slice(0,period).reduce((s,b)=>s+b.close,0)/period;
 const out=[{time:bars[period-1].time,value}],alpha=2/(period+1);
 for(let i=period;i<bars.length;i++){value+=alpha*(bars[i].close-value);out.push({time:bars[i].time,value});}return out;
}
export function bollinger(bars, period=20, deviations=2) {
 const middle=sma(bars,period),upper=[],lower=[];
 for(let i=period-1;i<bars.length;i++){const mean=middle[i-period+1].value,sd=Math.sqrt(bars.slice(i-period+1,i+1).reduce((s,b)=>s+(b.close-mean)**2,0)/period);upper.push({time:bars[i].time,value:mean+deviations*sd});lower.push({time:bars[i].time,value:mean-deviations*sd});}return {middle,upper,lower};
}
export function rsi(bars, period=14) {
 if(bars.length<=period)return [];let gain=0,loss=0;
 for(let i=1;i<=period;i++){const d=bars[i].close-bars[i-1].close;gain+=Math.max(d,0)/period;loss+=Math.max(-d,0)/period;}
 const score=()=>loss===0?(gain===0?50:100):100-100/(1+gain/loss),out=[{time:bars[period].time,value:score()}];
 for(let i=period+1;i<bars.length;i++){const d=bars[i].close-bars[i-1].close;gain=(gain*(period-1)+Math.max(d,0))/period;loss=(loss*(period-1)+Math.max(-d,0))/period;out.push({time:bars[i].time,value:score()});}return out;
}
export function macd(bars) {
 const fast=new Map(ema(bars,12).map(x=>[x.time,x.value]));
 const line=ema(bars,26).map(x=>({time:x.time,value:fast.get(x.time)-x.value}));
 const signal=ema(line.map(x=>({time:x.time,close:x.value})),9),signalMap=new Map(signal.map(x=>[x.time,x.value]));
 return {line,signal,histogram:line.filter(x=>signalMap.has(x.time)).map(x=>({time:x.time,value:x.value-signalMap.get(x.time)}))};
}
