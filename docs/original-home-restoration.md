# Original homepage restoration — 7 November 2026

Restored the original London-video/editorial homepage from the local Git version, after the owner rejected the experimental exchange atrium. Retained the existing Matrix-style branded introduction, shared six-destination desktop/mobile/footer navigation, global page transitions, Substack links and combined Investment Research structure. The white atrium and former dark M homepage implementations remain archived locally; neither is loaded by the active homepage.

The original London introduction film was recovered from its existing local Git blob because the OneDrive placeholder was unreadable. Video autoplay is muted, with a visible pause/play control and reduced-motion handling. No new video or third-party media was substituted.

The original straight market strip uses the already available Yahoo quote endpoint, with retrieval-time and venue-delay disclosure. Hard-coded fallback prices are no longer displayed as live observations. Feed failure retains the previous quotes with a stale message or reports unavailable without estimated prices.

Portfolio and Quant homepage links lead into the combined Investment Research collection. The old gated Quant promotional block is replaced by an AURORA entry in the original dark feature style. The separate AURORA experience is unchanged, as are the Investment Research and Karlo page sources and navigation configuration; SHA-256 preservation checks are in outputs/restored-original/preserved-pages.json.

Validated: one Matrix intro; one shared header/footer/mobile menu with manifest-matching destinations; original video and editorial sections; no exchange-scene script on the homepage; protected page hashes unchanged; JavaScript syntax; native page-transition regression suite and nine existing quote/news tests. Browser verification showed the Matrix opener, playing London film, editorial layout and populated quote strip without console errors.

Local preview only, not published. No trading services, strategy, risk, agent state or holdout data were accessed.
