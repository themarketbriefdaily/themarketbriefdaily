import * as THREE from './vendor/three.module.js';

// Local reference study. See reference/asset-provenance.json for source hashes.
// The source site's application bundle, analytics and network services are not run.
export function geometryFromGLB(buffer, nodeName) {
  const view = new DataView(buffer);
  if (view.getUint32(0, true) !== 0x46546c67 || view.getUint32(4, true) !== 2) throw new Error('Invalid GLB');
  const jsonLength = view.getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 20, jsonLength)));
  const binHeader = 20 + jsonLength;
  if (view.getUint32(binHeader + 4, true) !== 0x004e4942) throw new Error('Missing embedded geometry');
  if (json.buffers.some(b => b.uri)) throw new Error('External GLB buffers are not permitted');
  const binStart = binHeader + 8;
  const node = json.nodes.find(n => n.name === nodeName);
  if (!node || node.mesh === undefined) throw new Error('Reference A geometry is missing');
  const primitive = json.meshes[node.mesh].primitives[0];
  const components = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
  const typed = { 5126: Float32Array, 5123: Uint16Array, 5125: Uint32Array, 5121: Uint8Array };
  const attribute = index => {
    const accessor = json.accessors[index], bv = json.bufferViews[accessor.bufferView];
    const ArrayType = typed[accessor.componentType], itemSize = components[accessor.type];
    if (!ArrayType || !itemSize || bv.byteStride) throw new Error('Unsupported geometry layout');
    const start = binStart + (bv.byteOffset || 0) + (accessor.byteOffset || 0);
    const bytes = accessor.count * itemSize * ArrayType.BYTES_PER_ELEMENT;
    if (start + bytes > buffer.byteLength) throw new Error('Geometry buffer exceeds file');
    return new THREE.BufferAttribute(new ArrayType(buffer.slice(start, start + bytes)), itemSize, !!accessor.normalized);
  };
  const geometry = new THREE.BufferGeometry();
  for (const [key, name] of [['POSITION', 'position'], ['NORMAL', 'normal'], ['TEXCOORD_0', 'uv']]) {
    if (primitive.attributes[key] === undefined) throw new Error('Incomplete reference geometry');
    geometry.setAttribute(name, attribute(primitive.attributes[key]));
  }
  geometry.setIndex(attribute(primitive.indices));
  const color = new Float32Array(geometry.attributes.position.count * 3); color.fill(1);
  geometry.setAttribute('color', new THREE.BufferAttribute(color, 3));
  geometry.computeBoundingBox();
  const height = geometry.boundingBox.max.y - geometry.boundingBox.min.y;
  geometry.center(); geometry.scale(6.55 / height, 6.55 / height, 6.55 / height);
  geometry.computeBoundingSphere();
  geometry.userData.referenceName = nodeName;
  return geometry;
}

export async function loadReferenceAssets(onProgress) {
  let finished = 0;
  const read = async (path, binary = false) => {
    const response = await fetch(new URL(path, import.meta.url));
    if (!response.ok) throw new Error(`Local reference asset unavailable: ${path}`);
    const value = await response[binary ? 'arrayBuffer' : 'text']();
    onProgress(++finished / 10); return value;
  };
  const cubePromise = new THREE.CubeTextureLoader().loadAsync(
    ['px', 'nx', 'py', 'ny', 'pz', 'nz'].map(n => new URL(`./assets/envmap/${n}.png`, import.meta.url).href)
  ).then(texture => { onProgress(++finished / 10); return texture; });
  const [buffer, vertex, fragment, noise, cube, studioVertex, studioFragment, ...patterns] = await Promise.all([
    read('./assets/reference-scene.glb', true), read('./assets/shaders/mainLogoVert.glsl'),
    read('./assets/shaders/mainLogoFrag.glsl'), read('./assets/shaders/noise.glsl'), cubePromise,
    read('./assets/shaders/bgQuadVert.glsl'), read('./assets/shaders/bgQuadFrag.glsl'),
    read('./assets/shaders/pattern1Frag.glsl'), read('./assets/shaders/pattern2Frag.glsl'), read('./assets/shaders/pattern3Frag.glsl'),
  ]);
  return { geometry: geometryFromGLB(buffer, 'Alche_A'), vertex, fragment, noise, cube, studioVertex, studioFragment, patterns };
}

export function createReferencePipeline(renderer, assets) {
  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  const background = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType });
  const noiseTarget = new THREE.WebGLRenderTarget(64, 64, { type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter,
    wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, depthBuffer: false });
  const noiseScene = new THREE.Scene();
  const noiseCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 2); noiseCamera.position.z = 1;
  const noiseUniforms = { uTime: { value: 0 }, uScreenAspectRatio: { value: 1 }, uTex: { value: null } };
  const noiseMaterial = new THREE.ShaderMaterial({
    vertexShader: 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: assets.noise, uniforms: noiseUniforms, depthTest: false, depthWrite: false,
  });
  noiseScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), noiseMaterial));
  const uniforms = {
    uTrnsTex: { value: background.texture }, uNoiseTex: { value: noiseTarget.texture },
    uEnvMap: { value: assets.cube }, uTrnsWinRes: { value: size.clone() },
    uHideQuad: { value: 0 }, uKvOutVisibility: { value: 0 }, uScrollOutro: { value: 0 },
    uRoughness: { value: .1 }, uNoiseScale: { value: 9 },
    uMaterialColor: { value: new THREE.Vector3(255, 255, 255) },
    uTime: { value: 0 }, uVisionRotate: { value: 0 }, uServiceIn: { value: 0 },
    uServiceRotate: { value: 0 }, uScreenAspectRatio: { value: innerWidth / innerHeight },
  };
  const material = new THREE.ShaderMaterial({ vertexShader: assets.vertex,
    fragmentShader: assets.fragment, uniforms, transparent: true, toneMapped: false });
  return {
    material, noiseTexture: noiseTarget.texture,
    resize() {
      renderer.getDrawingBufferSize(size); background.setSize(size.x, size.y);
      uniforms.uTrnsWinRes.value.copy(size); uniforms.uScreenAspectRatio.value = innerWidth / innerHeight;
    },
    render(scene, camera, letter, time, beforeCapture) {
      noiseUniforms.uTime.value = uniforms.uTime.value = time;
      renderer.setRenderTarget(noiseTarget); renderer.render(noiseScene, noiseCamera);
      beforeCapture?.();
      letter.visible = false;
      renderer.setRenderTarget(background); renderer.render(scene, camera);
      letter.visible = letter.userData.showInHero !== false;
      renderer.setRenderTarget(null); renderer.render(scene, camera);
    },
  };
}
