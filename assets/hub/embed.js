/* When a hub page is shown inside Money Hub (in a frame) it drops the Market Brief Daily website chrome.
   Opened on its own, nothing changes. */
try { if (window.self !== window.top) document.documentElement.classList.add('mbd-embedded'); } catch (e) { document.documentElement.classList.add('mbd-embedded'); }
document.addEventListener('DOMContentLoaded', function () {
  if (!document.documentElement.classList.contains('mbd-embedded')) return;
  document.querySelectorAll('#mbd-loader,.mbd-site-header,.mbd-site-footer,.skip-link').forEach(function (n) { n.remove(); });
  document.body.classList.remove('mbd-loader-enabled', 'mbd-loader-preview');
});
