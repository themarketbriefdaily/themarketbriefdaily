import * as THREE from '../../aurora/vendor/three.module.js';
import { Reflector } from './Reflector.js';

export async function createExchangeEnvironment(renderer,scene,camera) {
 const loader=new THREE.TextureLoader();
 const textures=await Promise.all(['day','evening','night'].map(n=>loader.loadAsync(new URL(`atrium-${n}.webp`,import.meta.url).href)));
 textures.forEach(t=>{t.colorSpace=THREE.SRGBColorSpace;t.minFilter=THREE.LinearFilter;});
 const uniforms={day:{value:textures[0]},evening:{value:textures[1]},night:{value:textures[2]},weights:{value:new THREE.Vector3(1,0,0)},aspect:{value:innerWidth/innerHeight}};
 const backdrop=new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({uniforms,depthTest:false,depthWrite:false,toneMapped:false,
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.9999,1.0);}',
  fragmentShader:`uniform sampler2D day;uniform sampler2D evening;uniform sampler2D night;uniform vec3 weights;uniform float aspect;varying vec2 vUv;
  void main(){vec2 uv=vUv;float imageAspect=1.599; if(aspect<imageAspect){uv.x=(uv.x-.5)*aspect/imageAspect+.57;}else{uv.y=(uv.y-.5)*imageAspect/aspect+.5;}
  vec3 c=texture2D(day,uv).rgb*weights.x+texture2D(evening,uv).rgb*weights.y+texture2D(night,uv).rgb*weights.z;
  gl_FragColor=vec4(c,1.);#include <colorspace_fragment>}`.replace(';#include',';\n#include')
 }));backdrop.frustumCulled=false;backdrop.renderOrder=-1000;scene.add(backdrop);

 // A custom, same-version Three.js reflector: actual scene objects mirrored on the floor.
 const shader={uniforms:{color:{value:null},tDiffuse:{value:null},textureMatrix:{value:null}},vertexShader:Reflector.ReflectorShader.vertexShader,
  fragmentShader:`uniform sampler2D tDiffuse;varying vec4 vUv;void main(){vec4 reflected=texture2DProj(tDiffuse,vUv);if(reflected.a<.02)discard;gl_FragColor=vec4(reflected.rgb,.27*reflected.a);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>}`};
 const floor=new Reflector(new THREE.PlaneGeometry(36,32),{textureWidth:Math.min(1400,innerWidth),textureHeight:Math.min(1000,innerHeight),clipBias:.005,multisample:0,shader});
 floor.rotation.x=-Math.PI/2;floor.position.y=-3.035;floor.material.transparent=true;floor.material.depthWrite=false;floor.renderOrder=-900;
 const reflect=floor.onBeforeRender;
 floor.onBeforeRender=function(...args){backdrop.visible=false;reflect.apply(this,args);backdrop.visible=true;};scene.add(floor);

 const hemisphere=new THREE.HemisphereLight('#e6f2ff','#a6a4a1',2.4);scene.add(hemisphere);
 const sun=new THREE.DirectionalLight('#fff8e9',3.5);sun.position.set(-5,8,8);scene.add(sun);
 const fill=new THREE.DirectionalLight('#d1e7ff',2.6);fill.position.set(7,3,-3);scene.add(fill);
 const warm=new THREE.PointLight('#ffb45b',0,14,1.2);warm.position.set(2.5,-1.7,2);scene.add(warm);

 // Local reflection environment with distinct architectural lights and the same London image.
 const envScene=new THREE.Scene();envScene.background=new THREE.Color('#66717f');
 const room=new THREE.Mesh(new THREE.BoxGeometry(30,20,30),new THREE.MeshBasicMaterial({color:'#76828e',side:THREE.BackSide}));envScene.add(room);
 const windowMesh=new THREE.Mesh(new THREE.PlaneGeometry(28,18),new THREE.MeshBasicMaterial({map:textures[0],side:THREE.DoubleSide}));windowMesh.position.z=12;envScene.add(windowMesh);
 for(const [x,y,z,w,h] of [[-10,3,0,4,12],[7,6,5,6,3],[0,9,0,18,2],[6,0,-9,2,12]]){
  const light=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({color:new THREE.Color(3,3,3),side:THREE.DoubleSide}));light.position.set(x,y,z);light.lookAt(0,0,0);envScene.add(light);
 }
 for(const [x,z] of [[-11,8],[10,7],[-5,-10]]){const panel=new THREE.Mesh(new THREE.PlaneGeometry(3,15),new THREE.MeshBasicMaterial({color:'#111925',side:THREE.DoubleSide}));panel.position.set(x,0,z);panel.lookAt(0,0,0);envScene.add(panel);}
 const pmrem=new THREE.PMREMGenerator(renderer);let environment=null,lastKey='';
 function update(light){
  uniforms.weights.value.set(light.day,light.evening,light.night);
  const key=[light.day,light.night].map(n=>Math.round(n*20)).join('/');
  if(key!==lastKey){
   lastKey=key;windowMesh.material.map=textures[light.night>.5?2:light.day>.5?0:1];
   room.material.color.set('#76828e').lerp(new THREE.Color('#3b3631'),light.warmth*.5);
   const previous=environment;environment=pmrem.fromScene(envScene,.025,.1,100);scene.environment=environment.texture;previous?.dispose();
  }
  hemisphere.intensity=2.5-light.night*.9;sun.intensity=3.4-light.night*2.1;sun.color.set('#fff8ef').lerp(new THREE.Color('#ffbd78'),light.warmth*.7);
  fill.intensity=2.1-light.night*.7;warm.intensity=light.warmth*12;
 }
 return {backdrop,floor,update,resize(){uniforms.aspect.value=innerWidth/innerHeight;},dispose(){environment?.dispose();pmrem.dispose();}};
}
