import * as THREE from '../../aurora/vendor/three.module.js';

/** A real serif M: two upright stems, two diagonals meeting at the baseline. */
export async function createExchangeM() {
 const response=await fetch(new URL('./m-outline.json',import.meta.url));
 if(!response.ok)throw Error('M silhouette unavailable');
 const commands=await response.json(),shape=new THREE.Shape();
 for(const [op,points] of commands){
  if(op==='moveTo')shape.moveTo(...points[0]);
  else if(op==='lineTo')shape.lineTo(...points[0]);
  else if(op==='qCurveTo'){
   for(let i=0;i<points.length-1;i++){
    const c=points[i],end=i===points.length-2?points[i+1]:[(c[0]+points[i+1][0])/2,(c[1]+points[i+1][1])/2];
    shape.quadraticCurveTo(c[0],c[1],end[0],end[1]);
   }
  }else if(op==='closePath')shape.closePath();
 }
 const height=4.0,scale=height/1356;
 const path=shape.getPoints(14).map(p=>new THREE.Vector2((p.x-968.5)*scale,(p.y-678)*scale));
 const normalized=new THREE.Shape(path);
 const geometry=new THREE.ExtrudeGeometry(normalized,{depth:.5,bevelEnabled:true,bevelThickness:.10,bevelSize:.07,bevelSegments:5,steps:1,curveSegments:18});
 geometry.translate(0,0,-.25);geometry.computeVertexNormals();
 const face=new THREE.MeshPhysicalMaterial({color:'#f0f6fc',metalness:0,roughness:.055,transmission:.95,thickness:.75,ior:1.5,clearcoat:1,clearcoatRoughness:.04,envMapIntensity:1.5,attenuationColor:new THREE.Color('#c4d5df'),attenuationDistance:8});
 const chrome=new THREE.MeshPhysicalMaterial({color:'#dbe2e8',metalness:1,roughness:.16,clearcoat:1,envMapIntensity:1.7});
 const group=new THREE.Group(),mesh=new THREE.Mesh(geometry,[face,chrome]);group.add(mesh);
 const edgeMaterial=new THREE.MeshStandardMaterial({color:'#eef6ff',metalness:.85,roughness:.15,emissive:'#ffb858',emissiveIntensity:0});
 for(const z of [-.29,.29]){
  const curve=new THREE.CatmullRomCurve3(path.map(p=>new THREE.Vector3(p.x,p.y,z)),true,'centripetal',0);
  // Use the original outline as straight/curved samples: no improvised zig-zag M.
  group.add(new THREE.Mesh(new THREE.TubeGeometry(curve,Math.max(160,path.length),.013,5,true),edgeMaterial));
 }
 group.userData.monogram='serif-M';
 return {group,mesh,face,chrome,edgeMaterial,height};
}
