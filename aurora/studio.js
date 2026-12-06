import * as THREE from './vendor/three.module.js';

const fullscreenVertex = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
const patternNames = ['Aurora', 'Monochrome', 'Spectrum'];

function quadTreeGeometry(seed) {
  const random = () => { seed = (1664525 * seed + 1013904223) >>> 0; return seed / 4294967296; };
  const base = new THREE.BoxGeometry(1, 1, .005, 4, 4, 1);
  const geometry = new THREE.InstancedBufferGeometry();
  for (const name of ['position', 'normal', 'uv']) geometry.setAttribute(name, base.attributes[name].clone());
  geometry.setIndex(base.index.clone()); base.dispose();
  const positions = [], scales = [], ids = [], depths = [];
  const subdivide = (x, y, depth) => {
    const size = 1 / 2 ** depth;
    if ((depth > 2 && random() < .5) || depth > 3) {
      positions.push(x, y, 0); scales.push(size, size);
      ids.push(random(), random(), random(), random()); depths.push(depth); return;
    }
    for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++)
      subdivide(x + (i * 2 - 1) * size / 4, y + (j * 2 - 1) * size / 4, depth + 1);
  };
  subdivide(0, 0, 0);
  for (const [name, data, size] of [['instancePosition', positions, 3], ['instanceScale', scales, 2],
    ['instanceID', ids, 4], ['instanceDepth', depths, 1]]) {
    geometry.setAttribute(name, new THREE.InstancedBufferAttribute(new Float32Array(data), size));
  }
  geometry.instanceCount = depths.length;
  return geometry;
}

export function createStudio(renderer, assets, noiseTexture, logoTexture) {
  const pixel = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  pixel.needsUpdate = true;
  const patternScene = new THREE.Scene();
  const patternCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 2); patternCamera.position.z = 1;
  const patternUniforms = { uNoiseTex: { value: noiseTexture }, uFluidsTex: { value: pixel },
    uTime: { value: 0 }, uNoise: { value: 0 }, uContour: { value: 0 }, uTheme: { value: 0 }, uPatternType: { value: 0 } };
  const targets = assets.patterns.map(() => new THREE.WebGLRenderTarget(384, 256, {
    type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false,
  }));
  const patternMaterials = assets.patterns.map(fragmentShader => new THREE.ShaderMaterial({
    vertexShader: fullscreenVertex, fragmentShader, uniforms: patternUniforms, depthWrite: false, depthTest: false,
  }));
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), patternMaterials[0]); patternScene.add(screen);
  const u = {
    uTime: { value: 0 }, uScreenResolution: { value: new THREE.Vector2() },
    uLogoTex: { value: logoTexture }, uPatternCurrent: { value: targets[0].texture }, uPatternNext: { value: targets[0].texture },
    uPatternSelect: { value: 1 }, uPatternSelectType: { value: 0 }, uPatternType: { value: 0 }, uLogoDisplayType: { value: 0 },
    uUVShift: { value: 0 }, uUVShiftPower: { value: 0 }, uUVShiftHash: { value: 0 },
    uBlackOut: { value: 0 }, uBlackOutHash: { value: 0 },
    uScale: { value: new THREE.Vector3(15, 15, 1) }, uFluidsTex: { value: pixel },
    uScroll: { value: 0 }, uScrollPage: { value: 0 }, uScrollPageLerp: { value: 0 },
    uHide: { value: 0 }, uHideQuad: { value: 0 },
    uWorks1Tex: { value: pixel }, uWorks2Tex: { value: pixel }, uWorksTitleTex: { value: pixel },
    uWorks1Loaded: { value: 0 }, uWorks2Loaded: { value: 0 },
    uWorks1Aspect: { value: 1 }, uWorks2Aspect: { value: 1 }, uWorksTitleProgress: { value: 0 },
    uScreenAspectRatio: { value: innerWidth / innerHeight },
  };
  const material = new THREE.ShaderMaterial({
    vertexShader: assets.studioVertex.replace('vPatternSelect=0.0;if', 'vPatternSelect=0.0;if(uPatternSelectType==3.0){vPatternSelect=uPatternSelect;}else if'),
    fragmentShader: assets.studioFragment.replaceAll('1204.0/250.0', '2048.0/512.0'),
    uniforms: u, defines: { WORKS_NUM: '1' }, transparent: true, depthWrite: false,
    side: THREE.DoubleSide, toneMapped: false,
  });
  const geometries = [241, 920, 1783, 3358].map(quadTreeGeometry);
  const mesh = new THREE.Mesh(geometries[0], material);
  mesh.frustumCulled = false; mesh.renderOrder = -1000; mesh.name = 'Curved segmented LED studio';
  let current = 0, next = 0, transitionStart = -10, transitionDuration = .8, transitionType = 0;
  let nextCycle = 3.8, lastLayout = 0, lastFlicker = -1, manualChange = false, cycle = true;
  let transitions = 0, flickerEvents = 0, effect = true, latestTime = 0;
  const select = (index, time, automatic = false) => {
    index = (index + 3) % 3;
    if (index === next && !manualChange) return;
    current = next; next = index; transitionStart = time; transitions++;
    transitionDuration = effect ? [1.4, .8, 1.8][transitions % 3] : 1.8;
    transitionType = effect ? transitions % 3 : 3;
    u.uPatternCurrent.value = targets[current].texture; u.uPatternNext.value = targets[next].texture;
    u.uPatternSelectType.value = transitionType; u.uLogoDisplayType.value = transitions % 3;
    nextCycle = time + 4.2 + (transitions % 3) * .65;
    if (!automatic) manualChange = false;
  };
  return {
    mesh,
    setTheme(theme, paused = false) { cycle = theme === 'aurora'; manualChange = true; select(theme === 'silver' ? 1 : theme === 'spectrum' ? 2 : 0, latestTime); if (paused) transitionStart = latestTime - transitionDuration; },
    setEffects(enabled) { effect = enabled; if (!enabled) { u.uBlackOut.value = 0; u.uUVShift.value = 0; } },
    nextPattern(paused = false) { manualChange = true; select((next + 1) % 3, latestTime); if (paused) transitionStart = latestTime - transitionDuration; },
    resize(camera) {
      renderer.getDrawingBufferSize(u.uScreenResolution.value);
      u.uScreenAspectRatio.value = camera.aspect;
      const height = 2 * camera.position.z * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
      const dimension = Math.max(height, height * camera.aspect);
      u.uScale.value.set(dimension, dimension, 1);
      const width = Math.min(640, Math.round(u.uScreenResolution.value.x * .45));
      const ph = Math.max(128, Math.round(width / camera.aspect)); targets.forEach(t => t.setSize(width, ph));
    },
    update(time, canAnimate) {
      latestTime = time; u.uTime.value = patternUniforms.uTime.value = time;
      if (canAnimate && cycle && time >= nextCycle) select((next + 1) % 3, time, true);
      const progress = THREE.MathUtils.clamp((time - transitionStart) / transitionDuration, 0, 1);
      u.uPatternSelect.value = progress;
      // Local animation uses bounded panel-level glitches rather than whole-screen white strobes.
      const bucket = Math.floor(time / 1.35), phase = time % 1.35;
      const pulse = effect && phase < .15 ? Math.sin(phase / .15 * Math.PI) : 0;
      if (canAnimate && pulse > 0 && bucket !== lastFlicker) { flickerEvents++; lastFlicker = bucket; }
      u.uBlackOut.value = pulse * .34; u.uBlackOutHash.value = bucket * .713;
      u.uUVShift.value = effect ? .24 + pulse * .26 : 0;
      u.uUVShiftPower.value = effect ? Math.pow(Math.max(0, 1 - phase / .65), 3) * .55 : 0;
      u.uUVShiftHash.value = bucket * .431;
      if (canAnimate && effect && Math.floor(time / 6) !== lastLayout && progress >= 1) {
        lastLayout = Math.floor(time / 6); mesh.geometry = geometries[lastLayout % geometries.length];
      }
      for (const index of new Set([current, next])) {
        screen.material = patternMaterials[index]; renderer.setRenderTarget(targets[index]); renderer.render(patternScene, patternCamera);
      }
      return { pattern: patternNames[next], patternIndex: next, patternTransitions: transitions,
        flickerEvents, tiles: mesh.geometry.instanceCount, studioTime: time, effects: effect,
        transitionProgress: progress, automaticCycle: cycle };
    },
  };
}
