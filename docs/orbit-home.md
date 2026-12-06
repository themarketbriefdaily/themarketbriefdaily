# Orbit homepage and revised navigation

The local homepage is now a scroll-driven 3D studio using the approved AURORA environment and reflective M sculpture. Five curved image planes travel across a real Three.js orbit: Portfolios, Newsletter, Strategies, Education and Karlo. The scene stays pinned while the document scrolls. The centre card has a normal page link, neighbouring cards are visible, and clicking a 3D image opens that destination. Previous/next buttons and a five-item card index provide alternatives to wheel/touch scrolling.

## Page structure

- Portfolios: `/investments.html`, existing model portfolios.
- Newsletter: `/posts.html`, existing research archive and Substack integration.
- Strategies: `/strategies.html`, a new combined landing page with Quant model entry points and the existing full AI research desk below them. Existing `/quant/` and `/ai-research.html` URLs remain available.
- Education: `/education.html`, existing learning library.
- Karlo: `/about.html`, existing personal/about page.
- AURORA remains its own page at `/aurora/`, linked from the global navigation and featured in the homepage introduction.

`config/site-navigation.json` drives the same seven primary destinations across 89 full pages: Home, Portfolios, Newsletter, Strategies, AURORA, Education, Karlo. The light headers use the same square MB monogram as the home brand. AURORA retains its own masthead identity.

## Assets and rendering

`assets/orbit/cards.json` holds the page-card destinations, labels and art. Five local SVG covers reuse existing site photography with original editorial graphics and gold, blue, violet, green and cyan palettes. No third-party example artwork or analytics was imported. `scripts/build_orbit_covers.py` regenerates these assets.

The homepage renderer is isolated in `aurora/home-scene.js` and `aurora/orbit-gallery.js`. The approved `aurora/scene.js`, studio, shaders and neural rendering modules are unchanged. Shared underlying scene resources are reused. Automatic rotation, colour cycling and bounded glitches run by default, as explicitly requested; Pause motion and the static site index remain available. Reduced-motion preferences still disable smooth scrolling. The non-animated `/?view=static` site index avoids WebGL and links directly to every destination; the same grid is available after a WebGL failure or without JavaScript.

## Validation

- `python scripts/check_site_shell.py`: 89 pages; desktop/mobile/footer navigation, destinations, original main/contextual content outside the intentionally replaced homepage, and repeat-generation stability.
- `python scripts/check_orbit_home.py`: all five covers and routes, valid SVGs, module syntax, static fallback, merged desk and legacy URLs.
- Browser: all five cards selected in order with the correct title, counter and destination; direct click on a mobile 3D card opens Portfolios; menu opens and dismisses with Escape; no horizontal overflow at 390 x 844; desktop orbit and merged Strategies content load.
- Browser: explicit static view creates no canvases, exposes five destination links and its Explore link scrolls to the index.
- Local preview only: http://127.0.0.1:4398/ . Not pushed or published. No trading services, strategy/risk state, agents or holdout data were accessed.

## Full-orbit revision

The homepage now uses an original bevelled, extruded M with the existing reflective/refraction material. AURORA retains its A. Cards occupy five equally spaced positions on a closed 360-degree ring around the M; no angular visibility cutoff removes the rear cards. Scrolling through five steps completes one revolution and brings the first card back to the front. Rear cards remain visible, with depth, perspective and radial orientation. The scroll runway was extended so the full revolution finishes before the footer.

Browser verification observed orbitTurns 1.000, Portfolios returning to active position, two cards in the rear half, changing sculpture rotation, Aurora → Spectrum colour cycling and ten recorded glitch pulses. No AURORA scene or trading code was modified.

## Subsequent entrance and live-feed revision

Cards now enter from off-screen right in sequence rather than fading in as a pre-populated ring. Once passed, they follow the full orbit. Curved live quote and headline ribbons were added; see live-market-ribbons.md for the data sources, refresh schedule, API server and deployment requirements. The current complete local preview runs on port 4399; port 4398 can use the same local API.
