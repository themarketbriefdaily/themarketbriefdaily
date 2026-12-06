import * as THREE from '../../aurora/vendor/three.module.js';

export const pages=[
 {id:'research',title:'Investment Research',href:'/investment-research.html',description:'Portfolio construction and systematic strategies.',image:'/assets/exchange-home/city-card.jpg'},
 {id:'newsletter',title:'Newsletter',href:'/posts.html',description:'Market commentary and independent analysis.',image:'/assets/exchange-home/newspaper.webp'},
 {id:'education',title:'Education',href:'/education.html',description:'Build your understanding of finance.',image:'/assets/images/library-research.jpg'},
 {id:'karlo',title:'Karlo',href:'/about.html',description:'The person behind The Market Brief Daily.',image:'/assets/karlo/portrait.jpg'},
 {id:'aurora',title:'AURORA',href:'/aurora/',description:'The architecture behind the research.',image:'/assets/investment-art/aurora-network.png'}
];
function rounded(w,h,r){const s=new THREE.Shape(),x=-w/2,y=-h/2;s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);return s;}
async function artwork(page){
 const image=new Image();image.src=page.image;await image.decode();
 const canvas=document.createElement('canvas');canvas.width=1200;canvas.height=750;
 const c=canvas.getContext('2d'),ratio=Math.max(canvas.width/image.width,canvas.height/image.height),w=image.width*ratio,h=image.height*ratio;
 c.drawImage(image,(1200-w)/2,(750-h)/2,w,h);
 const shade=c.createLinearGradient(0,350,0,750);shade.addColorStop(0,'#00102000');shade.addColorStop(1,'#03101ee6');c.fillStyle=shade;c.fillRect(0,0,1200,750);
 c.fillStyle='white';c.font=`500 ${page.title.length>15?85:77}px Arial`;c.fillText(page.title,55,665);
 const t=new THREE.CanvasTexture(canvas);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;return t;
}
export async function createExchangeCards(scene,camera,layout,stage){
 const w=3.35,h=1.92,shape=rounded(w,h,.11),front=new THREE.ShapeGeometry(shape,16),uv=front.attributes.uv,pos=front.attributes.position;
 for(let i=0;i<uv.count;i++)uv.setXY(i,(pos.getX(i)+w/2)/w,(pos.getY(i)+h/2)/h);
 const bezel=rounded(w+.085,h+.085,.13);bezel.holes.push(new THREE.Path(rounded(w-.025,h-.025,.09).getPoints(16)));
 const frameGeo=new THREE.ExtrudeGeometry(bezel,{depth:.065,bevelEnabled:true,bevelSize:.018,bevelThickness:.018,bevelSegments:3,steps:1});
 const warmMaterial=new THREE.MeshStandardMaterial({color:'#eaf3fd',metalness:.85,roughness:.21,emissive:'#ffad52',emissiveIntensity:0});
 const cards=await Promise.all(pages.map(async(page,index)=>{
  const group=new THREE.Group(),frame=new THREE.Mesh(frameGeo,warmMaterial);frame.position.z=-.12;group.add(frame);
  const material=new THREE.MeshBasicMaterial({map:await artwork(page),side:THREE.DoubleSide,toneMapped:false});
  material.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`#ifdef USE_MAP
   vec2 cardUv=vMapUv;if(!gl_FrontFacing)cardUv.x=1.-cardUv.x;diffuseColor*=texture2D(map,cardUv);
  #endif`);};
  const face=new THREE.Mesh(front,material);group.add(face);face.userData.index=index;face.userData.page=page;
  group.userData.index=index;scene.add(group);return {group,face,page};
 }));
 let progress=0,last=0,active=-1;
 const host=document.querySelector('.exchange-selection'),controls=[...document.querySelectorAll('[data-exchange-index]')];
 function go(index){window.scrollTo({top:Math.max(0,Math.min(5,index))*.88*innerHeight,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});}
 document.querySelectorAll('[href="#explore"]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();go(.4);}));
 controls.forEach(a=>a.addEventListener('click',e=>{e.preventDefault();go(+a.dataset.exchangeIndex);}));
 document.getElementById('orbit-prev').addEventListener('click',()=>go(Math.round(progress)-1));
 document.getElementById('orbit-next').addEventListener('click',()=>go(Math.round(progress)+1));
 const ray=new THREE.Raycaster(),pointer=new THREE.Vector2();
 const pick=e=>{pointer.set(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2);ray.setFromCamera(pointer,camera);return ray.intersectObjects(cards.map(c=>c.face),false)[0];};
 let down=null;
 stage.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY,scrollY];});
 stage.addEventListener('pointerup',e=>{if(!down)return;const click=Math.hypot(e.clientX-down[0],e.clientY-down[1])<8&&Math.abs(scrollY-down[2])<8;down=null;if(click){const hit=pick(e);if(hit)location.assign(hit.object.userData.page.href);}});
 stage.addEventListener('pointermove',e=>{stage.style.cursor=pick(e)?'pointer':'default';});
 return {setWarmth(warmth){warmMaterial.emissiveIntensity=warmth*.65;warmMaterial.color.set('#eaf3fd').lerp(new THREE.Color('#ffcd8e'),warmth*.28);},update(now){
  const dt=Math.min((now-last)/1000,.08);last=now;
  const target=Math.max(0,Math.min(5,scrollY/innerHeight/.88));progress+= (target-progress)*(1-Math.exp(-dt*9));
  const next=Math.round(progress)%5;
  if(next!==active){active=next;document.getElementById('orbit-title').textContent=pages[next].title;document.getElementById('orbit-description').textContent=pages[next].description;const link=document.getElementById('orbit-open');link.href=pages[next].href;link.textContent=`Explore ${pages[next].title} ↗`;controls.forEach((c,i)=>{c.setAttribute('aria-current',String(i===next));});}
  const mobile=innerWidth<650,small=innerWidth<1100;
  cards.forEach((c,i)=>{
   const a=(i-progress)*Math.PI*2/5,rad=mobile?3.65:small?3.3:3.7;
   const z=Math.cos(a)*2.5+.75,centre=layout().x*(camera.position.z-z)/camera.position.z;
   c.group.position.set(centre+Math.sin(a)*rad,mobile?-1.85:-1.53,z);
   c.group.rotation.set(-.045,Math.sin(a)*.85,Math.sin(a)*.015);const frontness=(Math.cos(a)+1)/2;const size=mobile?.72:small?.82:.90; c.group.scale.set(size*(1+frontness*.38),size*(.96-frontness*.15),size);if(Math.cos(a)<-.3)c.group.scale.multiplyScalar(.62);
  });
  const show=scrollY>innerHeight*.3;host.classList.toggle('is-visible',show);host.inert=!show;
  document.getElementById('orbit-prev').disabled=progress<.02;document.getElementById('orbit-next').disabled=progress>4.98;
  stage.dataset.activeCard=pages[next].id;stage.dataset.orbitAngle=(progress*Math.PI*2/5).toFixed(4);stage.dataset.cards='scroll-only';stage.dataset.cardCount='5';
 }};
}
