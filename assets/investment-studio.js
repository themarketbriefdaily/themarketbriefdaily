import * as THREE from '/aurora/vendor/three.module.js';
import { loadReferenceAssets, createReferencePipeline } from '/aurora/reference-material.js';
import { createStudio } from '/aurora/studio.js';
import { createInvestmentMonogram } from './investment-monogram.js?v=1';
import { createMarketBackdrop } from '/aurora/market-backdrop.js?v=investment-ir-1';
import { createInvestmentSectionOrbit } from './investment-section-orbit.js?v=scroll-2';

// Reflective IR and Investment Research lettering in the shared homepage studio.
// Presentation only: no market feeds, account access or trading connections.
const host=document.getElementById('ir-scene'),motion=document.getElementById('ir-motion'),label=document.getElementById('ir-scene-status');
const preference=matchMedia('(prefers-reduced-motion: reduce)');
let paused=preference.matches&&new URLSearchParams(location.search).get('motion')!=='full',visible=!document.hidden,time=0,last=performance.now(),renderer,lastView='',wasPaused=false;
function setLabel(){motion.textContent=paused?'Resume scene ▷':'Pause scene Ⅱ';motion.setAttribute('aria-pressed',String(paused));document.dispatchEvent(new CustomEvent('ir:motion',{detail:{paused}}));}
setLabel();
async function init(){
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.setSize(innerWidth,innerHeight);
 renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.1;
 renderer.domElement.setAttribute('role','presentation');host.appendChild(renderer.domElement);
 const scene=new THREE.Scene();scene.background=new THREE.Color('#030706');
 const camera=new THREE.PerspectiveCamera(39,innerWidth/innerHeight,.1,150);
 const assets=await loadReferenceAssets(()=>{});assets.geometry.dispose();assets.geometry=createInvestmentMonogram();
 const pipeline=createReferencePipeline(renderer,assets),backdrop=createMarketBackdrop({layouts:[
  {lines:['INVESTMENT','RESEARCH'],size:220,spacing:226},
  {lines:['INVESTMENT RESEARCH'],size:300,spacing:300},
 ]});
 const studio=createStudio(renderer,assets,pipeline.noiseTexture,backdrop.texture);scene.add(studio.mesh);
 const textPlane=new THREE.Mesh(new THREE.PlaneGeometry(18.6,4.65),new THREE.MeshBasicMaterial({map:backdrop.texture,transparent:true,opacity:.48,depthWrite:false}));
 textPlane.position.set(0,.05,-4.1);scene.add(textPlane);
 const letter=new THREE.Mesh(assets.geometry,pipeline.material);letter.userData.showInHero=true;scene.add(letter);
 const orbit=await createInvestmentSectionOrbit(scene,camera);
 let pointerX=0,pointerY=0;
 function resize(){
  const mobile=innerWidth<650;camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
  camera.position.set(0,mobile?1.15:.2,mobile?18.3:12.4);camera.lookAt(.22,mobile?.1:.04,0);
  renderer.setSize(innerWidth,innerHeight);pipeline.resize();studio.resize(camera);
  const width=2*(camera.position.z-textPlane.position.z)*Math.tan(THREE.MathUtils.degToRad(camera.fov/2))*camera.aspect;
  textPlane.scale.setScalar(Math.min(1,width*.96/18.6));textPlane.position.y=mobile?1.2:.05;lastView='';
 }
 function render(now){
  const dt=Math.min((now-last)/1000,.08);last=now;if(!visible)return;
  const view=[scrollY,innerWidth,innerHeight,document.getElementById('section-orbit').offsetHeight].join('/');if(paused&&wasPaused&&lastView===view)return;
  wasPaused=paused;lastView=view;if(!paused)time+=dt;
  const mobile=innerWidth<650,scroll=scrollY/innerHeight;
  orbit.update();
  const centered=THREE.MathUtils.smoothstep(scroll,.2,.85);
  letter.position.set(THREE.MathUtils.lerp(mobile?0:innerWidth<1000?.55:1.35,0,centered),(mobile?1.7:.1)+Math.sin(time*.7)*.065,THREE.MathUtils.lerp(.1,-2.2,centered));
  letter.scale.setScalar(mobile ? .65 : innerWidth<1000 ? .78 : .84);letter.rotation.set(.02+Math.sin(time*.26)*.025+pointerY*.035,-.13+time*.1+pointerX*.12,-.035);
  backdrop.update(time,!paused);textPlane.visible=scroll<.6;
  pipeline.render(scene,camera,letter,time,()=>{const visual=studio.update(time,!paused);host.dataset.pattern=visual.pattern;host.dataset.studioGlitches=String(visual.flickerEvents);});
  host.dataset.renderState=paused?'paused':'running';host.dataset.sceneFrame=String(Number(host.dataset.sceneFrame||0)+1);
  host.dataset.monogram='IR';host.dataset.backdropText='INVESTMENT RESEARCH';host.dataset.backdropGlitches=String(backdrop.glitches);
 }
 addEventListener('resize',resize);
 addEventListener('pointermove',event=>{if(!paused){pointerX=event.clientX/innerWidth-.5;pointerY=event.clientY/innerHeight-.5;}},{passive:true});
 motion.addEventListener('click',()=>{paused=!paused;setLabel();});
 preference.addEventListener('change',event=>{paused=event.matches;setLabel();});
 document.addEventListener('visibilitychange',()=>{visible=!document.hidden;last=performance.now();renderer.setAnimationLoop(visible?render:null);});
 renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();renderer.setAnimationLoop(null);host.dataset.renderState='fallback';label.textContent='Static studio · 3D unavailable';motion.hidden=true;});
 resize();label.textContent='WEBGL / INVESTMENT RESEARCH';renderer.setAnimationLoop(render);
 addEventListener('pagehide',()=>renderer.setAnimationLoop(null));
 addEventListener('pageshow',event=>{if(event.persisted){last=performance.now();renderer.setAnimationLoop(render);}});
}
init().catch(()=>{renderer?.setAnimationLoop(null);host.dataset.renderState='fallback';label.textContent='Static studio · 3D unavailable';motion.hidden=true;});
