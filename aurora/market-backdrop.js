import * as THREE from './vendor/three.module.js';

/** Configurable wordmark layouts with brief, local scan-line glitches. */
export function createMarketBackdrop(options = {}) {
  const canvas = document.createElement('canvas'); canvas.width = 2048; canvas.height = 512;
  const clean = document.createElement('canvas'); clean.width = canvas.width; clean.height = canvas.height;
  const ctx = canvas.getContext('2d'), ink = clean.getContext('2d');
  const layouts = options.layouts || [
    { lines: ['THE MARKET', 'BRIEF DAILY'], size: 220, spacing: 226 },
    { lines: ['THE MARKET BRIEF DAILY'], size: 300, spacing: 300 },
    { lines: ['THE MARKET', 'BRIEF', 'DAILY'], size: 162, spacing: 164 },
  ];
  const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace;
  let previousLayout = -1, previousPulse = '', wasGlitch = false, events = 0;
  function draw(time = 0, animate = true) {
    const index = animate ? Math.floor(time / 5.4) % layouts.length : Math.max(previousLayout, 0);
    const phase = time % 5.4;
    const glitch = animate && (phase > 4.95 && phase < 5.14 || phase > 5.33);
    const pulse = glitch ? Math.floor(time * 18) : -1;
    if (index === previousLayout && !glitch && !wasGlitch) return;
    if (index === previousLayout && glitch && previousPulse === pulse) return;
    if (index !== previousLayout) {
      const layout = layouts[index];
      ink.clearRect(0, 0, clean.width, clean.height);
      ink.fillStyle = '#ffffff'; ink.textAlign = 'center'; ink.textBaseline = 'middle';
      ink.font = `900 ${layout.size}px Arial`;
      layout.lines.forEach((line, i) => ink.fillText(line, 1024, 256 + (i - (layout.lines.length - 1) / 2) * layout.spacing, 2000));
      previousLayout = index;
    }
    ctx.clearRect(0, 0, canvas.width, canvas.height); ctx.drawImage(clean, 0, 0);
    if (glitch) {
      // Three displaced strips, not a whole-screen flash or a rapid strobe.
      const shift = Math.sin(pulse * 2.7) * 29;
      for (let i = 0; i < 3; i++) {
        const y = 45 + ((pulse * 37 + i * 137) % 415), h = 10 + i * 6;
        ctx.clearRect(0, y, canvas.width, h);
        ctx.drawImage(clean, 0, y, clean.width, h, shift * (i % 2 ? -1 : 1), y, clean.width, h);
        ctx.save(); ctx.globalAlpha = .18; ctx.globalCompositeOperation = 'source-atop';
        ctx.fillStyle = i % 2 ? '#b7a7ff' : '#83f5ed'; ctx.fillRect(0, y, canvas.width, h); ctx.restore();
      }
      if (!wasGlitch) events++;
    }
    wasGlitch = glitch; previousPulse = pulse; texture.needsUpdate = true;
  }
  draw(0, false);
  return { texture, update: draw, get layout() { return previousLayout; }, get glitches() { return events; } };
}
