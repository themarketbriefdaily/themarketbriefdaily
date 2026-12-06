# Investment Research — 1 November 2026

Local preview only. No publication, portfolio calculations, strategy changes or trading connections.

The combined navigation is Home, Investment Research, Newsletter, AURORA, Education and Karlo. It is generated from `config/site-navigation.json` on all 94 navigable pages. Portfolio, Quant and AI research URLs remain available. The homepage's first orbital card opens Investment Research; the former Strategies card now opens AURORA.

`scripts/build_investment_research.py` builds an accessible static gallery with eight existing portfolio/strategy destinations: four model portfolios and four systematic/AI research systems. Standalone company valuations, buyout case studies and the equity–bond academic project are collected on Karlo’s page, not in this gallery. Original downloads remain on their project pages. The gallery does not import live financial or paper-trading data. The project labels distinguish fictional buyouts, illustrative valuations, historical research and paper-trading work.

The `assets/investment-studio.js` module reuses the homepage's local refraction material pipeline and curved LED studio, with an original bevelled IR monogram and an Investment Research glitch backdrop. The IR lettering rotates, studio colours cycle, and bounded panel glitches remain decorative. No market feed or new paid service is connected. The floating masthead matches the homepage while retaining the shared navigation destinations.

The hero copy is pinned and translated upward by the exact document scroll distance, at full opacity until its entire box leaves the screen. Research headings and glass panels move upward with the document, with an additional small vertical parallax when reduced motion is not requested. They are never faded out or removed early. Reduced-motion users retain ordinary document scrolling and an initially paused studio.

All project links remain usable without JavaScript or WebGL. Search and category filters work on the static collection. The studio respects reduced motion, has an explicit pause/resume control, suspends updates when the document is hidden, and stops rendering unchanged frames while paused. If WebGL is unavailable, a CSS background remains. The shared branded introduction is inherited from the site shell.

Verification: shared shell/idempotency and destination checks on 94 pages; all eight portfolio/strategy links and assets, standalone-project placement on Karlo; homepage manifest/legacy routes; existing project downloads and model reconciliation; browser checks for category counts (4/4), search and empty state, mobile navigation, no horizontal overflow at 390px, scene pause/resume and no console errors. This is a presentation layer, not a change to AURORA's engine, risk, agent rules, holdout or services.
