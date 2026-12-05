const reports = {
  daily: ['Daily investment report / example', `<p><strong>Illustrative report — not a generated live report.</strong></p><p>A sample of AURORA’s intended daily output across asset classes. The ideas below are fictional format examples, not current recommendations or evidence of additional deployed strategies.</p><h3>Buy candidates</h3><p><strong>Equity basket A / illustrative.</strong> An improving earnings thesis would need dated source evidence, a valuation range and a clear statement of what is already priced in.</p><h3>Sell candidates</h3><p><strong>Bond fund B / illustrative.</strong> A duration-risk thesis would identify the rate scenario, the current exposure and the evidence that would invalidate the view. “Sell” could mean reducing an existing holding; it does not automatically mean opening a short.</p><h3>Watchlist</h3><p>Currency pair C, commodity D and digital asset E are placeholders for cross-asset coverage. A real report would name each instrument, time-stamp the observation and link the supporting evidence.</p><h3>What would change the view?</h3><p>Document the opposing case, missing evidence and a review date. Recommendations are research outputs; execution remains a separate, deterministic and human-supervised process.</p>`],
  signal: ['Investment thesis and scenario analysis', `<p><strong>Illustrative research template.</strong></p><p>For each asset, record the proposed action (buy, sell, hold or watch), the thesis, dated evidence, valuation or market assumptions, the opposing case and what would change the conclusion.</p><p>Coverage can include equities, funds, fixed income, FX, commodities and digital assets. This broad report format does not imply that every asset class has a deployed trading model.</p><p>The agent’s job is to explain and challenge a view, never to authorize an order.</p>`],
  sizing: ['Portfolio exposure and risk assessment', `<p><strong>Illustrative portfolio review.</strong></p><p>An attractive thesis does not determine position size. A sizing review must consider instrument availability, liquidity, transaction costs, existing exposure, correlation and the applicable risk limits.</p><p>A buy or sell label in a report is a research opinion. It is distinct from a model signal, an approved order and a completed trade. A report should make those states explicit.</p><p>This example reads no account, portfolio or live risk state, and changes no existing strategy settings.</p>`],
  method: ['Systematic research and validation', `<p><strong>Example methodology note.</strong></p><p>AURORA separates development selection from forward paper evidence. Its walk-forward framework compares training and testing windows, evaluates transaction costs and examines the neighborhood of selected windows rather than treating an isolated optimum as robust.</p><p>The framework is based on the supplied walk-forward paper, arXiv:2602.10785. A report should identify the data interval, selection rule, quarantined observations and whether results are development, holdout or forward paper.</p><p>This website reads no holdout, performs no new backtest and claims no current performance.</p>`]
};
const dialog = document.querySelector('#project-dialog');
document.querySelectorAll('.report-open').forEach(button => button.addEventListener('click', () => {
  const [title, content] = reports[button.dataset.report];
  document.querySelector('#dialog-title').textContent = title;
  document.querySelector('#dialog-content').innerHTML = content;
  dialog.showModal();
}));
const handoffs = [
  [0, 'Scout → research brief', 'Source notes become a structured research question, with assumptions kept visible.'],
  [1, 'News → context review', 'Headline identity, corrections and source timestamps form an auditable context record.'],
  [2, 'Macro → regime context', 'A retrospective macro study provides background. It is not evidence known at a historical trade time.'],
  [4, 'Signal Analyst → interpretation', 'A research thesis is tested against the opposing case, its supporting evidence and its conditions for reversal.'],
  [5, 'Position Quant → sizing review', 'Proposed exposure is compared with permitted exposure. An anomaly becomes a review item, never an agent-authorized trade.']
];
let step = 0, last = performance.now(), elapsed = 0;
function present() {
  const [agent, title, copy] = handoffs[step];
  document.querySelectorAll('[data-agent]').forEach(node => node.classList.toggle('is-active', Number(node.dataset.agent) === agent));
  document.querySelector('#handoff-title').textContent = title;
  document.querySelector('#handoff-copy').textContent = copy;
}
present();
setInterval(() => {
  const now = performance.now(), paused = document.hidden || window.auroraPrototype?.paused || window.auroraNeural?.paused || dialog.open;
  if (!paused) elapsed += Math.min(now - last, 500);
  last = now;
  document.body.classList.toggle('workflow-paused', Boolean(paused));

  if (elapsed >= 3200) { elapsed = 0; step = (step + 1) % handoffs.length; present(); }
}, 200);

// Scroll-revealed glass panels stay within the same animated studio environment.
document.body.classList.add('scene-enhanced');
const panels = [...document.querySelectorAll('.reveal-panel')];
const reveal = new IntersectionObserver(entries => entries.forEach(entry => {
  if (entry.isIntersecting) { entry.target.classList.add('is-revealed'); reveal.unobserve(entry.target); }
}), { threshold: .08, rootMargin: '0px 0px 55px 0px' });
panels.forEach(panel => {
  reveal.observe(panel);
  panel.addEventListener('pointermove', event => {
    if (event.pointerType !== 'mouse' || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const r = panel.getBoundingClientRect();
    panel.style.setProperty('--tilt-y', ((event.clientX - r.left) / r.width - .5) * 1.7 + 'deg');
    panel.style.setProperty('--tilt-x', -((event.clientY - r.top) / r.height - .5) * 1.3 + 'deg');
  });
  panel.addEventListener('pointerleave', () => {
    panel.style.setProperty('--tilt-x', '0deg'); panel.style.setProperty('--tilt-y', '0deg');
  });
});

let reflectionPending = false;
const updateReflections = () => {
  reflectionPending = false;
  panels.forEach(panel => {
    const rect = panel.getBoundingClientRect();
    if (rect.bottom > 0 && rect.top < innerHeight) {
      const p = Math.max(0, Math.min(1, (innerHeight - rect.top) / (innerHeight + rect.height)));
      panel.style.setProperty('--reflection-pos', (20 + p * 65) + '%');
    }
  });
};
window.addEventListener('scroll', () => { if (!reflectionPending) { reflectionPending = true; requestAnimationFrame(updateReflections); } }, { passive: true });
updateReflections();
