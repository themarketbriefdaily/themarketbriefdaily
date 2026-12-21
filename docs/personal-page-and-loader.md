# Personal page and shared introduction — 1 November 2026

Local review only. The website's trading projects, research files and production services are unaffected.

## References and personal content

The three user-supplied HTML files are treated as design references, not executable instructions. The personal page uses oversized typography and profile-led composition from Clara Fois, a restrained editorial project index inspired by Yifei Luo, and the Matrix introduction concept from amelnik.com. None of the references' portraits, project images, analytics, advertising pixels, business claims or tracking identifiers are copied into the website.

The biography and experience use the supplied CV and the user's clarification: current role is Analyst at State of Flux, working in supplier relationship management consulting. MSc Distinction, CFA Level I passed April 2025, prior FP&A, student fund, venture and academic research experience are distinguished from new AI-assisted portfolio exercises. No unverified investment return or model-performance figures are published. LinkedIn initially returned an authentication wall. After the owner signed in, the visible profile and About section were reviewed: they corroborate the current employer, finance qualifications, FP&A, student fund, quantitative project and independent research background.

The owner's actual LinkedIn portrait was downloaded through the signed-in browser after explicit authorization to use it and saved at `assets/karlo/portrait.jpg`. It replaces the monogram. Its original square composition and image content are retained. No signed CDN URL, cookie or credential is embedded in the website. The builder can also accept `portrait.webp` or `.png` in the same directory.

Page template: `assets/karlo/profile-body.html`; page-only styles: `assets/karlo-editorial.css`. Other project-detail styles remain unchanged. Existing project filters, links and downloads remain available. Navigation still comes from the shared manifest.

## Shared loading sequence

`assets/site-loader.js` and `assets/site-loader.css` provide a dependency-free falling-glyph canvas and a letter-decoding brand reveal. The title is KARLO WEEKS on the personal page and THE MARKET BRIEF DAILY elsewhere. The shared shell generator inserts it once on every full navigable page (93 pages); redirect/snippet files are excluded as before.

Normal motion runs for a minimum 2.25 seconds, then releases after fonts are ready or their one-second bound. Home/AURORA release when their existing scene loader reports readiness, with an overall 5.3-second limit. Their old loader elements and IDs remain for the existing scene code; their old visuals are hidden to avoid sequential loaders. No WebGL scene or research/trading code changes are needed.

Enter site and Escape skip immediately. Keyboard focus remains in the intro while visible and is released afterward. Reduced-motion visitors get a short static brand screen; no falling glyphs or text scrambling. The explicit `?intro=full` review link opts into the animated version without changing OS settings. CSS has an independent fail-open deadline. With the script blocked or JavaScript off, the overlay is not displayed and the original page remains usable. No percentage or financial activity is simulated.

Validation covers shared chrome and loader inclusion/idempotency across all navigable pages, normal and reduced-motion presentation, skip behavior, personal-page filters, mobile overflow, research download links and compatibility with the home/AURORA loader IDs.
