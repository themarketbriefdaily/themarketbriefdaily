import * as THREE from '../../aurora/vendor/three.module.js';
import { paintLedRibbon } from '../../aurora/led-ribbon.js?v=foreground-1024';

/** Live information on two closed cylindrical belts, continuously orbiting the sculpture. */
export function createExchangeRibbons(scene,camera,renderer,layout){
 const ribbonScene=scene;
 const panel=document.getElementById('market-feed-items'),status=document.getElementById('market-feed-status'),stage=document.getElementById('stage');
 const bands=['quotes','news'].map(kind=>{
  const canvas=document.createElement('canvas');canvas.width=4096;canvas.height=1024;
  const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=THREE.RepeatWrapping;texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
  // Separate foreground depth: the M never cuts through or refracts a headline.
  const material=new THREE.MeshBasicMaterial({map:texture,side:THREE.FrontSide,toneMapped:false,transparent:false,depthWrite:true});
  material.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`#ifdef USE_MAP
   vec2 beltUv=vMapUv;if(!gl_FrontFacing)beltUv.x=1.-beltUv.x;diffuseColor*=texture2D(map,beltUv);
  #endif`);};
  const mesh=new THREE.Mesh(new THREE.CylinderGeometry(1,1,1,256,1,true),material);mesh.name=kind+' full orbital market belt';ribbonScene.add(mesh);
  return {kind,canvas,texture,mesh,items:[],status:'Connecting…',fetchedAt:null};
 });
 const prices=new Intl.NumberFormat('en-GB',{maximumFractionDigits:2,minimumFractionDigits:2});
 const time=s=>s?new Date(s).toLocaleTimeString('en-GB',{timeZone:'UTC',hour:'2-digit',minute:'2-digit'})+' UTC':'unavailable';
 function fitLettering(band){
  if(!band.resolution||!band.perimeter)return;
  // Equal pixels per world unit in both axes: an ellipse must not stretch a short strip.
  const r=band.resolution;
  band.texture.repeat.x=band.perimeter*r.height*r.scale/(band.height*r.width);
  band.texture.offset.x=-(band.phase||0)*band.texture.repeat.x/(Math.PI*2);
  if(stage)stage.dataset[band.kind+'TextRepeat']=band.texture.repeat.x.toFixed(3);
 }
 function label(item,kind){
  if(kind==='news')return `${item.source.toUpperCase()}  ·  ${item.title}`;
  if(!Number.isFinite(item.price))return `${item.label}  UNAVAILABLE`;
  return `${item.label}  ${prices.format(item.price)}  ${Number.isFinite(item.changePercent)?(item.changePercent>=0?'+':'')+item.changePercent.toFixed(2)+'%':'CHANGE N/A'}`;
 }
 function paint(band){
  const mobile=innerWidth<650;
  const prefix=band.kind==='quotes'?'MARKETS':'FINANCIAL NEWS';
  // Page the 1024px display rather than crushing every headline into a single GPU texture.
  const publishers=[...new Set(band.items.map(item=>item.source))];
  const headlines=publishers.map(name=>band.items.find(item=>item.source===name)).filter(Boolean).slice(0,3);
  const pool=band.kind==='news'?headlines:band.items,count=band.kind==='news'?(mobile?1:2):(mobile?3:innerWidth<1000?4:6),start=(band.cursor||0)*count;
  const source=pool.length?Array.from({length:Math.min(count,pool.length)},(_,i)=>pool[(start+i)%pool.length]):[];
  const entries=source.length?source.map(item=>({text:band.kind==='news'?`${item.source.toUpperCase()} · ${item.title.length>(mobile?80:110)?item.title.slice(0,mobile?77:107)+'…':item.title}`:label(item,band.kind),color:band.kind==='news'?'#f5f7f7':!Number.isFinite(item.price)||!Number.isFinite(item.changePercent)||item.changePercent===0?'#bec5c2':item.changePercent>0?'#00ff62':'#ff163c'})):[{text:band.status,color:'#bec5c2'}];
  const segments=[{text:prefix,color:band.kind==='quotes'?'#bec5c2':'#f5f7f7'},...entries];
  const resolution=paintLedRibbon(band.canvas,segments,Math.min(32768,renderer.capabilities.maxTextureSize),{fontSize:band.kind==='quotes'?560:416});band.resolution=resolution;
  if(stage){stage.dataset[band.kind+'TextureHeight']=String(resolution.height);stage.dataset[band.kind+'TextureWidth']=String(resolution.width);stage.dataset[band.kind+'LitPixels']=String(resolution.litPixels);}
  // A refreshed feed can change canvas dimensions; replace immutable GPU storage too.
  const previous=band.texture;
  band.texture=new THREE.CanvasTexture(band.canvas);band.texture.colorSpace=THREE.SRGBColorSpace;band.texture.wrapS=THREE.RepeatWrapping;band.texture.minFilter=THREE.LinearFilter;band.texture.magFilter=THREE.LinearFilter;band.texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
  band.mesh.material.map=band.texture;band.mesh.material.needsUpdate=true;previous.dispose();fitLettering(band);
 }
 function detail(){
  status.textContent=bands.map(b=>`${b.kind==='quotes'?'Quotes':'News'}: ${b.status}`).join(' · ');panel.replaceChildren();
  const note=document.createElement('p');note.textContent='Automatically refreshed provider data. Quotes may be delayed by venue; quote time and retrieval time are separate. No trading connection.';panel.append(note);
  for(const b of bands){
   const h=document.createElement('h3');h.textContent=(b.kind==='quotes'?'Yahoo Finance quotes':'Financial news · CNBC / MarketWatch / Investing.com')+' / fetched '+time(b.fetchedAt);panel.append(h);
   if(b.kind==='news'&&b.sources){for(const source of b.sources){const note=document.createElement('p');note.textContent=source.name+' · '+(source.available?'retrieved '+time(source.fetchedAt)+' · latest article '+new Date(source.newestPublishedAt).toLocaleDateString('en-GB',{timeZone:'UTC'}):'feed temporarily unavailable');panel.append(note);}}
   for(const item of b.items){const a=document.createElement('a');a.href=item.url||'#';a.target='_blank';a.rel='noopener noreferrer';a.textContent=label(item,b.kind)+(b.kind==='quotes'&&item.quoteTime?` · quote ${new Date(item.quoteTime).toLocaleString('en-GB',{timeZone:'UTC'})} UTC · ${item.session}`:b.kind==='news'?` · published ${new Date(item.publishedAt).toLocaleString('en-GB',{timeZone:'UTC'})} UTC`:'');panel.append(a);}
  }
 }
 async function refresh(band){
  if(band.loading)return;band.loading=true;
  try{
   const local=['127.0.0.1','localhost'].includes(location.hostname)&&location.port==='4398'?'http://127.0.0.1:4399':'';
   const response=await fetch(`${local}/api/market/${band.kind}`,{cache:'no-store',signal:AbortSignal.timeout(30000)}),data=await response.json();
   if(!response.ok||!Array.isArray(data.items)||!data.items.length)throw Error('Unavailable');
   band.items=data.items;band.sources=data.sources;band.fetchedAt=data.fetchedAt;band.status=(data.stale?'STALE · ':'Updated ')+time(data.fetchedAt)+(band.kind==='quotes'?' · delays vary':data.partial?' · some feeds unavailable':'');paint(band);
  }catch(error){band.status=band.items.length?'STALE · refresh unavailable':'UNAVAILABLE · retrying';if(!band.items.length)paint(band);}
  finally{band.loading=false;detail();}
 }
 function resize(){
  const mobile=innerWidth<650,wide=innerWidth>=1100;
  bands.forEach((band,i)=>{
   const radius=mobile?3.7:wide?4.85:4.2,height=band.kind==='quotes'?.40:.32;
   band.height=height;band.perimeter=Math.PI*(3*(radius+radius*.47)-Math.sqrt((3*radius+radius*.47)*(radius+3*radius*.47)));
   const mode=mobile?'phone':wide?'desktop':'tablet';if(band.layout!==mode){band.layout=mode;paint(band);}
   const geometry=new THREE.CylinderGeometry(radius,radius,height,256,1,true);geometry.scale(1,1,.47);
   band.mesh.geometry.dispose();band.mesh.geometry=geometry;
   if(!band.inner){band.inner=new THREE.Mesh(geometry,new THREE.MeshStandardMaterial({color:'#343a42',metalness:.8,roughness:.24,side:THREE.BackSide}));scene.add(band.inner);}else band.inner.geometry=geometry;
   band.mesh.position.set(layout().x,mobile?3.35-i*.50:3.57-i*.52,-.55);band.mesh.rotation.x=.08;band.inner.position.copy(band.mesh.position);band.inner.rotation.copy(band.mesh.rotation);
   if(!band.rails){band.rails=[-1,1].map(()=>{const mesh=new THREE.Mesh(new THREE.TorusGeometry(radius,.032,7,180),new THREE.MeshStandardMaterial({color:'#d1d7df',metalness:1,roughness:.21,emissive:'#ffc178',emissiveIntensity:0}));mesh.rotation.x=Math.PI/2+.08;mesh.scale.y=.47;scene.add(mesh);return mesh;});}
   band.rails.forEach((rail,j)=>{rail.geometry.dispose();rail.geometry=new THREE.TorusGeometry(radius,.032,7,180);rail.position.copy(band.mesh.position);rail.position.y+=(j?1:-1)*height*.57;});fitLettering(band);
  });
 }
 bands.forEach(paint);resize();bands.forEach(refresh);
 const timers=[setInterval(()=>{if(!document.hidden)refresh(bands[0]);},60000),setInterval(()=>{if(!document.hidden)refresh(bands[1]);},180000)];
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)bands.forEach(refresh);});window.addEventListener('pagehide',event=>{if(!event.persisted)timers.forEach(clearInterval);});
 return {resize,setWarmth(w){bands.forEach(b=>b.rails?.forEach(r=>r.material.emissiveIntensity=w*.35));},update(dt,animate){
  bands.forEach((band,i)=>{
   if(animate){band.phase=(band.phase||0)+dt*(i===0?.095:-.077);
    band.texture.offset.x=-band.phase*band.texture.repeat.x/(Math.PI*2);
    if(band.items.length){band.clock=(band.clock||0)+dt;if(band.clock>(i===0?12:18)){band.clock=0;band.cursor=(band.cursor||0)+1;paint(band);}}
   }
   if(stage){stage.dataset[band.kind+'Orbit']=(band.phase||0).toFixed(4);stage.dataset.marketRibbonMode='fixed-bands-moving-type';stage.dataset.marketRibbonLayer='above-monogram';stage.dataset.marketRibbonTexture='led-matrix';stage.dataset.marketRibbonColors='positive #00ff62 / negative #ff163c / news #f5f7f7';}
  });
 }};
}
