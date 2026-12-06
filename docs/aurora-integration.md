# AURORA integration

The approved AURORA experience is now part of the existing static website at `/aurora/`. The former `/ai-hedge-fund.html` address redirects there. This is a local source change on branch `integrate-aurora-navigation`; it has not been published or pushed.

## Navigation

`config/site-navigation.json` is the single source for desktop, mobile and footer destinations. The current seven destinations are generated across 89 full pages: Home, Portfolios, Newsletter, Strategies, AURORA, Education and Karlo. See orbit-home.md for the subsequent homepage and information-architecture revision. AURORA keeps its dark floating masthead; the rest of the site keeps a light header. Contextual course progress, curriculum navigation and portfolio navigation remain separate.

Run `python scripts/sync_site_shell.py` after editing the manifest, then `python scripts/check_site_shell.py`.

## Preserved experience

The research, portfolios and education content remain. The homepage was subsequently replaced with the orbit design at the user’s request; the former homepage remains recoverable from Git HEAD. Only the approved AURORA scene, studio, shaders, environment maps, neural illustration and archived report were imported. No rejected home/world prototypes were imported. No trading code, services, risk state, holdout data or live feed were accessed.

The scene-controls footer is part of the interactive sculpture, not the global footer, and must remain inside the AURORA hero. Its controls are dependencies of scene initialization. The report download is the original dated PREP Markdown file; examples and the neural animation remain labelled as illustrative.

## Validation

- All 89 pages: matching desktop/mobile/footer navigation, valid internal destinations, one global shell, correct section metadata and repeat-generation stability.
- Existing main content, lesson and portfolio contextual menus compared against Git HEAD with whitespace normalization.
- AURORA modules/imports, mandatory scene controls, relative document assets and legacy redirect checked.
- JavaScript syntax checks: shared shell, existing tbp interactions, AURORA modules and glossary study-sheet export.
- Browser checks: AURORA WebGL scene loads, orientation changes, report dialog opens, report download resolves locally; no AURORA console errors observed. Existing homepage and representative research, Quant, AI Research, Education, About, course and fund pages show the shared shell.
- Compact homepage menu opens, includes all destinations, closes on Escape and restores focus. Existing homepage content has horizontal overflow at 390px, outside this navigation integration; its layout was retained.
- `git diff --check` passes.

Local preview: http://127.0.0.1:4398/ and http://127.0.0.1:4398/aurora/ . This is not a live deployment.
