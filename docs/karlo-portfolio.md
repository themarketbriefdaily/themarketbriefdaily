# Karlo personal portfolio — 1 November 2026

## Energy-sector revision

The user selected energy after the original case was delivered. Shell now replaces Unilever in the six-project gallery and sitemap. The original Unilever files and page are retained as an unfeatured prior exercise; no prior work was deleted. Current featured downloads are `shell-energy-dcf.xlsx`, `shell-energy-valuation-note.pdf` and the unchanged Harbour workbook/memo.

Shell uses the official 2025 Form 20-F: https://www.sec.gov/Archives/edgar/data/1306965/000162828026017024/shel-20251231.htm (printed pp.42,214,244,250). Source bridges reproduce operating EBIT proxy USD 27,582m and DD&A excluding net impairments USD 22,166m. The operating DCF uses explicitly assumed EBIT USD 28bn, capex USD 23bn, working-capital outflow USD 0.5bn, 38% tax, 9% WACC, 0% terminal growth, 1% annual operating uplift, reference Brent USD 70/bbl and TTF USD 12/MMBtu. Commodity EBIT slopes of USD 250m per USD 1 Brent and USD 500m per USD 1 TTF are teaching assumptions, not measured Shell sensitivities or guidance. Terminal reinvestment/depletion, JV, leases, abandonment and equity-bridge limitations are stated prominently.

Base operating EV USD 183,916.376681m; terminal share 65.480989%. Independent EV and native sensitivity-midpoint checks pass. Lower Brent, lower TTF and higher capex reduce value; restored inputs restore the base case. Two worksheet renders and both memo pages reviewed. Exported formulas/caches reconcile, four featured downloads match originals over HTTP, and shared navigation checks pass across 93 pages. The private-equity artifacts were not regenerated. Local review only, not public deployment.

The original delivery notes below record the initial Unilever case and should not be read as the current featured-company choice.

Local website work only. No trading imports, state access, service changes or holdout reads.

## Biography and existing work

Source: user-supplied CV 2026.docx, read without modification. LinkedIn remains linked to the supplied profile; automated retrieval was blocked (HTTP 999), so it was not used to add biographical claims.

The page distinguishes professional employment, student-fund experience, academic applied research and independent research. CFA Level I is shown as passed in April 2025, not charterholder status. The J.P. Morgan applied project is academic, not employment. Unverified return, outperformance and model-accuracy figures from the CV are not published. No phone number or original CV containing private details is uploaded.

Six projects: Unilever DCF, fictional Harbour LBO, AURORA, equity–bond copula research, Exeter student investment fund and The Market Brief Daily. The first two are explicitly new AI-assisted learning exercises; the others describe existing work. Commercial experience has its own timeline.

## New project deliverables

`research-downloads/karlo/` contains two formula-based Excel models and two two-page PDF notes. These are locally served review copies, not pushed to the public website. Sources and assumptions are visible in the files and on the project pages.

Unilever: a retrospective five-year enterprise DCF using official FY2025 continuing-operations results. EUR million, value at 31 December 2025 with subsequently published results, not a point-in-time backtest or current recommendation. Revenue 50,503; reported EBIT 9,037; D&A 1,310; net capex 1,465. Forecast assumptions: 4% nominal growth, 20% EBIT margin, 25% cash tax, 10% incremental working-capital intensity, 8% WACC and 2.5% perpetual growth. Historical D&A and capex ratios are held fixed. The 20% margin is an assumed normalisation above reported profitability. EV approximately EUR 143.821bn; terminal PV 77.535% of EV. No equity-per-share bridge or market comparison. Native 5×5 WACC/growth data table, independent EV/midpoint calculation, growth perturbation and restoration checks.

Source: https://www.unilever.com/files/ir-q4-2025-full-announcement.pdf — printed pp.14,16,17,20. The release labels the statements unaudited. Company FCF is not substituted for unlevered FCFF.

Harbour: all synthetic figures, GBP million. Entry revenue 100; EBITDA 20; EV 180; fees 5.4; minimum cash 5; debt 90; sponsor equity 100.4. Revenue grows 6%; EBITDA margin reaches 22%; interest on opening debt 8%; tax 25%; capex 3% of revenue; D&A 2%; NWC 10% of incremental revenue. Exit EV/EBITDA 9×, same as entry; exit fees 2%. Debt sweep never below zero; excess cash accumulates; negative FCF flags funding shortfall. Five-year MOIC 2.291859×; gross IRR 18.04228%; exit debt 34.566619. Against an expressly illustrative 20% hurdle, base case does not qualify. Independent calculation, multiple perturbation and restoration checks. Omits covenants, revolver, refinancing, tax-loss carryforwards and interest-deduction limits.

## Rebuild

Artifact builders and calculation evidence: `outputs/karlo-portfolio/`. Workbook authoring uses the bundled artifact-tool; PDF authoring uses ReportLab, rendered through bundled Poppler. Website authoring uses `scripts/build_karlo_pages.py`, then `scripts/sync_site_shell.py`. Original vector illustrations are created by the page builder. No external photography or fictitious portrait is used.

Global navigation remains generated from `config/site-navigation.json`. The three project pages select Karlo in navigation. Only the user-authorised about-page content is exempted from the existing main-content preservation check; all other original content checks remain in place.
