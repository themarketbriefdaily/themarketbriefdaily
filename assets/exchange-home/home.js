import * as THREE from '../../aurora/vendor/three.module.js';
import {createExchangeM} from './monogram.js';
import {createExchangeEnvironment} from './environment.js';
import {createExchangeCards} from './cards.js';
import {createExchangeRibbons} from './ribbons.js';
import {londonLight} from './london-light.js';

const stage=document.getElementById('stage'),params=new URLSearchParams(location.search),reduce=matchMedia('(prefers-reduced-motion: reduce)');
const state={ready:false,version:'exchange-atrium-1',monogram:'serif-M',rotation:0,frames:0,paused:false,lighting:null,reflection:'planar-scene',cards:'scroll-only'};
Object.defineProperty(window,'exchangeHome',{get:()=>JSON.parse(JSON.stringify(state))});
const finish=()=>document.getElementById('loader').classList.add('is-ready');
document.getElementById('skip-loading').addEventListener('click',finish);

async function init(){
 const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.setSize(innerWidth,innerHeight);renderer.setClearColor('#ffffff',0);
 renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;
 stage.append(renderer.domElement);renderer.domElement.setAttribute('role','img');renderer.domElement.setAttribute('aria-label','Reflective serif M in a London atrium, with market ribbons and five page cards. Scroll to orbit the cards.');
 const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(39,innerWidth/innerHeight,.1,100);
 const layout=()=>({x:innerWidth<650?0:innerWidth<1100?1.25:2.1});
 function frame(){camera.aspect=innerWidth/innerHeight;camera.position.set(0,2,innerWidth<650?21:innerWidth<1100?16:14.2);camera.lookAt(0,.15,0);camera.updateProjectionMatrix();}
 frame();
 const environment=await createExchangeEnvironment(renderer,scene,camera),m=await createExchangeM();
 m.group.position.set(layout().x,.55,0);m.group.scale.x=1.10;scene.add(m.group);
 const silver=new THREE.MeshPhysicalMaterial({color:'#d7dde2',metalness:1,roughness:.2,clearcoat:1});
 const plinth=new THREE.Mesh(new THREE.CylinderGeometry(3.35,3.35,.22,128),silver);plinth.position.set(layout().x,-1.66,0);plinth.scale.z=.7;scene.add(plinth);
 const platform=new THREE.Mesh(new THREE.CylinderGeometry(6.1,6.1,.12,160),new THREE.MeshPhysicalMaterial({color:'#f2f2ef',metalness:.28,roughness:.15,transmission:.05,clearcoat:1}));platform.position.set(layout().x,-3.12,0);platform.scale.z=.61;scene.add(platform);
 const glow=new THREE.MeshStandardMaterial({color:'#ecf3fa',metalness:.5,roughness:.15,emissive:'#ffb85d',emissiveIntensity:0});
 const orbitRail=new THREE.Mesh(new THREE.TorusGeometry(5.13,.027,8,200),glow);orbitRail.rotation.x=Math.PI/2;orbitRail.scale.y=.45;orbitRail.position.set(layout().x,-2.2,.5);scene.add(orbitRail);
 const baseRail=new THREE.Mesh(new THREE.TorusGeometry(6.10,.018,8,200),glow);baseRail.rotation.x=Math.PI/2;baseRail.scale.y=.61;baseRail.position.set(layout().x,-3.04,0);scene.add(baseRail);
 const cards=await createExchangeCards(scene,camera,layout,stage),ribbons=createExchangeRibbons(scene,camera,renderer,layout);
 function resize(){frame();renderer.setSize(innerWidth,innerHeight);environment.resize();ribbons.resize();for(const object of [m.group,plinth,platform,orbitRail,baseRail])object.position.x=layout().x;}
 addEventListener('resize',resize);
 let lightMinute='',last=performance.now(),yaw=-.08;
 function lighting(){
  const now=new Date(),key=Math.floor(now.getTime()/60000);if(lightMinute===key)return;lightMinute=key;
  const light=londonLight(now,params.get('lighting'));environment.update(light);cards.setWarmth(light.warmth);ribbons.setWarmth(light.warmth);
  m.edgeMaterial.emissiveIntensity=light.warmth*1.7;glow.emissiveIntensity=light.warmth*1.8;
  m.chrome.color.set('#dbe2e8').lerp(new THREE.Color('#eed1a9'),light.warmth*.17);
  document.documentElement.style.setProperty('--night',light.night.toFixed(3));
  document.getElementById('london-time').textContent=`London ${light.londonTime} · ${light.label}${light.preview?' preview':''}`;
  state.lighting=light;stage.dataset.lighting=light.preview?params.get('lighting'):light.label.toLowerCase();stage.dataset.warmth=light.warmth.toFixed(3);
 }
 lighting();
 const pause=document.getElementById('pause');pause.addEventListener('click',()=>{state.paused=!state.paused;pause.setAttribute('aria-pressed',String(state.paused));pause.textContent=state.paused?'▶':'Ⅱ';pause.setAttribute('aria-label',state.paused?'Resume ambient motion':'Pause ambient motion');});
 let down=null,drag=false;
 stage.addEventListener('pointerdown',e=>{down=e.clientX;drag=false;});stage.addEventListener('pointermove',e=>{if(down!==null&&e.buttons===1&&Math.abs(e.clientX-down)>10){yaw+=(e.clientX-down)*.002;down=e.clientX;drag=true;}});addEventListener('pointerup',()=>{down=null;drag=false;});
 function render(now){
  const dt=Math.min((now-last)/1000,.05);last=now;const animate=!state.paused&&(!reduce.matches||params.get('motion')==='full');
  if(animate&&!drag)yaw+=dt*.045; // A complete, calm rotation in about 140 seconds.
  m.group.rotation.y=yaw;m.group.rotation.z=0;m.group.rotation.x=0;
  ribbons.update(dt,animate);cards.update(now);lighting();
  const intro=document.querySelector('.home-intro');intro.style.transform=`translate3d(0,${-scrollY}px,0)`;intro.inert=scrollY>innerHeight;
  renderer.render(scene,camera);state.rotation=yaw;state.frames++;
  if(state.frames%10===0){stage.dataset.rotation=yaw.toFixed(4);stage.dataset.reflections='live-planar';}
 }
 document.addEventListener('visibilitychange',()=>{last=performance.now();renderer.setAnimationLoop(document.hidden?null:render);});
 renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();renderer.setAnimationLoop(null);state.error='WebGL context lost';document.body.classList.add('exchange-fallback');});
 state.ready=true;stage.dataset.ready='true';stage.dataset.monogram='serif-M';renderer.setAnimationLoop(render);finish();
}
if(params.get('view')==='static'){document.body.classList.add('exchange-fallback');finish();}else init().catch(error=>{state.error=String(error.message||error);document.body.classList.add('exchange-fallback');finish();console.error('Homepage scene:',error);});
