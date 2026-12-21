# Live market ribbons and card entrance

The homepage now stages Portfolios off-screen to the right at full material opacity. Scrolling moves it into the centre. Each later card enters from the right in order, and previously passed cards continue around the M. The cards no longer use the scroll-entry opacity ramp; the caption and footer retain their own visibility transitions.

Two curved vector ribbons sit below the navigation: Yahoo Finance prices move left, and BBC News Business headlines move right. Their content follows curved paths rather than a straight marquee. The visible feed-source panel provides full links, retrieval timestamps, individual quote times, session labels and article publication times. Ambient pause also pauses both ribbons.

## Live sources

- Quotes: the website’s existing public Yahoo Finance chart endpoint, queried for S&P 500, Nasdaq 100, FTSE 100, DAX, Apple, Microsoft, Nvidia, Amazon, Alphabet, Meta, Tesla and Berkshire Hathaway. Refresh/cache: 60 seconds. This is an unofficial public endpoint and can rate-limit or change. No API key, paid provider or broker connection is used.
- Headlines: BBC Business RSS (`https://feeds.bbci.co.uk/news/business/rss.xml`), exposed through the website’s JSON endpoint. Refresh/cache: 180 seconds. Headlines, dates, attribution and original article links only; article bodies are not copied.
- Yahoo’s exchange-delay documentation: https://help.yahoo.com/kb/SLN2352.html . A refresh is not a guarantee of exchange-level real-time pricing. The quote detail retains the provider’s original observation timestamp and identifies observations outside the regular session. Unspecified venue delays are not labelled as zero delay.

## Run the preview and API

`python scripts/serve_market_site.py --port 4399`

Open http://127.0.0.1:4399/ . The older preview on port 4398 also fetches the local API on 4399. The server binds loopback only; it does not modify or start any trading services.

Endpoints: `/api/market/quotes` and `/api/market/news`. Fixed provider URLs, in-memory caching and a limited quote list prevent the endpoint from acting as an arbitrary URL proxy. Failures keep the last successful response marked stale and preserve its original retrieval timestamp. Initial failure returns no invented values. Data errors do not stop the scene animation.

Production publication requires hosting these two server-side endpoints, or equivalent routes, behind the website’s HTTPS origin. A static GitHub Pages upload alone cannot run this Python API. The frontend uses same-origin endpoints outside the local preview. No publication has occurred.

## Validation

- Both providers returned HTTP 200 during implementation. The API returned 12 valid quotes and 18 dated BBC headlines with stale=false; retrieval timestamps were displayed in the browser.
- Five unit tests cover headline validation/deduplication, lookalike-host rejection, cache reuse, stale fallback with original timestamp, initial-provider failure without synthetic values, and invalid quotes without invented zero prices.
- Shared-shell checks pass across 89 pages; orbit/route checks and all changed JS syntax checks pass. `git diff --check` passes.
- Browser: no card is visible at the initial camera position; its material opacity is 1.00 and its x position is off-screen. During scroll, Portfolios enters from the right at opacity 1.00. Quotes and headlines render on the curved ribbons with opposite movement directions and live provider responses. M rotation and studio glitches continue.

## Persistent world-space orbit revision

The two vector overlays have been replaced with closed Three.js CylinderGeometry belts, using live-feed CanvasTextures. They sit around the upper part of the M in world coordinates. Both full circles are present continuously, with perspective, side arcs and rear arcs, rather than only a curved front edge. Their rotations advance in opposite directions independently of the page-scroll/card orbit. The existing pause control pauses them. The front and back portions participate in the scene's depth/refraction pipeline. Desktop and mobile radii differ to keep the circles within their respective viewports.

A changed feed can alter its texture dimensions. Refresh recreates GPU texture storage and disposes the previous texture, preventing a black ring after an asynchronous update. Existing quote/news refresh, source links, timestamps and stale/error handling are retained.

Browser verification of the closed-ring version: world-space-360 mode remained active before and after scrolling to the cards, quote rotation increased from 0.0139 to 0.0622 while news rotation decreased from -0.0113 to -0.0504. The final scene loaded without browser warnings/errors. Narrow-screen mode uses one quote/headline segment at a time and cycles through the retrieved feed; all entries remain available in Data & sources. No horizontal overflow was observed at 390 pixels.


## Readability and complete-orbit correction — 6 November 2026

Ribbon text is rendered at 512px texture height with smaller 144px LED glyphs (208px on phones for legibility) and tighter separators. Texture repeats are calculated from the ellipse perimeter, belt height and raster scale, preserving character proportions on the physical surface. The previous one-texture-per-circle mapping stretched short segments into unusually wide letters. Quote pages show up to six entries on desktop, four on tablet, and three on phone; headline pages show two stories on desktop/tablet and one on phone. Full items and original timestamps remain in Data & sources.

Both ellipses fit their radius to the actual camera aspect ratio, including the reported 866×930 layout. A shallow compensating tilt reduces the vertical spread between near and far arcs. They share the studio's transparent render queue and draw after the non-depth-writing backdrop, so the studio cannot paint over the rear halves. The M and page cards retain physical depth occlusion. Opposite continuous motion, pause, red/green quotes, white headlines and the 512px minimum texture height are retained. This changes website presentation only.

The ellipse itself now remains stable. Opposing texture offsets move the text around each closed surface, avoiding the major/minor-axis wobble caused by spinning an elliptical mesh. Browser checks covered 390px, the reported 866px layout, and 1440px. Both texture heights remained 512px, with no horizontal overflow and no console errors.


## Foreground and doubled-resolution correction — 6 November 2026

Both ribbons now render in a dedicated foreground pass after the studio and monogram. The pass clears depth only, retaining the studio image and normal occlusion between the ribbon surfaces, while keeping the M out of their depth and refraction capture. This deliberately prioritizes continuous legibility in front of the sculpture. It supersedes the previous physical-M-occlusion behavior.

Texture height is doubled from 512 to 1024 pixels. Fonts and spacing scale proportionately so the amount of information and character proportions stay consistent. The LED pitch remains eight source pixels, doubling vertical LED detail. Texture width is bounded by the device GPU limit rather than claiming an unsupported width. The unlit dot matrix uses a repeating tile rather than one enormous path; the larger raster otherwise exceeded the browser drawing-path capacity and produced blank bands. Reverse-face text remains readable, and opposite text movement and the shared pause control are retained.
