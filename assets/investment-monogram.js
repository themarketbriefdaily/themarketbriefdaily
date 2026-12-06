import * as THREE from '/aurora/vendor/three.module.js';

/** Original bevelled IR lettering, including a real opening in the R bowl. */
export function createInvestmentMonogram() {
 const i=new THREE.Shape();
 const outline=[[-3.15,3],[-1.35,3],[-1.35,2.16],[-1.83,2.16],[-1.83,-2.16],[-1.35,-2.16],[-1.35,-3],[-3.15,-3],[-3.15,-2.16],[-2.67,-2.16],[-2.67,2.16],[-3.15,2.16]];
 outline.forEach(([x,y],n)=>n?i.lineTo(x,y):i.moveTo(x,y));i.closePath();
 const r=new THREE.Shape();r.moveTo(-.76,-3);r.lineTo(-.76,3);r.lineTo(.95,3);
 r.bezierCurveTo(2.65,3,3.12,2.28,3.12,1.25);r.bezierCurveTo(3.12,.35,2.68,-.2,1.83,-.46);
 r.lineTo(3.34,-3);r.lineTo(1.98,-3);r.lineTo(.62,-.67);r.lineTo(.35,-.67);r.lineTo(.35,-3);r.closePath();
 const hole=new THREE.Path();hole.moveTo(.35,1.98);hole.lineTo(.35,.38);hole.lineTo(.92,.38);
 hole.bezierCurveTo(1.72,.38,1.99,.69,1.99,1.2);hole.bezierCurveTo(1.99,1.74,1.69,1.98,.92,1.98);hole.closePath();r.holes.push(hole);
 const geometry=new THREE.ExtrudeGeometry([i,r],{depth:.8,bevelEnabled:true,bevelThickness:.1,bevelSize:.08,bevelSegments:5,steps:1,curveSegments:22});
 geometry.center();geometry.computeVertexNormals();
 const colors=new Float32Array(geometry.attributes.position.count*3);colors.fill(1);geometry.setAttribute('color',new THREE.BufferAttribute(colors,3));
 geometry.computeBoundingBox();geometry.computeBoundingSphere();geometry.userData.monogram='IR';return geometry;
}
