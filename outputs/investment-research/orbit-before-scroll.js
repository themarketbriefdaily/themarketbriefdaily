import * as THREE from '/aurora/vendor/three.module.js';

const host=document.getElementById('ir-section-orbit'),stage=document.getElementById('ir-orbit-canvas');
const sections=[
 {id:'research-approaches',title:'Investment Approaches',lines:['Investment','Approaches'],image:'/assets/investment-art/portfolio-construction.png'},
 {id:'research-library',title:'Portfolios & Strategies',lines:['Portfolios &','Strategies'],image:'/assets/investment-art/systematic-strategies.png'},
 {id:'ir-aurora',title:'AURORA',lines:['AURORA'],image:'/assets/investment-art/aurora-network.png'},
];
let paused=matchMedia('(prefers-reduced-motion:reduce)').matches&&new URLSearchParams(location.search).get('motion')!=='full',visible=false,phase=0,target=0,drag=null,last=performance.now(),renderer;
const pauseButton=document.getElementById('ir-orbit-pause');
function pauseLabel(){pauseButton.textContent=paused?'Resume orbit ▷':'Pause orbit Ⅱ';pauseButton.setAttribute('aria-pressed',String(paused));}
pauseLabel();
function open(id){document.dispatchEvent(new CustomEvent('ir:select-section',{detail:{id}}));}
function image(src){return new Promise(resolve=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=()=>resolve(null);img.src=src;});}
async function cardTexture(section,index){
 const canvas=document.createElement('canvas');canvas.width=1024;canvas.height=640;const ctx=canvas.getContext('2d'),photo=await image(section.image);
 ctx.fillStyle='#06151b';ctx.fillRect(0,0,1024,640);
 if(photo){const scale=Math.max(1024/photo.width,640/photo.height),w=photo.width*scale,h=photo.height*scale;ctx.drawImage(photo,(1024-w)/2,(640-h)/2,w,h);}
 const shade=ctx.createLinearGradient(0,0,0,640);shade.addColorStop(0,'rgba(2,8,13,.06)');shade.addColorStop(.38,'rgba(2,8,13,0)');shade.addColorStop(1,'rgba(2,8,13,.91)');ctx.fillStyle=shade;ctx.fillRect(0,0,1024,640);
 ctx.fillStyle='#d5eae3';ctx.font='18px monospace';ctx.fillText('0'+(index+1)+' / INVESTMENT RESEARCH',42,44);
 ctx.font='400 66px Arial';ctx.fillStyle='#f1f7f3';section.lines.forEach((line,i)=>ctx.fillText(line,42,520+(i-(section.lines.length-1))*70,920));
 ctx.font='21px Arial';ctx.fillStyle='#b4d7ca';ctx.fillText('Explore section ↘',45,590);
 const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;return texture;
}
try{
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'low-power'});renderer.setClearColor(0x000000,0);renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));stage.appendChild(renderer.domElement);
 renderer.domElement.setAttribute('role','img');renderer.domElement.setAttribute('aria-label','Revolving cards for Investment Approaches, Portfolios and Strategies, and AURORA. Accessible section links are below.');
 const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(38,1,.1,100),geometry=new THREE.PlaneGeometry(5.5,3.44,40,10),p=geometry.attributes.position;
 for(let i=0;i<p.count;i++){const x=p.getX(i),a=x/12;p.setXYZ(i,Math.sin(a)*12,p.getY(i),(Math.cos(a)-1)*12);}geometry.computeVertexNormals();
 const textures=await Promise.all(sections.map(cardTexture));
 const cards=sections.map((section,i)=>{
  const material=new THREE.MeshBasicMaterial({map:textures[i],side:THREE.DoubleSide,toneMapped:false});
  material.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`#ifdef USE_MAP
   vec2 cardUv=vMapUv;if(!gl_FrontFacing)cardUv.x=1.-cardUv.x;diffuseColor*=texture2D(map,cardUv);
  #endif`);};
  const mesh=new THREE.Mesh(geometry,material);mesh.userData.section=section.id;
  mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geometry,30),new THREE.LineBasicMaterial({color:'#c9ede3',transparent:true,opacity:.7})));scene.add(mesh);return mesh;
 });
 function resize(){const width=stage.clientWidth,height=stage.clientHeight;renderer.setSize(width,height);camera.aspect=width/Math.max(height,1);camera.position.set(0,.05,width<650?16:10.1);camera.updateProjectionMatrix();}
 new ResizeObserver(resize).observe(stage);resize();new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;last=performance.now();}).observe(stage);
 const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
 function pick(event){const rect=renderer.domElement.getBoundingClientRect();pointer.set((event.clientX-rect.left)/rect.width*2-1,1-(event.clientY-rect.top)/rect.height*2);raycaster.setFromCamera(pointer,camera);return raycaster.intersectObjects(cards,false)[0];}
 stage.addEventListener('pointerdown',event=>{drag={x:event.clientX,y:event.clientY,start:event.clientX,travel:0};stage.setPointerCapture(event.pointerId);});
 stage.addEventListener('pointermove',event=>{if(drag){const dx=event.clientX-drag.x;target+=dx*.008;drag.travel+=Math.abs(dx);drag.x=event.clientX;}else stage.style.cursor=pick(event)?'pointer':'grab';});
 stage.addEventListener('pointerup',event=>{if(drag&&drag.travel<8){const hit=pick(event);if(hit)open(hit.object.userData.section);}drag=null;});
 stage.addEventListener('pointercancel',()=>drag=null);stage.addEventListener('lostpointercapture',()=>drag=null);
 document.getElementById('ir-orbit-prev').addEventListener('click',()=>target-=Math.PI*2/3);
 document.getElementById('ir-orbit-next').addEventListener('click',()=>target+=Math.PI*2/3);
 pauseButton.addEventListener('click',()=>{paused=!paused;pauseLabel();});
 document.addEventListener('ir:motion',event=>{paused=event.detail.paused;pauseLabel();});
 let selected=-1;
 function render(now){const dt=Math.min((now-last)/1000,.07);last=now;if(!visible||document.hidden)return;
  if(!paused&&!drag)target+=dt*.14;phase=THREE.MathUtils.lerp(phase,target,Math.min(dt*7,1));let front=0,best=-Infinity;
  cards.forEach((card,i)=>{const a=phase+i*Math.PI*2/3;card.position.set(Math.sin(a)*5.9,Math.sin(a*.7)*.13,Math.cos(a)*2.9);card.rotation.set(-.025,a,Math.sin(a)*.025);if(Math.cos(a)>best){best=Math.cos(a);front=i;}});
  if(front!==selected){selected=front;document.getElementById('ir-orbit-caption').textContent=sections[front].title;}
  renderer.render(scene,camera);host.dataset.phase=phase.toFixed(3);host.dataset.frames=String(Number(host.dataset.frames||0)+1);host.dataset.state=paused?'paused':'running';
 }
 renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();renderer.setAnimationLoop(null);host.classList.remove('is-ready');host.dataset.state='fallback';});
 host.classList.add('is-ready');host.dataset.cards='3';renderer.setAnimationLoop(render);
 addEventListener('pagehide',()=>renderer.setAnimationLoop(null));addEventListener('pageshow',event=>{if(event.persisted){last=performance.now();renderer.setAnimationLoop(render);}});
}catch(error){host.dataset.state='fallback';pauseButton.hidden=true;stage.hidden=true;}
