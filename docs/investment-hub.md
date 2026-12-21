# Investment Hub

Local page: `http://127.0.0.1:4399/investment-hub.html`.

Run from the website checkout with `python scripts/serve_investment_hub.py --port 4399`. This serves the existing website and its public market feeds plus the hub. It binds to loopback only. It is not a publicly deployed, authenticated investment platform. Do not expose this local server through a tunnel or bind it publicly: it can read private broker accounts and initiate paid research.

## Workspace

- Real Yahoo Finance prices and completed daily bars; no synthetic fallback prices. Watchlist supports 12 instruments. Candles/area chart, crosshair, zoom/pan, time-range controls, volume and 50/200-session averages use vendored TradingView Lightweight Charts 5.1.0. Attribution and license are retained.
- Quotes refresh every minute while visible. Financial RSS feeds refresh every three minutes. Exchange delays, retrieval dates, outside-session quotes and feed failures are disclosed. A current quote is different from a completed daily candle. Historical retrievals are not certified point-in-time vintages.
- Manual holdings live in browser local storage. CSV import/export uses `symbol,quantity,average_cost_gbp,account`; imported holdings are appended. Average cost is explicitly GBP per unit. GBp/GBX quotes are divided by 100. USD uses GBPUSD=X; unsupported/missing currency conversions remain unpriced. Portfolio totals disclose partial coverage. No invented portfolio return history is displayed.
- Explicit sample mode uses illustrative quantities and costs with available quotes. Sample records are not added to actual holdings or exported as actual holdings.
- Price thresholds and headline keywords are checked only while the page is open. Price alerts require a non-stale quote at most 30 minutes old. News alerts require a matching headline published after alert creation and within 24 hours. Alerts fire once; no email, Telegram, background process or overnight notifications were enabled.

## Broker connections

Trading212 uses only GET `/equity/account/summary` and `/equity/positions` against the approved live/demo API host. The request helper rejects all other endpoint paths. Supplied credentials were stored with Windows-user DPAPI encryption outside the repository, at `%LOCALAPPDATA%/MarketBriefDaily/InvestmentHub/credentials.dpapi`. They are never included in model prompts, browser assets, account responses or logs. Do not paste replacement secrets into chat. The local `scripts/hub_credentials.py` hidden-input utility can replace this protected credential record.

Separate account configurations can also be supplied through environment variables or an operator-selected local file via `HUB_BROKER_ENV_FILE`: `T212_ISA_API_KEY` / `T212_ISA_API_SECRET`, `T212_INVEST_API_KEY` / `T212_INVEST_API_SECRET`, or `TRADING212_API_KEY` / `TRADING212_API_SECRET`. Account type is not inferred from possession of a key. Use account/portfolio read scopes; the hub does not change the key's broker permissions.

MT5 is read through an isolated worker in the existing Phase 1 Python environment. It checks that terminal64.exe is already running before attaching to its existing session. Calls are limited to initialize, account_info, terminal_info, positions_get and shutdown of that worker's bridge connection. There is no login, order, symbol selection or terminal-setting call. It does not launch a closed terminal. Account identifiers are masked in the response. Quantities remain lots, and account NAV is never confused with CFD notional. `HUB_MT5_PYTHON` can select the installed SDK environment.

Broker snapshots are explicitly requested, cached in memory for 60 seconds and not written into the website. The connected-real-account view excludes demo accounts. Manual holdings are not added to broker NAV, preventing accidental double counting. Native broker tickers remain native; Yahoo mappings are not guessed. Broker export preserves native units and account currency. Account snapshots must be refreshed after reloading the page; balances are not persisted in browser storage.

## On-demand GLM research

The separate hub pipeline uses the existing approved Z.AI provider abstraction with `glm-5.3-flash`, without changing or running the production AURORA crew:

1. News & evidence: source date, relevance, positive/negative evidence.
2. Macro assessment: economic transmission and missing context.
3. Investment analyst: thesis, valuation evidence and downside.
4. Investment review: challenge, catalysts, monitoring and advisory stance.

Workers receive bounded public evidence and summaries from earlier workers, no broker holdings or account values. They have no tools or trade authority. Source content and earlier worker output are treated as untrusted data. The final structured response must reference supplied source IDs; this validates the reference set, not the truth of every model claim. The review remains subject to human checking.

The current verified company evidence pack covers Lloyds, reviewed 8 November 2026, and a dated UK macro note. Other assets can be reviewed for available price/news context but cannot receive a supported long-term recommendation without reviewed financial evidence: their advisory stance is forced to `insufficient_evidence`. The connected RSS inputs are headlines and publisher links, not full articles. No generic whole-web crawler, continuously refreshed filings/consensus feed or global macro database is claimed.

Calls occur only on explicit request. Completed equivalent symbol/horizon reviews are reused for six hours; saved reports reload without new calls. Request IDs prevent duplicate submissions, and only one review runs per local server process. Four completed stages and sources can be inspected/downloaded. Errors stop the remaining calls; no automatic provider retries are made.

The hub imports the existing provider's credential reader and token-reservation implementation into a separate module instance. Its ledger and per-call exports live under `%LOCALAPPDATA%/MarketBriefDaily/InvestmentHub/`. The extra hub ceiling is 50,000 accounted tokens per UTC day; unresolved transport reservations remain reserved. The hub enforces the configured prepaid expiry, 11 January 2027 19:58:48 UTC. Counters cover the hub only, not the total usage of other API clients or the VPS crew. Existing production ledgers, limits and configuration are not reset or edited. Run only one hub server against this runtime directory.

## Verification, 8 November 2026

- First live Lloyds chain: all four stages completed; 15,968 provider-reported tokens; zero unresolved reservations. Final advisory stance: cautious. A repeat equivalent request reused the report with zero additional tokens.
- Trading212 account/positions read succeeded, returning five positions. MT5 read succeeded, identifying a demo account and zero open positions. Account values, identities and source holdings are intentionally omitted from this document.
- UI checks: broker overview excludes demo NAV; manual LLOY.L test correctly valued 1 share at 95.88p as GBP 0.9588. The temporary manual record was removed. A fresh-BTC threshold alert fired once and was removed. Asset/range/chart-style switching, financial news and saved report restoration were checked; no browser console warnings/errors observed.
- Thirteen Python integrity/isolation tests, frontend accounting/CSV/alert tests and nine existing feed tests passed. Shared navigation checks pass on 95 pages. Protected AURORA visual scripts, Matrix opener and transition code hashes match their pre-change state.
- Cross-origin or missing-header paid/broker requests are rejected. Private source/environment paths return 404. A scan of new website assets, hub scripts and preview logs found no broker credential values.

The production collector, strategy, risk layer, production agent configuration, schedules and holdout were not modified. Only website navigation was synchronized across the existing pages. This work was not committed, pushed or published.


## Chart-first redesign, 8 November 2026

The light terminal layout now puts the chart and watchlist in one viewport. Holdings and broker snapshots open in a collapsible bottom dock; AI, news, alerts, analysts and financial statements use the right sidebar. Search accepts company names or tickers via the Yahoo directory, with exchange-labelled results. Coverage is provider-dependent, not every worldwide stock.

Indicators: volume, SMA 50/200, EMA 20, Bollinger 20/2 population standard deviation, Wilder RSI 14, MACD 12/26/9. RSI/MACD use separate resizable panes. Calculations use completed daily bars. No drawing tools, intraday selection or TradingView paid-platform functionality is claimed.

New read-only routes: /api/hub/search, /api/hub/analysts, /api/hub/statements and /api/hub/statements/download. These use installed yfinance 1.4.1. Analyst data includes consensus targets and dated rating changes, with TradingView forecasts and Yahoo analysis links; full broker-report text is not supplied. Statements offer annual/quarterly income, balance sheet and cash flow CSVs, plus a ZIP containing provenance and unit metadata. Original regulator/company filing links appear when available. Provider-standardized data is not certified audited or point-in-time data. Missing figures remain null.

Non-curated symbols can now supply standardized financial extracts to the explicit GLM review. These do not become reviewed company filings; the existing insufficient-evidence gate remains. No new paid research was run for this redesign.

Verified: Microsoft company-name search, Bollinger and RSI studies, real analyst targets/rating changes, statements with 185 reported rows across tables, and a browser-downloaded statement ZIP. Existing 13 backend tests and accounting checks passed; additional null handling, CSV formula safety, ZIP, indicator calculations and 95-page navigation checks passed. Browser console had no warnings/errors. AURORA visual scripts and shared introduction/transition hashes remain unchanged. Preview remains local-only.


## Analyst inputs and private Contabo archive, 8 November 2026

All four on-demand hub workers now receive ANALYSTS when the selected ticker has available Yahoo analyst coverage: consensus counts, target dispersion and dated broker rating changes. They must distinguish these aggregates from full broker reports, address date/currency gaps and conflicting evidence, and cite the source. Unavailable coverage is explicit. Saved older reviews are labelled; the v2 cache will not reuse an earlier review as though it incorporated the new inputs. The original reviewed-financials gate, token budget, expiry and no-trade authority remain unchanged.

Local evidence.sqlite lives under the private InvestmentHub runtime directory. Tables: documents, immutable versions, ticker_tags, sentiment_labels, runs, run_versions, run_sources and meta. URLs are canonicalized; content changes produce separate versions, repeated content is deduplicated. Publication and first retrieval times remain separate. Historical imported reports are archived now; their original source dates are not treated as historical retrieval availability. News contains headlines/links and publisher metadata, not full article bodies. Paywalled analyst text is not fetched.

Ticker tags distinguish headline/name matches, cashtags, research context and model-assessed relevance. The headline_rule_v1 sentiment is transparent keyword triage and can be wrong; ambiguous headlines are unclassified. New model reviews can additionally provide source-specific GLM sentiment/relevance labels with provenance, rationale, stage and assessment time. These are interpretations, not facts or trading signals. Unrelated news is not assigned to the requested company merely because it was included as macro context.

Contabo receives a consistent SQLite backup via existing verified SSH identity. Remote directory: /home/aurora/.local/share/marketbrief-hub-archive (0700), evidence.sqlite (0600). SHA-256 and SQLite integrity are checked before atomic replacement; origin/revision checks reject a different writer or an older snapshot. Local records remain the authoritative writer. Failed transfers retain local data and retry every 60 seconds while the local hub server runs. Unchanged revisions are not re-uploaded. This is a private file mirror, not a public API, independent VPS crawler or modification to AURORA production. No broker accounts, credentials, holdout prices or trading state are copied.

The Archive sidebar filters by selected ticker/all, sentiment and UTC retrieval date. GET /api/hub/evidence exposes up to 100 records on the loopback-only preview. Existing completed review and connected RSS items were backfilled; initial verified remote counts were 23 source URLs, 31 versions and one completed review. No historical AI sentiment was fabricated for old reports. Eight archive tests plus 13 existing hub tests passed, including all four worker prompts receiving analyst inputs using a fake provider. A live Microsoft public-evidence retrieval included PRICE, FINANCIALS, ANALYSTS and NEWS1–8; no paid model call was used for this verification.


## One-minute charts, dark mode and portfolio view, 8 November 2026

Candle interval selector supports 1m, 5m, 15m, 30m, 1h and 1d. Intraday bars use UTC timestamps and are excluded until their interval has fully elapsed. There is no forward-fill. Intraday series are separate from daily quote/portfolio caches, and request sequence guards prevent a late reply overwriting a different selected interval. One-minute retrieval requests five recent days; other intraday requests one month, daily two years. Provider gaps and limited history remain visible. Quotes may be delayed; this is not an execution feed.

The light/dark preference persists in this browser and is applied to the chart canvas, forms, account panels and research sidebar. My portfolio opens a dedicated allocation view with a holdings donut, instrument names, share/lot quantities, native-unit prices, GBP position values, weights and open-position unrealised returns. Broker real accounts and manual records remain separate; demo accounts, cash and unpriced positions are excluded from the holdings pie. Return = aggregate unrealised P&L / current position cost, only when all required data is finite and priced. This is not a cash-flow-adjusted all-time return; historical total return, drawdown, correlation and VaR are unavailable without corresponding histories.

Read accounts starts an opt-out five-minute broker refresh while the page is visible. Risk flags recalculate on each refresh: a disclosed 35% priced-holdings concentration review threshold, leveraged/inverse-name warnings and incomplete valuation/notional coverage. These are advisory review flags, not stop orders or enforced portfolio caps. No production AURORA limits are changed.

User preference: portfolio AI reviews only on click. No daily AI schedule, autonomous paid polling, rebalance or order path is enabled. The explicit Portfolio AI review sends only instrument names, native symbols and normalized weights to the existing GLM provider. No quantities, account identifiers, balances or credentials are included. The review uses bounded publisher headlines and requires evidence-linked structured output; it cannot invent VaR/correlation or claim priced-holdings weights equal NAV exposure. It shares the existing 50,000-token daily hub ledger and expiry controls. Equivalent completed reviews are cached for a UTC day. Private portfolio review files are stored separately under the local runtime portfolio-jobs directory and are not mirrored into the public-evidence archive.

Verification: live MSFT and BTC 1m retrievals returned completed timestamped bars. Current Trading212 holdings displayed in the pie and table; the MT5 demo was excluded. Four new interval/portfolio privacy-validation tests, the 13 existing hub tests, eight archive tests, frontend accounting checks and 95-page navigation checks passed. The first live portfolio AI verification failed to complete a validated report; provider-reported usage remained in the shared token ledger. Response handling now saves reported usage and private provider text before validation, retains sanitized failure types, and never retries automatically.

The corrected live portfolio review completed successfully with 1,759 provider-reported tokens. Its leverage discussion is an interpretation of product names and priced-holdings weights, not measured beta or full-NAV exposure. Future prompts and the UI explicitly preserve that distinction. No automatic AI schedule was enabled.
