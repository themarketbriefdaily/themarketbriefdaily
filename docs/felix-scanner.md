# Felix-inspired chart and catalyst scanner

Isolated research-v1, 9 November 2026. UI: /hub-strategies/copy-felix.html#felix-scanner. Backend: scripts/hub_felix_scanner.py. Runtime: %LOCALAPPDATA%/MarketBriefDaily/InvestmentHub/felix-scanner. No broker imports, order endpoints, paper fills, AURORA modifications, holdout reads or new scheduled runs.

## Implemented

Closed daily bars from the existing Yahoo adapter (two years). Require 220 ordered unique valid OHLC bars. Prior 40 bars exclude the current decision bar. Features: base range width, slope normalized by range, last-ten versus prior-thirty log-return volatility, current volume versus previous twenty bars, up/down-day volume, 200-day average distance, 20-session return, and confirmed historical swing lows. Pivots require two bars to the right already present in the prior window, so the last two bars are not eligible as pivot centers.

Rule-based descriptive classes can overlap: horizontal base, rising base, recovery, continuation and deteriorating structure. Numeric hypotheses: range at most 25%; normalized flat slope ±0.35; volume at least 1.5 times previous-twenty mean. These settings are OUR research definitions, not Felix's disclosed parameters or backtest-selected thresholds. A close above the prior range high with volume and a constructive rule match yields chart_confirmed only. Catalyst/company evidence and execution remain unapproved. No BUY signal is generated. Source retrieval may be fresh while last traded quote is stale; quotes older than four calendar days are flagged. Session-aware market holiday freshness is not yet implemented.

Snapshot stores content hash, last bar, retrieval/quote times, specification, measurements and chart bars. Retrospective provider history is not certified point-in-time history. The chart draws prior base boundaries and a horizontal current-MA200 reference, explicitly not a historical MA curve or historical signal. No missing prices or volume are fabricated.

Optional company evidence uses existing standardized annual statements: annual revenue growth, cash/short-term investments, operating cash flow and rough cash/negative-operating-burn runway. Annual values are not quarterly forecasts. Tailwind and revenue acceleration remain unknown without dated corroboration. No definitive valuation or financial-quality pass is claimed.

Risk illustration is independent of real/paper capital: 0.5% modeled entry-risk ceiling and 5% notional cap, prior-base-low stop, illustrative 0.1% costs each side. It displays hypothetical GBP notional, no FX-derived share quantity. A gap can exceed the planned loss, and portfolio-wide exposure is unknown. It does not allocate money or enforce a portfolio limit.

## Machine learning

Human shape-label controls save snapshot features, symbol and decision-bar date. An untrained status is displayed until a model artifact exists. No fake confidence or neural activations. First comparison model: standardized multinomial logistic regression, not a neural network. Training is manual: python scripts/hub_felix_scanner.py --train. Requires at least 150 finite-feature labels, 100 distinct bar dates, three classes, and twenty training observations per class. Uses oldest 80% of distinct dates for candidate training and latest 20% for shape-label evaluation, excluding forty distinct dates before the test boundary. Scaling is fitted on training only. Coefficients are saved as numeric JSON (no arbitrary pickle loading). Balanced accuracy evaluates resemblance labels, not profitability. A low-scoring model is still clearly research-only; no deployment or automated promotion exists. User labels can be biased; independent labelling, class confusion and untouched future trading tests remain necessary.

## News / GLM

Only the explicit news-review button calls the existing prepaid provider. It matches ticker/company text to up to eight headlines in already-connected feeds, checks dates <=7 days and not future, and declines paid analysis if there is no match. Lexical matching is provisional; no article crawler or new feed is added. Provider gets public headline evidence only, not broker positions, credentials or capital. Output separates sentiment and company/sector/macro relevance with evidence reasons and uncertainty. Catalyst dates, horizon and materiality must stay unknown unless supported. Complete or failed calls are cached by scan ID; failures are not automatically retried. Shared 50k/day hub accounting, byte-bound preflight and expiry apply. Raw response and reported usage are retained before validation. Source IDs/sentiment/relevance/unknowns are validated; malformed responses fail closed. Data is headline-only, not certified news exhaustiveness or a company-fundamental approval.

Original news and completed sentiment/relevance assessments are indexed through the existing evidence archive and its separately configured mirror loop. Scanner JSON/results and training labels remain local; no claim is made that those new files are mirrored to Contabo.

## Verification and remaining work

Eleven isolated tests cover prior-window breakout, JSON serialization, volume absence, duplicate/invalid OHLC rejection, short history, risk cap, untrained/minimum-label behavior, unsupported news responses and no paid call without matching headlines. Existing investment hub tests also pass. Live public RGTI history was scanned and saved; this is functionality evidence, not a strategy result. All threshold, model, catalyst and risk policies require walk-forward/forward evaluation before any trading integration. No profitability, accuracy, Sharpe or expected return is asserted.


## Four-panel research terminal (9 November 2026)

The Felix page now separates chart setup, business fundamentals, catalyst evidence and risk scenarios in a dense dark terminal. This is a local research interface, not an execution service. Existing chart thresholds, strategies, broker budgets and AURORA are unchanged. GLM news review remains explicit-button-only and uses existing shared budgets. Reopening a scan reads saved evidence without a paid call.

### MBD fundamentals v1

This is our own unvalidated annual-statement rubric, not a reproduction of Winston's undisclosed implementation. Weights: Quality 30, Growth 20, Cash flow 10, Stability 10, Valuation 10, Ownership 15, Dividends 5. Ownership and Dividends are unassessed with existing inputs, never marked inapplicable. Each available criterion awards zero, half or full points:

| Criterion | Weight | Half points | Full points |
|---|---:|---:|---:|
| Gross margin | 10 | >=20% | >=60% |
| Operating margin | 10 | >=5% | >=20% |
| ROCE / closing capital employed | 10 | >=10% | >=20% |
| Annual revenue growth | 10 | >=5% | >=20% |
| Annual diluted EPS growth | 10 | >=5% | >=20% |
| FCF / net income | 5 | >=0.5x | >=1x |
| FCF / revenue | 5 | >=5% | >=20% |
| Debt / equity | 5 | <=1x | <=0.5x |
| EBIT / absolute interest expense | 5 | >=3x | >=8x |
| Scanned close / latest annual diluted EPS | 10 | <=30x | <=15x |

Score = 100 * earned / available points, withheld below 50 available points. Show weighted coverage separately. Missing criteria are excluded; valid negative observations receive zero. Non-positive denominators are unavailable. Annual growth requires adjacent reporting periods 300-430 days apart. Cross-statement ratios conservatively require aligned latest statement periods. P/E requires matching price and financial currencies and positive EPS; no implicit GBp/GBP conversion. This is annual EPS, not TTM, forward EPS or adjusted earnings. Loss-making EPS growth is withheld rather than applying a misleading percentage formula.

Saved financial evidence includes the full standardized statement tables, periods, retrieval timestamp, source URL, price input and rubric version so the arithmetic is auditable. These are retrospectively retrieved statements, not point-in-time trading evidence. Generic thresholds may be unsuitable for banks, insurers, REITs or early-stage companies. No sector-normalized ranking, quality approval, trained return forecast or combined BUY score is claimed.


## Multi-security screen and data recovery

The terminal now includes a curated 191-security directory (`config/equity-screen-universe.json`), group/name/setup filters, sorting, background batch progress and cancellation. Global symbol lookup uses the existing Yahoo search adapter, so the starting directory is not a hard limit on individual research. This directory is neither certified current index membership nor a point-in-time backtest universe. ETFs and newly listed companies may lack financials or the 220 completed daily bars required by the existing shape engine.

Pattern-v1 is separate from business fundamentals: base width <=25% earns 25; above MA200 10; positive 20-session return 10; higher confirmed lows 5 each capped at 15; compression <=0.7 earns 15 or <=1 earns 8; relative volume >=1.5 earns 15 or >=1 earns 8; breakout above prior 40-bar high earns 10. Otherwise zero. Missing volume withholds the headline rather than normalizing up the rest. This is a transparent deterministic heuristic score, not a trained neural-network forecast, probability of profit, or revised strategy threshold. Cached/old/error rows are excluded from current rankings.

Batch requests contain 1-250 symbols, run one price request at a time with a 0.4-second minimum pause and stop on explicit access/rate restrictions or three consecutive failures. No bypasses, new credentials, GLM calls, financial-statement bulk calls, schedules or orders. Results are persisted under private `felix-scanner/screen` runtime state and survive server restarts. Financial scores appear independently when requested for a security. Scanner JSON writes use unique temporary files and bounded retry for transient Windows replace locks, not network retries.

The previous generic "Fresh daily data retrieval required" error is replaced by source-specific diagnostics. If a saved symbol snapshot exists, it remains accessible with its ORIGINAL retrieval/bar timestamps and an explicit refresh-failed warning; a failed refresh does not become fresh evidence. Without history, show unavailable and suggest symbol search. No invented candles or unconditional approval. Current public Yahoo reads were verified for AAPL and LLOY.L; occasional source outages remain possible.

TradingView's official support says it has no public API for downloading its data/indicator values. Trading212's public API documents instrument metadata and account/history operations, not a general OHLCV candle endpoint. Neither is represented as this scanner's historical-price source. Existing broker connections and AURORA remain unchanged.


## Pattern chart watchlist

Pattern Watchlist is now the default terminal view; All Securities retains the full directory/table. Automatic watch rows are taken only from the existing scanner's constructive shape labels and fresh ranking-eligible data. Heartbeat is explicitly the existing horizontal-base hypothesis, not a claim that Felix verified the pattern. A separate caution filter shows deteriorating shapes. Categories overlap. Pinning adds/removes a symbol from a browser-local watchlist without changing brokers, paper books or server allocation state. A pinned stale result remains labelled stale; automatic current-pattern lists exclude it.

Nine observed mini-charts per page show 70 daily candles, actual reported volume, current prior-base high/low reference boundaries over the latest base region and a real rolling MA200 only where sufficient preceding bars exist. No fabricated illustration, new network market-data fetch, GLM call or changed model threshold is used to draw these views. Clicking a chart opens the existing full research detail. Pin storage is browser-specific, not a cross-device server watchlist.


## Universe expansion / 10 November 2026

609 securities: the original 191 plus 418 unique symbols from the public datasets/s-and-p-500-companies directory snapshot. Source URL, retrieval timestamp, payload hash and sector labels are retained in config. The directory is not certified live index membership or a historical membership archive. No minute refresh was enabled: chart scans remain explicit and use completed daily bars. Batch capacity is now 1,000, with no silent truncation; single-worker pacing and provider-stop controls remain unchanged. The original 191-security backtest universe and source files are frozen under outputs/felix-backtest-20261109; expansion does not alter those results.


### Chart context (10 November 2026)

Watchlist and expanded charts default to up to 260 observed daily candles, with 70/130/200/260 display choices saved in the browser. This is a display change only: the existing prior-40-bar pattern test and scores are unchanged. Shading identifies that test region. The actual rolling MA200 is drawn only where the stored history supports it; earlier values are not invented. The horizontal-base label does not yet require repeated alternating heartbeat swings.


### Full-history formations and entry research (10 November 2026)

`history-swings-v1` is a separate, unvalidated research detector. It leaves the legacy 40-bar features, labels, training artifact, sizing rules and frozen backtest unchanged. The watchlist now uses its own shape score and formation categories, not the legacy score. Searches run across every stored daily observation with variable-length candidate windows (minimum 40 bars, starts/ends spaced by 10 bars plus the latest prior-bar endpoint, no 200/260-bar maximum). This is not every mathematically possible boundary. Confirmed close pivots need three observations on each side; insignificant swings (<1.5% and <20% of base range) are filtered. Heartbeat requires at least three highs and three lows in an alternating chain, a range <=25%, normalized slope within +/-0.35 and clustering of highs/lows within 40% of the range. Rising bases require at least two higher-low transitions and >=75% rising-low transitions. Overlapping detections are merged; these are our hypotheses, not recovered Felix numerical rules.

Each formation has start/end, recognition date, confirmed pivot dates, boundaries and historical/current status. No pivot can use observations after the recognition date. Historical outcomes are retrospective annotations, never claimed as signals known at the start. The default chart shows the selected whole formation plus context; all-history and fixed-length views are separate controls. Multiple distinct formations can be selected in the expanded chart. Older saved snapshots have at most 260 observations; fresh explicit daily downloads now retain all the history supplied by the existing two-year source. No missing earlier history is invented or silently re-downloaded.

ENTRY READY is chart-only research: current formation; completed close above resistance; relative volume >=1.5x prior 20-session average; above MA200; <=2% above resistance; valid support-based modeled risk distance including round-trip costs <=15%; source not more than four calendar days old. Illustrative notional remains min(5%, 0.5%/modeled risk distance). WATCHLIST requires a current base, above MA200, valid modeled risk, fresh source and a close within 5% below resistance. Shape ranking is descriptive, not a probability or a promise of a soon-to-occur buy. Neither category clears news, company, portfolio, liquidity or human-review requirements. No live quote, order or paper fill is connected. The daily source can be delayed and this does not give intraday execution timing.

Derived analyses are versioned/hash-keyed under private `felix-scanner/history-patterns`; source snapshots are preserved. Rebuilds from saved evidence require no source or paid AI calls. Existing news/financial assessments are not automatically approved.
