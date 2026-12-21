# Vertical page navigation

The shared shell enables cross-document view transitions on all 94 full pages. The entire viewport, including the A, IR or M rendered in WebGL, slides vertically as one composition. There is no opacity crossfade. Moving forward through the primary navigation slides upward; moving back to an earlier area slides downward. Browser history remains native. Same-page anchors, orbit selection, downloads, external links and modified/new-tab clicks retain their existing behavior.

Internal navigation bypasses the long branded introduction. Direct visits and reloads keep that introduction. A one-use session marker expires after 15 seconds and must match the destination path before it can suppress the introduction; inaccessible session storage does not prevent navigation.

Reduced-motion preferences skip the transition. The owner's explicit `motion=full` preview carries through internal anchor navigation, without changing OS settings. Browsers without cross-document view-transition support use ordinary navigation. No new navigation framework, scene replacement, content fetching or third-party dependency was introduced.

Implementation references: Chrome's [cross-document view-transition guide](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document) and the [HTML pagereveal event documentation](https://developer.mozilla.org/en-US/docs/Web/API/Window/pagereveal_event).

Local verification: the navigation behavior test exercises forward/reverse routes, browser-history markers, stale arrivals, external/download/new-tab exclusions and reduced motion. Shared-shell checks verify exactly one transition script and stylesheet, before the introduction bootstrap, on every page. UI checks cover Home, Investment Research and AURORA.
