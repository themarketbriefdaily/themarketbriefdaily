import * as THREE from './vendor/three.module.js';

// This is an illustrative, browser-local network. No inference or market feed is read.
const state = { ready: false, paused: false, time: 0, rotation: 0, nodes: 0, connections: 0, pulses: 0, renderer: 'initializing', frames: 0 };
Object.defineProperty(window, 'auroraNeural', { get: () => ({ ...state }) });
const host = document.querySelector('#neural-canvas');
const stage = host.parentElement;
const labels = [...stage.querySelectorAll('[data-agent]')];
const toggle = document.querySelector('#network-pause');
toggle.addEventListener('click', () => {
  state.paused = !state.paused;
  toggle.textContent = state.paused ? 'Resume network ▷' : 'Pause network Ⅱ';
  toggle.setAttribute('aria-pressed', String(state.paused));
});
try {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  renderer.setClearColor(0x030907, 0); host.append(renderer.domElement);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(46, 1, .1, 100);
  const field = new THREE.Group(); scene.add(field);
  let seed = 921733;
  const random = () => { seed = (1664525 * seed + 1013904223) >>> 0; return seed / 4294967296; };
  const color = new THREE.Color();
  const hubs = [];
  for (let i = 0; i < 6; i++) {
    const a = Math.PI * .5 + i * Math.PI / 3;
    hubs.push(new THREE.Vector3(Math.cos(a) * 5.6, Math.sin(a) * 3.35, Math.sin(a * 2 + .4) * 1.7));
  }
  const positions = [], colors = [], sizes = [], neurons = [], links = [];
  for (let cluster = 0; cluster < 6; cluster++) {
    for (let j = 0; j < 64; j++) {
      const theta = random() * Math.PI * 2, z = random() * 2 - 1;
      const r = .35 + random() ** .7 * 1.8, q = Math.sqrt(1 - z * z);
      const p = hubs[cluster].clone().add(new THREE.Vector3(Math.cos(theta) * q * r, z * r, Math.sin(theta) * q * r));
      neurons.push({ p, cluster }); positions.push(...p.toArray());
      color.set(cluster === 3 ? '#39554e' : j % 7 === 0 ? '#8684da' : '#6dccb8');
      colors.push(color.r, color.g, color.b); sizes.push(.8 + random() * 1.3);
      links.push([p, hubs[cluster]]);
      if (j > 1) links.push([p, neurons[neurons.length - 2].p]);
    }
  }
  for (let i = 0; i < 6; i++) { links.push([hubs[i], new THREE.Vector3()]); links.push([hubs[i], hubs[(i + 1) % 6]]); }
  const dotGeometry = new THREE.BufferGeometry();
  dotGeometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  dotGeometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  dotGeometry.setAttribute('aSize', new THREE.Float32BufferAttribute(sizes, 1));
  const pointMaterial = new THREE.ShaderMaterial({
    vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'attribute float aSize;varying vec3 vColor;void main(){vColor=color;vec4 mv=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mv;gl_PointSize=clamp(aSize*85./-mv.z,1.,14.);}',
    fragmentShader: 'varying vec3 vColor;void main(){float r=length(gl_PointCoord-.5)*2.;float a=exp(-r*r*4.)*(1.-smoothstep(.65,1.,r));gl_FragColor=vec4(vColor,a*.85);}'
  });
  field.add(new THREE.Points(dotGeometry, pointMaterial));
  const lineGeometry = new THREE.BufferGeometry().setFromPoints(links.flat());
  field.add(new THREE.LineSegments(lineGeometry, new THREE.LineBasicMaterial({ color: '#68cbb9', transparent: true, opacity: .12, blending: THREE.AdditiveBlending, depthWrite: false })));
  const glowCanvas = document.createElement('canvas'); glowCanvas.width = glowCanvas.height = 128;
  const ctx = glowCanvas.getContext('2d'), gradient = ctx.createRadialGradient(64,64,0,64,64,64);
  gradient.addColorStop(0,'rgba(220,255,249,1)'); gradient.addColorStop(.08,'rgba(139,255,223,.95)'); gradient.addColorStop(.25,'rgba(59,208,183,.25)'); gradient.addColorStop(1,'rgba(30,150,140,0)');
  ctx.fillStyle=gradient;ctx.fillRect(0,0,128,128);
  const glowTexture = new THREE.CanvasTexture(glowCanvas);
  const hubMeshes = hubs.map((p,i) => {
    const node = new THREE.Group(); node.position.copy(p);
    const ball = new THREE.Mesh(new THREE.IcosahedronGeometry(.24, 1), new THREE.MeshBasicMaterial({ color: i === 3 ? '#46655b' : '#b0fbe8', wireframe: true, transparent: true, opacity: .8 }));node.add(ball);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture, color: i === 3 ? '#436b5a' : '#82eddb', transparent: true, opacity: i === 3 ? .18 : .7, blending: THREE.AdditiveBlending, depthWrite: false }));halo.scale.setScalar(1.7);node.add(halo);
    field.add(node);return {node,ball,halo};
  });
  const core = new THREE.Group();field.add(core);
  core.add(new THREE.Mesh(new THREE.IcosahedronGeometry(.68, 1),new THREE.MeshBasicMaterial({color:'#cefff0',wireframe:true,transparent:true,opacity:.65})));
  const coreGlow = new THREE.Sprite(new THREE.SpriteMaterial({map:glowTexture,transparent:true,opacity:.55,blending:THREE.AdditiveBlending,depthWrite:false}));coreGlow.scale.setScalar(3.3);core.add(coreGlow);
  for (let i=0;i<3;i++) {
    const ring=new THREE.Mesh(new THREE.TorusGeometry(1.03+i*.2,.007,4,110),new THREE.MeshBasicMaterial({color:i===2?'#8a8ed8':'#6be0bc',transparent:true,opacity:.5,blending:THREE.AdditiveBlending}));
    ring.rotation.set(i*.8,.5+i*.7,i*.35);core.add(ring);
  }
  const routes=[];
  for (let i=0;i<62;i++) {
    const from=neurons[Math.floor(random()*neurons.length)];if(from.cluster===3)continue;
    const destination=i%3===0?new THREE.Vector3():hubs[from.cluster];
    const mid=from.p.clone().lerp(destination,.5).add(new THREE.Vector3((random()-.5)*1.1,(random()-.5)*1.1,.5));
    routes.push({curve:new THREE.QuadraticBezierCurve3(from.p,mid,destination),offset:random(),speed:.22+random()*.32});
  }
  for (let i=0;i<6;i++) if(i!==3) {
    routes.push({curve:new THREE.QuadraticBezierCurve3(hubs[i],hubs[i].clone().multiplyScalar(.45).add(new THREE.Vector3(0,1.3,1.8)),new THREE.Vector3()),offset:random(),speed:.28});
  }
  const segments=18, beamPositions=new Float32Array(routes.length*segments*6),beamColors=new Float32Array(beamPositions.length);
  const beamGeometry=new THREE.BufferGeometry();beamGeometry.setAttribute('position',new THREE.BufferAttribute(beamPositions,3));beamGeometry.setAttribute('color',new THREE.BufferAttribute(beamColors,3));
  const beams=new THREE.LineSegments(beamGeometry,new THREE.LineBasicMaterial({vertexColors:true,transparent:true,opacity:.9,blending:THREE.AdditiveBlending,depthWrite:false}));beams.frustumCulled=false;field.add(beams);
  const headsGeometry=new THREE.BufferGeometry();headsGeometry.setAttribute('position',new THREE.BufferAttribute(new Float32Array(routes.length*3),3));headsGeometry.setAttribute('color',new THREE.Float32BufferAttribute(routes.flatMap(()=>[.68,1,.92]),3));headsGeometry.setAttribute('aSize',new THREE.Float32BufferAttribute(routes.map(()=>3.1),1));
  const heads=new THREE.Points(headsGeometry,pointMaterial);heads.frustumCulled=false;field.add(heads);
  // Peripheral dust establishes depth without representing model activations.
  const dust=[];for(let i=0;i<180;i++)dust.push((random()-.5)*22,(random()-.5)*13,(random()-.5)*14);
  field.add(new THREE.Points(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(dust,3)),new THREE.PointsMaterial({color:'#7caba0',size:.025,transparent:true,opacity:.35,depthWrite:false})));
  let width=1,height=1,visible=false,last=performance.now(),yaw=0,pitch=0,drag=null,pointerX=0,pointerY=0;
  const resize=()=>{width=host.clientWidth;height=host.clientHeight;renderer.setSize(width,height);camera.aspect=width/height;camera.position.set(0,.2,width<500?24:17.2);camera.updateProjectionMatrix();if(width<500)field.scale.set(.8,1.3,.8);else field.scale.setScalar(1);};
  new ResizeObserver(resize).observe(host);resize();
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;last=performance.now();},{threshold:0}).observe(host);
  host.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY];host.setPointerCapture(e.pointerId);});
  host.addEventListener('pointermove',e=>{pointerX=(e.offsetX/width-.5)*2;pointerY=(e.offsetY/height-.5)*2;if(drag){yaw+=(e.clientX-drag[0])*.005;pitch=THREE.MathUtils.clamp(pitch+(e.clientY-drag[1])*.004,-.6,.6);drag=[e.clientX,e.clientY];}});
  const end=()=>drag=null;host.addEventListener('pointerup',end);host.addEventListener('pointercancel',end);host.addEventListener('lostpointercapture',end);
  const temp=new THREE.Vector3();
  function render(now){
    const dt=THREE.MathUtils.clamp((now-last)/1000,0,.07);last=now;
    if(!visible||document.hidden)return;
    const stopped=state.paused||window.auroraPrototype?.paused||document.querySelector('#project-dialog')?.open;
    if(!stopped){state.time+=dt;if(!drag)yaw+=dt*.075;field.rotation.set(pitch+Math.sin(state.time*.2)*.06,yaw,.06*Math.sin(state.time*.12));core.rotation.y=state.time*.23;core.rotation.z=state.time*.11;camera.position.x=THREE.MathUtils.lerp(camera.position.x,pointerX*.7,dt*2);camera.position.y=THREE.MathUtils.lerp(camera.position.y,.2-pointerY*.35,dt*2);}
    camera.lookAt(0,0,0);state.rotation=field.rotation.y;
    let k=0;
    routes.forEach((route,i)=>{
      const t=(state.time*route.speed+route.offset)%1;
      route.curve.getPoint(t,temp);temp.toArray(headsGeometry.attributes.position.array,i*3);
      for(let j=0;j<segments;j++)for(let end=0;end<2;end++){
        const u=Math.max(0,t-(segments-j-end)*.009);route.curve.getPoint(u,temp);temp.toArray(beamPositions,k);
        const power=Math.pow((j+end)/segments,2)*1.5;beamColors[k]=.35*power;beamColors[k+1]=.95*power;beamColors[k+2]=.86*power;k+=3;
      }
    });
    beamGeometry.attributes.position.needsUpdate=true;beamGeometry.attributes.color.needsUpdate=true;headsGeometry.attributes.position.needsUpdate=true;
    hubMeshes.forEach(({ball,halo},i)=>{const active=labels[i].classList.contains('is-active');ball.rotation.set(state.time*.12,state.time*.24,0);halo.material.opacity=i===3?.12:active?.9+.1*Math.sin(state.time*6):.42;halo.scale.setScalar(active?2.1:1.5);});
    field.updateMatrixWorld(true);
    const layout=hubs.map(p=>p.clone().applyMatrix4(field.matrixWorld).project(camera)).map(p=>({x:(p.x*.5+.5)*width,y:(-p.y*.5+.5)*height+34}));
    for(let pass=0;pass<4;pass++)for(let a=0;a<6;a++)for(let b=a+1;b<6;b++){if(Math.abs(layout[a].x-layout[b].x)<100&&Math.abs(layout[a].y-layout[b].y)<48){layout[a].y-=8;layout[b].y+=8;}}
    layout.forEach((p,i)=>{labels[i].style.left=THREE.MathUtils.clamp(p.x,50,width-50)+'px';labels[i].style.top=THREE.MathUtils.clamp(p.y,105,height-75)+'px';});
    renderer.render(scene,camera);state.frames++;
  }
  renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();renderer.setAnimationLoop(null);state.renderer='context-lost';stage.classList.add('network-fallback');});
  Object.assign(state,{ready:true,renderer:'WebGL',nodes:neurons.length+7,connections:links.length,pulses:routes.length});
  renderer.setAnimationLoop(render);
}catch(error){state.renderer='unavailable';state.error=String(error.message);stage.classList.add('network-fallback');host.innerHTML='<p class="network-fallback-note">3D unavailable on this device. The research roles and reports remain available.</p>';}
