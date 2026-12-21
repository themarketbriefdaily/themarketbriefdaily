/* Exercise navigation behavior without network, scene code or changing site state. */
const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync(require('node:path').join(__dirname,'../assets/site-transitions.js'),'utf8');
function page(href,storage=new Map(),reduce=false){
 const listeners={},root={dataset:{},style:{setProperty(){}},classList:{toggle(){}}};
 const context={URL,URLSearchParams,Date,location:new URL(href),matchMedia:()=>({matches:reduce}),sessionStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},document:{documentElement:root,addEventListener:(k,v)=>listeners[k]=v},addEventListener:(k,v)=>listeners[k]=v};
 vm.runInNewContext(script,context);
 return {root,listeners,storage,click(to,options={}){const link={href:to,target:options.target||'',hasAttribute:name=>name==='download'&&!!options.download};listeners.click({defaultPrevented:false,button:0,target:{closest:()=>link},...options});return link.href;}};
}
const origin='https://themarketbriefdaily.com',key='mbd-page-journey';
let home=page(origin+'/?motion=full');
assert.equal(home.click(origin+'/investment-research.html'),origin+'/investment-research.html?motion=full');
let research=page(origin+'/investment-research.html?motion=full',home.storage);
assert.equal(research.root.dataset.navigationDirection,'up');assert.equal(research.root.dataset.mbdArrival,'true');assert.equal(home.storage.size,0);
research.click(origin+'/');let back=page(origin+'/',research.storage);
assert.equal(back.root.dataset.navigationDirection,'down');
for(const args of [[origin+'/#explore',{}],['https://example.com/',{}],[origin+'/aurora/',{ctrlKey:true}],[origin+'/file.pdf',{download:true}],[origin+'/aurora/',{target:'_blank'}]]){
 let p=page(origin+'/');p.click(...args);assert.equal(p.storage.size,0,JSON.stringify(args));
}
let expired=new Map([[key,JSON.stringify({from:origin+'/',to:origin+'/aurora/',at:Date.now()-20000,direction:'up'})]]);
assert.equal(page(origin+'/aurora/',expired).root.dataset.mbdArrival,undefined);
let mismatch=new Map([[key,JSON.stringify({from:origin+'/',to:origin+'/aurora/',at:Date.now(),direction:'up'})]]);
assert.equal(page(origin+'/about.html',mismatch).root.dataset.mbdArrival,undefined);
let locked=page(origin+'/');locked.storage.set(key,'not json');assert.doesNotThrow(()=>page(origin+'/aurora/',locked.storage));
let restored=page(origin+'/aurora/');restored.listeners.pageswap({activation:{entry:{url:origin+'/investment-research.html'}}});
assert.equal(JSON.parse(restored.storage.get(key)).direction,'down');
let normal=page(origin+'/investment-research.html',new Map(),true),skipped=0;
normal.listeners.pagereveal({viewTransition:{skipTransition(){skipped++;},ready:Promise.resolve(),finished:Promise.resolve()}});
assert.equal(skipped,1);assert.equal(normal.root.dataset.navigationState,'reduced-motion');
console.log('PASS: directional journeys, preview continuity, native history, expired/stale markers, downloads/external/modified links and reduced motion.');
