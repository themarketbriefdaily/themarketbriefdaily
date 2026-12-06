# Investment Research section orbit — 1 November 2026

Local preview only; no trading, research-model, provider or service changes.

Three borderless curved WebGL cards share the IR monogram’s scene, camera and depth buffer. Their destinations are Investment Approaches, Portfolios & Strategies, and AURORA. Scrolling alone brings them from the right, across the front and around the letters, using the homepage’s orbital spacing. There is no timer-driven card rotation or drag-to-rotate. Arrow controls scroll to a card; direct card selection, Enter and ordinary section links also work. With WebGL or JavaScript unavailable, static section links remain available.

Choosing a section freezes the orbital phase, carries the card group upward with the document, and brings the selected section’s text into view from below. The unused selection track collapses so this transition takes one viewport. Only the selected section appears; content cards have no borders. Back to Research Sections restores the full track at the selected card. Scrolling naturally back above that point also returns to the chooser. Hash links, browser Back, category shortcuts and the portfolio/strategy search remain supported. The section panels are lightly tinted and retain the homepage typography and Markets. Models. Perspective. signature. Copy and cards move upward without opacity fades.

The live AURORA graphic reuses `aurora/neural.js`: the same rotating clusters and travelling light beams. Its network is labelled illustrative, not model telemetry. The AURORA card image is a clean capture of this existing graphic. The only change to that shared visualization is a null-safe dialog lookup so it also works on the Investment Research page.

New assets were generated using the built-in image-generation tool, then copied unchanged into the website:

- `assets/investment-art/portfolio-construction.png`
- `assets/investment-art/systematic-strategies.png`
- `assets/investment-art/vp-macd.png`

The complete final prompt set is stored in `assets/investment-art/prompts.json`. Artwork uses photographed glass and machined-metal compositions with controlled amber, mint and violet light. It is conceptual artwork, not a financial chart. Original generated files remain in the Codex generated-images folder. No images were replaced in their source locations.

Reused artwork: `assets/investment-art/aurora-network.png`, captured from the existing browser-local neural visualization. Original project/report URLs, personal case-study placement on Karlo and shared navigation remain preserved.

Verified: direct WebGL card selection; all three section routes; return to the menu; construction filter (four models); full collection (eight entries); VP-MACD search and image; live neural canvas; no console errors; no horizontal overflow at 390px; shared shell and all existing project downloads/model reconciliations pass. The optional `motion=full` preview enables the requested animation without changing operating-system preferences.
