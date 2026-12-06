import * as THREE from './vendor/three.module.js';

/** Curved image planes on a real 3D orbit; document scroll is the only time line. */
export async function createOrbitGallery(scene,camera,stage) {
  const response=await fetch('/assets/orbit/cards.json?v=research-2',{cache:'no-cache'});
  if(!response.ok) throw new Error('Page card index unavailable');
  const pages=await response.json();
  const host=document.querySelector('.orbit-ui');
  const geometry=new THREE.PlaneGeometry(8.8,5.5,56,10);
  const positions=geometry.attributes.position;
  for(let i=0;i<positions.count;i++){
    const x=positions.getX(i),angle=x/22;
    positions.setXYZ(i,Math.sin(angle)*22,positions.getY(i),(Math.cos(angle)-1)*22);
  }
  geometry.computeVertexNormals();
  const loader=new THREE.TextureLoader();
  const cards=await Promise.all(pages.map(async(page,i)=>{
    let texture;
    try {texture=await loader.loadAsync(page.image);} catch(error){throw new Error('Page artwork unavailable: '+page.title);}
    texture.colorSpace=THREE.SRGBColorSpace; texture.anisotropy=4;
    const material=new THREE.MeshBasicMaterial({map:texture,transparent:true,side:THREE.DoubleSide,toneMapped:false});
    // Keep the reverse face readable as it travels through the back half of the orbit.
    material.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`#ifdef USE_MAP
      vec2 cardUv=vMapUv;
      if(!gl_FrontFacing) cardUv.x=1.0-cardUv.x;
      diffuseColor*=texture2D(map,cardUv);
    #endif`);};
    const mesh=new THREE.Mesh(geometry,material);mesh.userData.page=page;mesh.userData.index=i;
    const outline=new THREE.LineSegments(new THREE.EdgesGeometry(geometry,30),new THREE.LineBasicMaterial({color:'#b5e7ff',transparent:true,opacity:.6}));
    mesh.add(outline);scene.add(mesh);return mesh;
  }));
  let selected=-1,smoothed=-.95,previousTime=0,fade=0,footerFade=1;
  const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
  const controls=[...document.querySelectorAll('[data-orbit-index]')];
  const go=index=>{
    const target=Math.max(0,Math.min(pages.length,index));
    window.scrollTo({top:(.85+target*.85)*innerHeight,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
  };
  document.querySelectorAll('a[href="#explore"]').forEach(link=>link.addEventListener('click',event=>{event.preventDefault();go(0);}));
  for(const link of controls){link.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;e.preventDefault();go(Number(link.dataset.orbitIndex));});}
  document.getElementById('orbit-prev').addEventListener('click',()=>go(Math.round(smoothed)-1));
  document.getElementById('orbit-next').addEventListener('click',()=>go(Math.round(smoothed)+1));
  function pick(event){
    pointer.set(event.clientX/innerWidth*2-1,1-event.clientY/innerHeight*2);raycaster.setFromCamera(pointer,camera);
    return raycaster.intersectObjects(cards,false).find(hit=>hit.object.visible&&hit.object.material.opacity>.65);
  }
  let down=null;
  stage.addEventListener('pointerdown',event=>{down=[event.clientX,event.clientY,scrollY];});
  stage.addEventListener('pointerup',event=>{
    if(!down||Math.hypot(event.clientX-down[0],event.clientY-down[1])>9||Math.abs(scrollY-down[2])>9){down=null;return;}
    down=null;if(fade<.8||footerFade<.8)return;const hit=pick(event);if(hit)location.assign(hit.object.userData.page.href);
  });
  stage.addEventListener('pointermove',event=>{
    stage.style.cursor=fade>.7&&pick(event)?'pointer':fade>.7?'default':'grab';
  });
  host.addEventListener('keydown',event=>{
    if(event.key==='ArrowRight'||event.key==='ArrowLeft'){event.preventDefault();go(Math.round(smoothed)+(event.key==='ArrowRight'?1:-1));}
  });
  function setActive(index){
    selected=index;const page=pages[index];
    document.getElementById('orbit-count').textContent=`0${index+1} / 05`;
    document.getElementById('orbit-kicker').textContent=`0${index+1} / THE MARKET BRIEF DAILY`;
    document.getElementById('orbit-title').textContent=page.title;
    document.getElementById('orbit-description').textContent=page.description;
    const open=document.getElementById('orbit-open');open.href=page.href;open.innerHTML=`Explore ${page.title} <span>↗</span>`;
    host.style.setProperty('--orbit-color',page.color);
    controls.forEach((link,i)=>{if(i===index)link.setAttribute('aria-current','true');else link.removeAttribute('aria-current');});

  }
  setActive(0);
  return {update(now,scroll){
    const dt=Math.min((now-previousTime)/1000,.06);previousTime=now;
    const desired=THREE.MathUtils.clamp((scroll-.85)/.85,-.95,pages.length);
    smoothed=THREE.MathUtils.lerp(smoothed,desired,1-Math.exp(-dt*9));
    fade=THREE.MathUtils.smoothstep(scroll,.32,.82);
    const footer=document.querySelector('.mbd-site-footer');
    footerFade=footer?THREE.MathUtils.clamp((footer.getBoundingClientRect().top-innerHeight*.12)/(innerHeight*.5),0,1):1;
    host.classList.toggle('is-visible',fade>.01&&footerFade>.01);host.style.opacity=String(fade*footerFade);
    host.inert=fade<.5||footerFade<.5;
    const next=Math.max(0,Math.round(smoothed))%pages.length;if(next!==selected)setActive(next);
    document.getElementById('orbit-prev').disabled=smoothed<.02;document.getElementById('orbit-next').disabled=smoothed>pages.length-.02;
    stage.dataset.orbitTurns=(Math.max(0,smoothed)/pages.length).toFixed(3);
    let rearCards=0;
    cards.forEach((card,i)=>{
      const distance=i-smoothed;
      const angle=(distance>0?Math.min(distance,1.15):distance)*Math.PI*2/pages.length;
      const entrance=distance>0?Math.max(0,distance-1.15)*14+Math.max(0,-smoothed-.4)*14:0;
      card.visible=footerFade>.001;
      const frontness=(Math.cos(angle)+1)/2;if(Math.cos(angle)<0)rearCards++;
      const scale=innerWidth<650?.52:innerWidth<1000?.64:.68;
      card.scale.setScalar(scale);
      const radius=innerWidth<650?5.9:7.5;
      card.position.set(Math.sin(angle)*radius+entrance,innerWidth<650?1.35:-.15,Math.cos(angle)*5.4-2.2);
      card.rotation.set(-.025,angle,Math.sin(angle)*.022);
      card.material.opacity=footerFade;
    });
    stage.dataset.rearCards=String(rearCards);
    stage.dataset.portfoliosX=cards[0].position.x.toFixed(2);stage.dataset.portfoliosZ=cards[0].position.z.toFixed(2);stage.dataset.cardOpacity=cards[0].material.opacity.toFixed(2);
    return {progress:smoothed,active:selected,visible:fade>.01};
  }};
}
