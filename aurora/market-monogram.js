import * as THREE from './vendor/three.module.js';

/** Original bevelled M silhouette for the Market Brief homepage. */
export function createMarketMonogram() {
  const outline=[[-2.65,-3.05],[-2.65,3.05],[-1.4,3.05],[0,.2],[1.4,3.05],[2.65,3.05],[2.65,-3.05],[1.4,-3.05],[1.4,.55],[.34,-1.55],[-.34,-1.55],[-1.4,.55],[-1.4,-3.05]];
  const shape=new THREE.Shape();outline.forEach(([x,y],i)=>i?shape.lineTo(x,y):shape.moveTo(x,y));shape.closePath();
  const geometry=new THREE.ExtrudeGeometry(shape,{depth:.8,bevelEnabled:true,bevelThickness:.1,bevelSize:.1,bevelSegments:5,steps:1,curveSegments:16});
  geometry.center();geometry.computeVertexNormals();
  const colors=new Float32Array(geometry.attributes.position.count*3);colors.fill(1);
  geometry.setAttribute('color',new THREE.BufferAttribute(colors,3));
  geometry.computeBoundingBox();geometry.computeBoundingSphere();geometry.userData.monogram='M';
  return geometry;
}
