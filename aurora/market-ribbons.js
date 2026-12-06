import * as THREE from './vendor/three.module.js';
import { paintLedRibbon } from './led-ribbon.js?v=foreground-1024';

/** Live information on two closed cylindrical belts, continuously orbiting the sculpture. */
export function createMarketRibbons(camera,renderer){
 const ribbonScene=new THREE.Scene();
 const panel=document.getElementById('market-feed-items'),status=document.getElementById('market-feed-status'),stage=document.getElementById('stage');
 const bands=['quotes','news'].map(kind=>{
  const canvas=document.createElement('canvas');canvas.width=4096;canvas.height=1024;
  const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=THREE.RepeatWrapping;texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
  // Separate foreground depth: the M never cuts through or refracts a headline.
  const material=new THREE.MeshBasicMaterial({map:texture,side:THREE.DoubleSide,toneMapped:false,transparent:true,depthWrite:true});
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
  const resolution=paintLedRibbon(band.canvas,segments,Math.min(32768,renderer.capabilities.maxTextureSize),{fontSize:mobile?416:288});band.resolution=resolution;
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
  const mobile=innerWidth<650;
  bands.forEach((band,i)=>{
   // Fit the complete ellipse inside the camera rather than clipping it at tablet widths.
   const centerZ=-4,tangent=Math.tan(THREE.MathUtils.degToRad(camera.fov/2));
   const distance=camera.position.z-centerZ,viewWidth=2*distance*tangent*camera.aspect;
   const radius=Math.min(7.2,viewWidth*.43),height=mobile?.5:.38;
   const targetY=innerHeight*(i===0?.17:.245);
   // Account for the phone camera looking downward; world Y alone overlaps the masthead.
   const ray=new THREE.Vector3(0,(1-2*targetY/innerHeight)*tangent,-1).applyQuaternion(camera.quaternion);
   const centerY=camera.position.y+ray.y*((centerZ-camera.position.z)/ray.z);
   band.height=height;const b=radius*.76;
   band.perimeter=Math.PI*(3*(radius+b)-Math.sqrt((3*radius+b)*(radius+3*b)));
   const layout=mobile?'phone':innerWidth<1000?'tablet':'desktop';
   if(band.layout!==layout){band.layout=layout;paint(band);}
   const geometry=new THREE.CylinderGeometry(radius,radius,height,256,1,true);
   geometry.scale(1,1,.76);
   band.mesh.geometry.dispose();band.mesh.geometry=geometry;
   band.mesh.position.set(0,centerY,centerZ);
   band.mesh.rotation.x=Math.atan2(centerY-camera.position.y,distance)*.85;
   band.mesh.userData.radius=radius;fitLettering(band);
   if(stage)stage.dataset.marketRibbonRadius=radius.toFixed(3);
  });
 }
 bands.forEach(paint);resize();bands.forEach(refresh);
 const timers=[setInterval(()=>{if(!document.hidden)refresh(bands[0]);},60000),setInterval(()=>{if(!document.hidden)refresh(bands[1]);},180000)];
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)bands.forEach(refresh);});window.addEventListener('pagehide',()=>timers.forEach(clearInterval),{once:true});
 return {resize,render(){
  // Preserve depth within the two belts, independently of the sculpture's depth buffer.
  const autoClear=renderer.autoClear;
  renderer.autoClear=false;renderer.clearDepth();renderer.render(ribbonScene,camera);renderer.autoClear=autoClear;
  if(stage)stage.dataset.marketRibbonLayer='foreground';
 },update(dt,animate){
  bands.forEach((band,i)=>{
   if(animate){band.phase=(band.phase||0)+dt*(i===0?.095:-.077);
    band.texture.offset.x=-band.phase*band.texture.repeat.x/(Math.PI*2);
    if(band.items.length){band.clock=(band.clock||0)+dt;if(band.clock>(i===0?12:18)){band.clock=0;band.cursor=(band.cursor||0)+1;paint(band);}}
   }
   if(stage){stage.dataset[band.kind+'Orbit']=(band.phase||0).toFixed(4);stage.dataset.marketRibbonMode='world-space-360';stage.dataset.marketRibbonTexture='led-matrix';stage.dataset.marketRibbonColors='positive #00ff62 / negative #ff163c / news #f5f7f7';}
  });
 }};
}
