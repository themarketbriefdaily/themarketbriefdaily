import * as THREE from '/aurora/vendor/three.module.js';

const sections=[
 {id:'research-approaches',title:'Investment Approaches',lines:['Investment','Approaches'],image:'/assets/investment-art/portfolio-construction.png'},
 {id:'research-library',title:'Portfolios & Strategies',lines:['Portfolios &','Strategies'],image:'/assets/investment-art/systematic-strategies.png'},
 {id:'ir-aurora',title:'AURORA',lines:['AURORA'],image:'/assets/investment-art/aurora-network.png'},
];
function image(src){return new Promise(resolve=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=()=>resolve(null);img.src=src;});}
async function cardTexture(section,index){
 const canvas=document.createElement('canvas');canvas.width=1024;canvas.height=640;
 const ctx=canvas.getContext('2d'),photo=await image(section.image);ctx.fillStyle='#06151b';ctx.fillRect(0,0,1024,640);
 if(photo){const scale=Math.max(1024/photo.width,640/photo.height),w=photo.width*scale,h=photo.height*scale;ctx.drawImage(photo,(1024-w)/2,(640-h)/2,w,h);}
 const shade=ctx.createLinearGradient(0,0,0,640);shade.addColorStop(0,'rgba(2,8,13,.06)');shade.addColorStop(.38,'rgba(2,8,13,0)');shade.addColorStop(1,'rgba(2,8,13,.91)');ctx.fillStyle=shade;ctx.fillRect(0,0,1024,640);
 ctx.fillStyle='#d5eae3';ctx.font='18px monospace';ctx.fillText('0'+(index+1)+' / INVESTMENT RESEARCH',42,44);
 ctx.font='400 66px Arial';ctx.fillStyle='#f1f7f3';section.lines.forEach((line,i)=>ctx.fillText(line,42,520+(i-(section.lines.length-1))*70,920));
 ctx.font='21px Arial';ctx.fillStyle='#b4d7ca';ctx.fillText('Explore section ↘',45,590);
 const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;return texture;
}

/** Shared IR scene and camera: document scroll alone drives the card orbit. */
export async function createInvestmentSectionOrbit(scene,camera){
 const host=document.getElementById('ir-section-orbit'),hit=document.getElementById('ir-orbit-canvas'),timeline=document.getElementById('section-orbit');
 const ui=[...timeline.querySelectorAll('.ir-orbit-controls,.ir-orbit-section-links,.ir-orbit-help')];
 const group=new THREE.Group();group.name='Scroll-controlled research section orbit';scene.add(group);
 const geometry=new THREE.PlaneGeometry(8.8,5.5,56,10),p=geometry.attributes.position;
 for(let i=0;i<p.count;i++){const x=p.getX(i),a=x/22;p.setXYZ(i,Math.sin(a)*22,p.getY(i),(Math.cos(a)-1)*22);}geometry.computeVertexNormals();
 const textures=await Promise.all(sections.map(cardTexture));
 const cards=sections.map((section,i)=>{
  const material=new THREE.MeshBasicMaterial({map:textures[i],side:THREE.DoubleSide,toneMapped:false});
  material.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`#ifdef USE_MAP
   vec2 cardUv=vMapUv;if(!gl_FrontFacing)cardUv.x=1.-cardUv.x;diffuseColor*=texture2D(map,cardUv);
  #endif`);};
  const mesh=new THREE.Mesh(geometry,material);mesh.userData.section=section.id;group.add(mesh);return mesh;
 });
 let progress=-.95,selected=0,leaving=false,leaveStart=0,frozen=-.95,down=null;
 // Preserve an early section selection while artwork was loading.
 if(timeline.dataset.leavingFrom!==undefined){leaveStart=Number(timeline.dataset.leavingFrom);frozen=THREE.MathUtils.clamp((leaveStart/innerHeight-.85)/.85,-.95,sections.length);leaving=true;}
 const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
 function pick(event){pointer.set(event.clientX/innerWidth*2-1,1-event.clientY/innerHeight*2);raycaster.setFromCamera(pointer,camera);return raycaster.intersectObjects(cards,false)[0];}
 function open(id){document.dispatchEvent(new CustomEvent('ir:select-section',{detail:{id,fromOrbit:true}}));}
 function go(index){index=THREE.MathUtils.clamp(index,0,sections.length-1);window.scrollTo({top:(.85+index*.85)*innerHeight,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'});}
 hit.setAttribute('role','img');hit.setAttribute('tabindex','0');hit.setAttribute('aria-label','Scroll to move three research cards around IR. Arrow keys browse; Enter opens the current card.');
 hit.addEventListener('pointerdown',event=>{down=[event.clientX,event.clientY,scrollY];});
 hit.addEventListener('pointerup',event=>{if(!down||Math.hypot(event.clientX-down[0],event.clientY-down[1])>9||Math.abs(scrollY-down[2])>9){down=null;return;}down=null;const found=pick(event);if(found&&!leaving)open(found.object.userData.section);});
 hit.addEventListener('pointercancel',()=>down=null);
 hit.addEventListener('pointermove',event=>hit.style.cursor=pick(event)?'pointer':'default');
 hit.addEventListener('keydown',event=>{if(event.key==='ArrowRight'||event.key==='ArrowLeft'){event.preventDefault();go(selected+(event.key==='ArrowRight'?1:-1));}else if(event.key==='Enter'){event.preventDefault();open(sections[selected].id);}});
 document.getElementById('ir-orbit-prev').addEventListener('click',()=>go(selected-1));
 document.getElementById('ir-orbit-next').addEventListener('click',()=>go(selected+1));
 document.addEventListener('ir:section-transition',event=>{frozen=progress;leaving=true;leaveStart=event.detail.fromScroll;});
 document.addEventListener('ir:orbit-return',()=>{leaving=false;});
 host.classList.add('is-ready');host.dataset.cards='3';host.dataset.state='scroll-controlled';document.body.classList.add('ir-shared-orbit');
 return {update(){
  const page=scrollY/innerHeight;
  progress=leaving?frozen:THREE.MathUtils.clamp((page-.85)/.85,-.95,sections.length);
  selected=THREE.MathUtils.clamp(Math.round(progress),0,sections.length-1);
  const timelineEnd=timeline.offsetTop+timeline.offsetHeight;
  const lift=Math.max(0,leaving?scrollY-leaveStart:scrollY-(timelineEnd-innerHeight));
  const unitsPerPixel=2*(camera.position.z+7.6)*Math.tan(THREE.MathUtils.degToRad(camera.fov/2))/innerHeight;
  group.position.y=lift*unitsPerPixel;
  group.visible=lift<innerHeight*1.6;
  let rear=0;
  cards.forEach((card,i)=>{
   const distance=i-progress,angle=(distance>0?Math.min(distance,1.15):distance)*Math.PI*2/5;
   const entrance=distance>0?Math.max(0,distance-1.15)*14+Math.max(0,-progress-.4)*14:0;
   card.scale.setScalar(innerWidth<650?.52:innerWidth<1000?.55:.68);
   card.position.set(Math.sin(angle)*(innerWidth<650?5.9:7.5)+entrance,innerWidth<650?1.35:-.15,Math.cos(angle)*5.4-2.2);
   card.rotation.set(-.025,angle,Math.sin(angle)*.022);if(Math.cos(angle)<0)rear++;
  });
  const entered=page>.52&&lift<innerHeight+150;
  host.classList.toggle('is-visible',entered);document.body.classList.toggle('ir-orbit-visible',entered&&lift<innerHeight*.5);hit.style.pointerEvents=entered&&!leaving?'auto':'none';hit.inert=!entered||leaving;
  ui.forEach(element=>{element.style.visibility=entered?'visible':'hidden';element.style.transform='translate3d(0,'+(-lift)+'px,0)';element.inert=!entered||lift>innerHeight;});
  const current=sections[selected];document.getElementById('ir-orbit-caption').textContent=current.title;
  const link=document.getElementById('ir-orbit-open');link.href='#'+current.id;link.dataset.irSectionLink=current.id;
  timeline.querySelectorAll('.ir-orbit-section-links a').forEach(a=>{if(a.dataset.irSectionLink===current.id)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current');});
  document.getElementById('ir-orbit-prev').disabled=selected===0;document.getElementById('ir-orbit-next').disabled=selected===sections.length-1;
  host.dataset.phase=progress.toFixed(4);host.dataset.active=current.id;host.dataset.rearCards=String(rear);host.dataset.lift=lift.toFixed(1);host.dataset.firstX=cards[0].position.x.toFixed(3);host.dataset.firstZ=cards[0].position.z.toFixed(3);host.dataset.leaving=String(leaving);
 }};
}
