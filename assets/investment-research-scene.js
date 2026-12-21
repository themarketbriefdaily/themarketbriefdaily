import * as THREE from '/aurora/vendor/three.module.js';

// Original generative allocation sculpture. No research, price or trading inputs.
const host=document.getElementById('ir-scene'),motion=document.getElementById('ir-motion'),label=document.getElementById('ir-scene-status');
const preference=matchMedia('(prefers-reduced-motion: reduce)');
let paused=preference.matches,visible=true,last=0,time=0,frame=0,renderer;
const setLabel=()=>{motion.textContent=paused?'Resume scene ▷':'Pause scene Ⅱ';motion.setAttribute('aria-pressed',String(paused));};
setLabel();
try{
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'low-power'});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.setSize(innerWidth,innerHeight);
 renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;
 renderer.domElement.setAttribute('role','presentation');host.appendChild(renderer.domElement);
 const scene=new THREE.Scene();scene.background=new THREE.Color('#04090d');
 const camera=new THREE.PerspectiveCamera(38,innerWidth/innerHeight,.1,100);camera.position.set(0,.6,12);
 const root=new THREE.Group();scene.add(root);

 // A local studio environment supplies genuine highlights to glass and chrome.
 const environment=new THREE.Scene();environment.background=new THREE.Color('#111b25');
 const envRoom=new THREE.Mesh(new THREE.BoxGeometry(20,20,20),new THREE.MeshBasicMaterial({color:'#172b34',side:THREE.BackSide}));environment.add(envRoom);
 const envColors=['#e4fff7','#75c5ee','#c2a1f9','#fff0cc'];
 for(let i=0;i<6;i++){
  const lamp=new THREE.Mesh(new THREE.PlaneGeometry(i%2?2.3:7,5.5),new THREE.MeshBasicMaterial({color:envColors[i%4],side:THREE.DoubleSide}));
  const a=i*Math.PI/3;lamp.position.set(Math.sin(a)*8,2+Math.cos(a)*2,Math.cos(a)*8);lamp.lookAt(0,0,0);environment.add(lamp);
 }
 const cubeTarget=new THREE.WebGLCubeRenderTarget(128,{type:THREE.HalfFloatType,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter});
 const cubeCamera=new THREE.CubeCamera(.1,40,cubeTarget);cubeCamera.update(renderer,environment);
 const generator=new THREE.PMREMGenerator(renderer);const envMap=generator.fromCubemap(cubeTarget.texture);scene.environment=envMap.texture;generator.dispose();cubeTarget.dispose();
 const chrome=new THREE.MeshPhysicalMaterial({color:'#d6efef',metalness:1,roughness:.16,clearcoat:1,envMapIntensity:1.4});
 const glass=new THREE.MeshPhysicalMaterial({color:'#a5d7e8',metalness:.1,roughness:.08,transmission:.62,thickness:.65,ior:1.45,transparent:true,opacity:.88,envMapIntensity:1.5,clearcoat:1,side:THREE.DoubleSide});
 const darkChrome=new THREE.MeshPhysicalMaterial({color:'#365e70',metalness:.92,roughness:.23,clearcoat:1,envMapIntensity:1.4});
 const core=new THREE.Mesh(new THREE.IcosahedronGeometry(.8,4),chrome);root.add(core);
 const halo=new THREE.Mesh(new THREE.IcosahedronGeometry(1.04,1),new THREE.MeshBasicMaterial({color:'#a2eadc',wireframe:true,transparent:true,opacity:.13}));root.add(halo);
 const orbits=[];
 for(let i=0;i<3;i++){
  const group=new THREE.Group();group.rotation.set(i*.9+.2,i*.4,.35+i*.8);
  const ring=new THREE.Mesh(new THREE.TorusGeometry(1.65+i*.28,i===0?.115:.06,14,112),i===0?glass:i===1?chrome:darkChrome);group.add(ring);
  const glow=new THREE.Mesh(new THREE.TorusGeometry(1.65+i*.28,.012,6,112),new THREE.MeshBasicMaterial({color:['#a4ffe0','#83caff','#cfadff'][i],transparent:true,opacity:.8}));group.add(glow);
  const dot=new THREE.Mesh(new THREE.SphereGeometry(.11,16,12),new THREE.MeshBasicMaterial({color:['#c2ffe3','#a4dbff','#e1cbff'][i]}));dot.position.set(1.65+i*.28,0,0);group.add(dot);root.add(group);orbits.push(group);
 }
 const panels=new THREE.Group();root.add(panels);
 for(let i=0;i<5;i++){
  const panel=new THREE.Mesh(new THREE.BoxGeometry(.38,.8+i*.22,.15),i%2?glass:chrome);panel.position.set((i-2)*.5,-2.25+(i*.11),-.7);panels.add(panel);
 }
 const disc=new THREE.Mesh(new THREE.CylinderGeometry(2.75,2.75,.09,80),darkChrome);disc.position.y=-2.85;root.add(disc);
 for(const radius of [2.6,3.2]){const line=new THREE.Mesh(new THREE.TorusGeometry(radius,.009,5,100),new THREE.MeshBasicMaterial({color:'#81b7c8',transparent:true,opacity:.35}));line.rotation.x=Math.PI/2;line.position.y=-2.78;root.add(line);}
 scene.add(new THREE.HemisphereLight('#b9eaff','#06121b',2));
 const lights=[];for(const [color,position,intensity]of [['#b9ffe0',[2,4,5],25],['#6cc6ff',[7,1,3],18],['#c6a5ff',[-2,-1,4],15]]){const light=new THREE.PointLight(color,intensity,30,1.6);light.position.set(...position);scene.add(light);lights.push(light);}

 // A curved LED wall: original grid, drifting colour fields and bounded glitches.
 const wallGeometry=new THREE.PlaneGeometry(40,25,100,30),p=wallGeometry.attributes.position;
 for(let i=0;i<p.count;i++){const x=p.getX(i);p.setXYZ(i,Math.sin(x/32)*32,p.getY(i),-4.7+(1-Math.cos(x/32))*15);}wallGeometry.computeVertexNormals();
 const wallUniforms={uTime:{value:0},uShift:{value:0}};
 const wall=new THREE.Mesh(wallGeometry,new THREE.ShaderMaterial({uniforms:wallUniforms,side:THREE.DoubleSide,depthWrite:false,
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec2 vUv;uniform float uTime;uniform float uShift;
  float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
  void main(){vec2 uv=vUv;float bucket=floor(uTime*.65);float pulse=step(.94,hash(vec2(floor(uv.y*18.),bucket)))*.16;
   uv.x+=pulse*sin(uTime*15.)*.025;
   vec2 tile=fract(uv*vec2(30.,18.));float border=1.-smoothstep(.013,.026,min(min(tile.x,1.-tile.x),min(tile.y,1.-tile.y)));
   vec2 fine=fract(uv*vec2(220.,140.));float pixels=smoothstep(.06,.22,min(fine.x,fine.y));
   float wave=.5+.5*sin(uv.x*14.+uv.y*4.+uTime*.16);float sweep=.5+.5*sin(uv.y*7.-uTime*.2);
   vec3 mint=vec3(.065,.24,.20),blue=vec3(.045,.16,.25),violet=vec3(.15,.085,.23);
   vec3 base=mix(mint,blue,wave);base=mix(base,violet,(.5+.5*sin(uTime*.12))*sweep*.7);
   float field=pow(.5+.5*sin(uv.x*7.+uTime*.13+cos(uv.y*8.)),4.);
   vec3 col=base*(.25+field*.8)*pixels;col*=1.-border*.9;
   col+=vec3(.16,.27,.28)*border*.13;col*=1.-pulse*2.;
   float crossline=step(.985,fract(uv.y*18.))*step(.94,fract(uv.x*30.));col+=crossline*.09;
   gl_FragColor=vec4(col,1.);}`
 }));wall.renderOrder=-10;scene.add(wall);

 const dustGeometry=new THREE.BufferGeometry(),positions=new Float32Array(90*3);for(let i=0;i<90;i++){positions[i*3]=Math.sin(i*2.39)*9;positions[i*3+1]=Math.cos(i*1.73)*6;positions[i*3+2]=-2-Math.abs(Math.sin(i)) *3;}
 dustGeometry.setAttribute('position',new THREE.BufferAttribute(positions,3));const dust=new THREE.Points(dustGeometry,new THREE.PointsMaterial({color:'#b5ddd6',size:.014,transparent:true,opacity:.4}));scene.add(dust);
 const objectMaterials=new Map();root.traverse(object=>{if(object.material&&!objectMaterials.has(object.material)){objectMaterials.set(object.material,object.material.opacity);object.material.transparent=true;}});
 let pointerX=0,pointerY=0,lastView='',wasPaused=false;
 function resize(){renderer.setSize(innerWidth,innerHeight);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();}
 addEventListener('resize',resize);
 addEventListener('pointermove',event=>{if(!paused){pointerX=event.clientX/innerWidth-.5;pointerY=event.clientY/innerHeight-.5;}},{passive:true});
 motion.addEventListener('click',()=>{paused=!paused;setLabel();});
 preference.addEventListener('change',event=>{paused=event.matches;setLabel();});
 document.addEventListener('visibilitychange',()=>{visible=!document.hidden;last=performance.now();});
 renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();cancelAnimationFrame(frame);label.textContent='Static study · 3D unavailable';host.dataset.renderState='fallback';motion.disabled=true;});
 function draw(now){
  frame=requestAnimationFrame(draw);if(now-last<32)return;const dt=Math.min((now-last)/1000,.07);last=now;if(!visible)return;
  const view=[scrollY,innerWidth,innerHeight].join('/');if(paused&&wasPaused&&lastView===view)return;wasPaused=paused;lastView=view;if(!paused)time+=dt;
  const rawScroll=scrollY/innerHeight,scroll=Math.min(rawScroll,2),mobile=innerWidth<650;
  const objectOpacity=Math.max(0,1-rawScroll*.55);root.visible=objectOpacity>.01;objectMaterials.forEach((opacity,material)=>{material.opacity=opacity*objectOpacity;});
  root.position.set(mobile?.05:3.2,mobile?2.8-scroll*.75:.45-scroll*.85,-scroll*.5);root.scale.setScalar(mobile?.64:Math.max(.7,1-scroll*.12));
  root.rotation.set(.12+Math.sin(time*.14)*.08,time*.08+pointerX*.1,-.12+Math.sin(time*.11)*.04);
  orbits.forEach((orbit,i)=>{orbit.rotation.y=time*(.11+i*.025)+i*.4;orbit.rotation.z=.35+i*.8+Math.sin(time*.18+i)*.2;});
  halo.rotation.y=-time*.1;core.rotation.y=time*.13;panels.rotation.y=-time*.06;
  wallUniforms.uTime.value=time;dust.rotation.z=Math.sin(time*.04)*.05;
  if(!paused){lights[1].color.setHSL(.54+Math.sin(time*.11)*.12,.7,.65);lights[2].color.setHSL(.74+Math.sin(time*.09)*.1,.55,.7);}
  camera.position.x+=(pointerX*.2-camera.position.x)*.025;camera.position.y+=(.6-pointerY*.15-camera.position.y)*.025;
  renderer.render(scene,camera);host.dataset.renderState=paused?'paused':'running';host.dataset.sceneFrame=String(Number(host.dataset.sceneFrame||0)+1);
 }
 label.textContent='WEBGL / ALLOCATION STUDY';resize();frame=requestAnimationFrame(draw);
 addEventListener('pagehide',()=>{cancelAnimationFrame(frame);renderer.dispose();envMap.dispose();},{once:true});
}catch(error){
 label.textContent='Static study · 3D unavailable';host.dataset.renderState='fallback';motion.hidden=true;
}
