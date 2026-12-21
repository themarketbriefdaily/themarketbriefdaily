# Exchange atrium homepage

Homepage-only local implementation of the three approved day / evening / night concepts. Other pages, shared navigation configuration, trading services, agent schedules and holdout data are unchanged. The previous homepage is retained in `outputs/home-before-exchange-20261106/index.html` with its existing scene modules.

## Visual construction

- The London atrium backdrops were generated from the approved daytime image, with the sculpture, platforms and interface removed. Evening and night versions retain the same architectural composition. These are illustrative architectural images, not a live camera or weather feed. Original reference concepts are retained under `outputs/exchange-home/`.
- The monogram uses a traditional serif M outline: two vertical stems and diagonals meeting at the baseline. It is extruded with separate physical glass faces and chrome bevels; no A geometry or improvised two-leg substitute is used. A complete unassisted rotation takes about 140 seconds.
- Page cards are actual 3D image surfaces with hollow metallic bezels and readable reverse faces. Document scroll controls the orbit; elapsed time does not rotate cards. Card click destinations and keyboard-accessible navigation remain normal site links. Initial arrangement highlights Investment Research, Newsletter and AURORA; Education and Karlo occupy the rear orbit.
- Top bands are stationary closed 3D ellipses, with opposing texture movement. The outer LED surfaces use 1024px source height, saturated red/green quotes and white headlines. The interior of each band is unlit metal to avoid duplicate reversed text competing with the front. Chrome rails belong to the fixed physical bands.
- Real scene objects use a planar reflected render on the floor and a locally prepared environment map for metal/glass highlights. The backdrop's architectural and skyline reflections are baked into the illustration. This is not full real-time ray tracing, and the panorama does not provide free camera movement.

## Time and data

London solar altitude is approximated from UTC, latitude 51.5074 and longitude -0.1278, using the NOAA fractional-year declination/equation-of-time method. Day, sunset/sunrise and night backdrops are blended progressively; metal edges, card rims and scene lighting warm after sunset. Time labels use Europe/London, including GMT/BST. No location permission, new API, weather or sensor is involved. Preview URLs accept `?lighting=day`, `?lighting=evening` or `?lighting=night`; the normal homepage uses the current date/time. Previews are explicitly labelled.

Existing read-only Yahoo quote and financial-news endpoints, caching, availability labels and Data & sources disclosures are reused. News includes CNBC / MarketWatch / Investing.com, with per-source failures kept visible. Live quote/news refresh does not imply exchange-level real-time data, and a missing feed does not create synthetic quotes. No model or trading connection is involved.

## Accessibility and performance

Reduced-motion preference suppresses ambient M/ticker motion unless the owner uses `motion=full`. Pause stops ambient movement; scrolling still changes cards. Hidden tabs suspend scene rendering and refresh on return. Navigation, mobile menu, sources and static fallback remain accessible without canvas interaction. Reflection resolution and device-pixel ratio are capped. The existing global branded introduction and page transitions are retained.

## Reference sources

- Solar method: https://gml.noaa.gov/grad/solcalc/solareqns.PDF
- Three.js physical materials: https://threejs.org/docs/#api/en/materials/MeshPhysicalMaterial
- Same-version MIT planar reflector: https://github.com/mrdoob/three.js/blob/r185/examples/jsm/objects/Reflector.js (vendored with attribution in its source; shared Three.js licence remains in aurora/vendor).
- Generated image assets were produced with the built-in image tool, using the approved mockup as input. Prompt: preserve the atrium camera, skyline positions, architectural lines and polished white floor; remove all text, logos, M, cards, tickers and platforms. Create identical-layout daylight, golden-hour and night lighting variants, with lit London windows and restrained warm architectural lights at night. Newspaper prompt: close-up editorial financial newspaper on a pale silver London office desk, large Markets heading, monochrome paper and fine columns, natural light, no real newspaper masthead.

## Checks

`node scripts/check_exchange_home.cjs` covers seasonal solar altitude, GMT/BST labels, midnight, dawn, continuous lighting weights, review overrides, five destinations, fallback, assets and all new module syntax. Browser checks and reference comparisons are recorded in the completion report/screenshots under `outputs/exchange-home/`.


## Desktop reference review

Compared the running homepage at 1440×900 against the approved 1586×992 daytime composition (same aspect ratio). Adjusted the serif M's height/width independently, lifted its base and the cards, aligned the projected front card with the M, widened the front card, and reduced the orbit radius so all front cards stay inside the screen and clear of the copy. Matched the lighter header and left-column hierarchy. Hollow bezels prevent the reverse faces being obscured. Matched background features remain visible through the physical glass. Chrome uses additional local architectural reflection panels.

Runtime checks observed the cards changing orbit angle from 0 to 2.4895 radians when scrolling, while paused M and ticker offsets remained unchanged. The displayed selected page changed appropriately. Sunrise/sunset, night warmth and daytime overrides were inspected separately. Desktop remains the owner's priority; a basic narrow layout exists, with further phone visual polish explicitly deferred.

Nine existing feed tests pass, along with navigation-journey regression checks, shared link-destination checks, previous homepage route/artwork checks adapted to the new control attributes, and new solar/environment checks. No full-site generation script was run, preserving the other pages.

Final desktop daytime refinements: reduced M height while retaining width and top alignment, lifted the plinth, corrected projected card-centre placement, widened the central artwork, normalized side-card tilt to a continuous periodic function, and increased separation of the fixed hoops. Left-column copy and the lighter header were matched against the approved daytime reference. The primary research button opens Investment Research directly; the bottom scroll control starts browsing the first card.
