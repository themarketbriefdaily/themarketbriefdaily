import * as THREE from './vendor/three.module.js';
import { loadReferenceAssets, createReferencePipeline } from './reference-material.js';
import { createStudio } from './studio.js';
import { createOrbitGallery } from './orbit-gallery.js?v=research-2';
import { createMarketMonogram } from './market-monogram.js';
import { createMarketRibbons } from './market-ribbons.js?v=foreground-1024';
import { createMarketBackdrop } from './market-backdrop.js?v=full-name-1';

const $ = (selector) => document.querySelector(selector);
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const state = { ready: false, theme: 'aurora', paused: false,
  reducedMotion: reducedMotion.matches, dragging: false, visible: true, inView: true,
  frames: 0, dragCount: 0, resetCount: 0, renderer: 'initializing',
  rotation: [0, 0, 0], loaded: 0, version: 'market-brief-full-orbit-v2',
  screenSpaceRefraction: true, meshVertices: 0, roughness: .1, noiseScale: 9 };
// Read-only diagnostics for local QA. No model, trade, account or provider access.
Object.defineProperty(window, 'auroraPrototype', { get: () => JSON.parse(JSON.stringify(state)) });
const loading = (fraction, note) => {
  state.loaded = fraction; $('#load-progress').style.width = `${fraction * 100}%`;
  $('#load-note').textContent = note;
};
const finishLoading = () => $('#loader').classList.add('is-ready');
$('#skip-loading').addEventListener('click', finishLoading);

const chapters = {
  overview: ['Investment research overview', '<p>AURORA is an independent research project exploring rules-based BTC and ETH strategies. It combines data validation, walk-forward research and deterministic risk controls.</p><p>This page explores the visual identity. Its sculpture and moving environment are illustrative, not neural activity or market observations.</p>'],
  research: ['Research methodology', '<p>The research uses EMA crossover candidates evaluated through walk-forward training and testing. Development-selected results are kept distinct from forward paper evidence.</p><ul><li>Point-in-time data and source-quality checks.</li><li>Explicit transaction-cost assumptions.</li><li>Window robustness and documented selection.</li><li>A reserved holdout, separate from this prototype.</li></ul>'],
  risk: ['Risk framework', '<p>Position sizing and risk limits are deterministic. Agents do not authorize trades.</p><ul><li>Volatility targeting and notional limits.</li><li>Prior-bar correlation estimates.</li><li>Daily, weekly and peak-drawdown controls.</li><li>Human review of failures and latched events.</li></ul><p>No risk state is read or changed by this visual prototype.</p>'],
  about: ['About AURORA', '<p>AURORA is part of The Market Brief Daily, Karlo Weeks’s finance research and learning portfolio.</p><p>The purpose is to make methods, assumptions and limitations understandable. It is a research and paper-trading project, with no client capital managed.</p>'],
};
const dialog = $('#project-dialog');
document.querySelectorAll('[data-chapter]').forEach(button => button.addEventListener('click', () => {
  const [title, body] = chapters[button.dataset.chapter];
  $('#dialog-title').textContent = title; $('#dialog-content').innerHTML = body;
  if (!dialog.open) dialog.showModal();
}));
$('#close-dialog').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => { if (event.target === dialog) {
  const rect = dialog.getBoundingClientRect();
  if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
}});

async function init() {
  loading(.12, 'Creating the environment');
  const stage = $('#stage');
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.65));
  renderer.setSize(innerWidth, innerHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
  stage.appendChild(renderer.domElement);
  renderer.domElement.setAttribute('aria-label', 'Interactive studio with a rotating reflective letter M and five orbiting page cards. Scroll to browse. Page links are also available in the navigation.');
  renderer.domElement.setAttribute('role', 'img'); renderer.domElement.tabIndex = 0;
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#030706');
  const camera = new THREE.PerspectiveCamera(39, innerWidth / innerHeight, .1, 150);
  let zoom = 12.4, lastInteraction = performance.now(), pointerX = 0, pointerY = 0, cameraX = 0, cameraY = 0;
  const isMobile = () => innerWidth < 650;
  const placeCamera = () => {
  camera.position.set(cameraX * .5,
      (isMobile() ? 1.15 : .2) + cameraY * .25, isMobile() ? zoom + 5.9 : zoom);
    camera.lookAt(isMobile() ? 0 : .22, isMobile() ? .1 : .04, 0);
  };
  placeCamera();
  loading(.2, 'Loading the reference geometry');
  const assets = await loadReferenceAssets(progress => loading(.2 + progress * .55, 'Loading geometry and materials'));
  assets.geometry.dispose(); assets.geometry=createMarketMonogram();
  const pipeline = createReferencePipeline(renderer, assets);
  const backdrop = createMarketBackdrop();
  const textTexture = backdrop.texture;
  const studio = createStudio(renderer, assets, pipeline.noiseTexture, textTexture);
  scene.add(studio.mesh);
  const textPlane = new THREE.Mesh(new THREE.PlaneGeometry(18.6, 4.65),
    new THREE.MeshBasicMaterial({ map: textTexture, transparent: true, opacity: .95, depthWrite: false }));
  textPlane.position.set(0, .05, -4.1); scene.add(textPlane);

  const material = pipeline.material;
  $('#roughness').addEventListener('input', event => {
    state.roughness = Number(event.target.value);
    material.uniforms.uRoughness.value = state.roughness;
    $('#roughness-value').textContent = state.roughness.toFixed(2);
  });
  $('#noise-scale').addEventListener('input', event => {
    state.noiseScale = Number(event.target.value);
    material.uniforms.uNoiseScale.value = state.noiseScale;
    $('#noise-value').textContent = state.noiseScale.toFixed(1);
  });
  const letter = new THREE.Mesh(assets.geometry, material); letter.position.set(-.3, .08, .1);
  state.meshVertices = assets.geometry.attributes.position.count;
  letter.rotation.set(.02, -.13, -.035); scene.add(letter);
  loading(.78, 'Preparing the page cards');
  const gallery = await createOrbitGallery(scene,camera,stage);
  const marketRibbons=createMarketRibbons(camera,renderer);

  let yaw = -.13, pitch = .02, roll = -.035, vx = 0, vy = 0, previous = null;
  let motionTime = 0, lastFrame = performance.now();
  const reset = () => {
    yaw = -.13; pitch = .02; roll = -.035; vx = vy = 0; zoom = 12.4;
    letter.rotation.set(pitch, yaw, roll); state.resetCount++; lastInteraction = performance.now();
    $('#keyboard-note').textContent = 'Orientation reset'; setTimeout(() => $('#keyboard-note').textContent = '', 1400);
  };
  $('#reset').addEventListener('click', reset); $('#home').addEventListener('click', reset);
  const setPause = (pause) => {
    state.paused = pause; $('#pause').textContent = pause ? 'Resume motion ▷' : 'Pause motion Ⅱ';
    $('#pause').setAttribute('aria-pressed', String(pause));
  };
  setPause(state.paused);
  $('#pause').addEventListener('click', () => setPause(!state.paused));
  reducedMotion.addEventListener('change', event => {
    state.reducedMotion = event.matches; vx = vy = 0;
  });
  stage.addEventListener('pointerdown', event => {
    previous = [event.clientX, event.clientY]; state.dragging = true;
    renderer.domElement.classList.add('dragging'); stage.setPointerCapture(event.pointerId);
    renderer.domElement.focus({ preventScroll: true }); lastInteraction = performance.now(); state.dragCount++;
  });
  stage.addEventListener('pointermove', event => {
    pointerX = (event.clientX / innerWidth - .5) * 2; pointerY = -(event.clientY / innerHeight - .5) * 2;
    if (scrollY > innerHeight*.35) return;
    if (!previous) {
      if (!state.paused) {
        vx += (event.movementX || 0) * .00013; vy += (event.movementY || 0) * .00013;
        lastInteraction = performance.now();
      }
      return;
    }
    vx = (event.clientX - previous[0]) * .005; vy = (event.clientY - previous[1]) * .005;
    yaw += vx; pitch = THREE.MathUtils.clamp(pitch + vy, -1.25, 1.25);
    letter.rotation.set(pitch, yaw, roll); previous = [event.clientX, event.clientY]; lastInteraction = performance.now();
  });
  const endDrag = () => { previous = null; state.dragging = false; renderer.domElement.classList.remove('dragging'); };
  stage.addEventListener('pointerup', endDrag); stage.addEventListener('pointercancel', endDrag);
  stage.addEventListener('lostpointercapture', endDrag);
  stage.addEventListener('wheel', event => {
    if (!event.ctrlKey && !event.metaKey) return;
    event.preventDefault(); zoom = THREE.MathUtils.clamp(zoom + event.deltaY * .005, 9, 16.5);
    lastInteraction = performance.now();
  }, { passive: false });
  renderer.domElement.addEventListener('keydown', event => {
    if (dialog.open) return;
    if (event.key.startsWith('Arrow')) {
      event.preventDefault(); yaw += event.key === 'ArrowRight' ? .12 : event.key === 'ArrowLeft' ? -.12 : 0;
      pitch = THREE.MathUtils.clamp(pitch + (event.key === 'ArrowDown' ? .12 : event.key === 'ArrowUp' ? -.12 : 0), -1.25, 1.25);
      letter.rotation.set(pitch, yaw, roll); lastInteraction = performance.now();
    } else if (event.key.toLowerCase() === 'r') reset();
    else if (event.key === ' ') { event.preventDefault(); setPause(!state.paused); }
  });
  const resize = () => {
    camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
    pipeline.resize();
    letter.position.x = isMobile() ? 0 : -.3;
    letter.position.y = isMobile() ? 1.2 : .08;
    letter.scale.setScalar(isMobile() ? .67 : 1);
    const backdropWidth=2*((isMobile()?zoom+5.9:zoom)-textPlane.position.z)*Math.tan(THREE.MathUtils.degToRad(camera.fov/2))*camera.aspect;
    textPlane.scale.setScalar(Math.min(1,backdropWidth*.96/18.6));
    textPlane.position.y = isMobile() ? 1.2 : .05;
    placeCamera(); studio.resize(camera); marketRibbons.resize();
  };
  resize();
  window.addEventListener('resize', resize);
  const render = now => {
    const pageProgress = THREE.MathUtils.clamp(scrollY / innerHeight, 0, 1);
    const dt = THREE.MathUtils.clamp((now - lastFrame) / 1000, 0, .08); lastFrame = now;
    if (!state.visible || !state.inView) return;
    if (!state.paused && !dialog.open) {
      motionTime += dt;
      cameraX = THREE.MathUtils.lerp(cameraX, pointerX, Math.min(dt * 3, 1));
      cameraY = THREE.MathUtils.lerp(cameraY, pointerY, Math.min(dt * 3, 1));
      if (!state.dragging) {
        vx *= Math.exp(-dt * 6); vy *= Math.exp(-dt * 6);
        yaw += vx * dt * 28; pitch = THREE.MathUtils.clamp(pitch + vy * dt * 28, -1.25, 1.25);
        if (now - lastInteraction > 2500) {
          pitch = THREE.MathUtils.lerp(pitch, .02, Math.min(dt * .65, 1));
        }
        yaw += dt * .10;
        letter.rotation.set(pitch + Math.sin(motionTime * .26) * .025, yaw, roll);
      }
    }
    const scroll = scrollY / innerHeight;
    const galleryState=gallery.update(now,scroll);
    marketRibbons.update(dt,!state.paused&&!dialog.open);
    backdrop.update(motionTime,!state.paused&&!dialog.open);
    stage.dataset.backdropText='THE MARKET BRIEF DAILY';
    stage.dataset.backdropLayout=String(backdrop.layout);stage.dataset.backdropGlitches=String(backdrop.glitches);
    letter.position.y=(isMobile()?1.2:.08)+Math.sin(motionTime*.7)*.065;
    letter.userData.showInHero=true;
    letter.position.z=THREE.MathUtils.lerp(.1,-2.2,THREE.MathUtils.smoothstep(scroll,.2,.85));
    textPlane.visible=scroll<.5;
    textPlane.position.y=isMobile()?1.2:.05;
    const introOpacity=1-THREE.MathUtils.smoothstep(scroll,.05,.46);
    const intro=document.querySelector('.home-intro');
    // Move with the document until the entire introduction clears the viewport.
    // It must not fade or become inert while any of the copy is still on screen.
    intro.style.opacity='1';intro.style.transform=`translate3d(0,${-Math.max(0,scrollY)}px,0)`;intro.inert=scrollY>=innerHeight;
    const controls=document.querySelector('.scene-controls');controls.style.opacity=String(introOpacity);controls.inert=introOpacity<.3;
    document.querySelector('.orientation').style.opacity=String(.75*(1-THREE.MathUtils.smoothstep(scroll,.2,.65)));
    state.scrollProgress=scroll;state.card=galleryState.active;
    stage.dataset.activeCard=String(galleryState.active);stage.dataset.orbitVisible=String(galleryState.visible);
    studio.mesh.rotation.y=0;
    stage.style.pointerEvents='auto';
    placeCamera(); pipeline.render(scene, camera, letter, motionTime, () =>
      Object.assign(state, studio.update(motionTime, !state.paused && !dialog.open))); marketRibbons.render();state.frames++;
    state.rotation = letter.rotation.toArray().slice(0, 3);
    if (state.frames % 6 === 0) { $('#quaternion').textContent = letter.quaternion.toArray().map(n => n.toFixed(2)).join('  '); stage.dataset.rotation=yaw.toFixed(3); stage.dataset.pattern=state.pattern; stage.dataset.glitches=String(state.flickerEvents); }
  };
  const visibility = () => {
    state.visible = !document.hidden;
    renderer.setAnimationLoop(state.visible ? render : null); lastFrame = performance.now();
  };
  document.addEventListener('visibilitychange', visibility);
  // The studio continues behind all research sections; hidden tabs still suspend rendering.
  renderer.domElement.addEventListener('webglcontextlost', event => {
    event.preventDefault(); document.body.classList.add('orbit-webgl-failed'); state.renderer = 'context-lost'; renderer.setAnimationLoop(null);
    $('#fallback').hidden = false;
  });
  pipeline.render(scene, camera, letter, 0, () => Object.assign(state, studio.update(0, false)));marketRibbons.render(); loading(1, 'Ready to explore');
  state.ready = true; state.renderer = 'WebGL'; stage.dataset.ready='true'; stage.dataset.monogram='M';
  renderer.setAnimationLoop(render);
  // No artificial minimum delay: the scene is revealed as soon as it has rendered.
  requestAnimationFrame(finishLoading);
}

if (new URLSearchParams(location.search).get('view') === 'static') {
  document.body.classList.add('orbit-webgl-failed','orbit-static-view');
  document.querySelectorAll('a[href="#explore"]').forEach(link=>link.href='#site-index');
  $('#quaternion').textContent='Static view';finishLoading();
} else init().catch(error => {
  state.renderer = 'unavailable'; state.error = String(error.message || error);
  $('#fallback').hidden = false; document.body.classList.add('orbit-webgl-failed'); document.querySelectorAll('a[href="#explore"]').forEach(link=>link.href='#site-index'); finishLoading();
  $('#quaternion').textContent = '3D unavailable';
});
