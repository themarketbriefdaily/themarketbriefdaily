# Felix pattern-strategy research replay

Run the frozen confirmed rules with:

    python scripts/backtest_felix_patterns.py --offline
    python scripts/plot_felix_backtest.py

The offline run uses the timestamped private Yahoo history cache under LOCALAPPDATA/MarketBriefDaily/Research/felix-backtest-20261109. Omitting --offline retrieves missing cached symbols only. This is separate from AURORA, its reserved holdout, paper books, broker state and GLM. No orders or paid AI calls.

Evaluation: 2017-01-03 through 2026-11-09, with 2016 indicator warm-up. Current curated universe: 191 US/UK equities and ETFs. All 191 included; no observed gaps longer than seven calendar days. This does not certify all expected sessions or point-in-time membership.

Primary: next-open constructive breakout plus 1.5x volume, fixed base-low stop or MA200 exit; 0.5% planned risk, 5% entry name cap, 50% entry gross cap, 0.1% cost per side. Fractional shares, long-only USD research capital. The score prioritizes simultaneous entries, not an optimized score threshold. No news/fundamental gate or production kill-switch overlay. No retuning.

Primary result: 7.25% CAGR, 0.813 Sharpe, 21.47% max drawdown, 657 closed trades, 36.83% win rate. $100,000 becomes $199,177.72 including remaining unrealized positions. It underperformed SPY and does not meet a 20% portfolio drawdown ceiling.

Critical limitations: present-day universe/survivorship bias; retrospective vendor OHLC; dividends/taxes/cash yield excluded; simplified daily stop fills and lagged FX; portfolio entry caps drift as holdings move. The initial 50% SPY / 50% cash comparator is NOT continuously rebalanced. No independent validation or deployable edge is established.

Files: REPORT.html; equity-and-drawdown.png; summary.json; trades.csv; daily-nav.csv; coverage.json; data-manifest.json; frozen-spec.json. Ten timing/sizing/stop/FX unit tests pass, and full-run trade-to-NAV reconciliation plus entry-cap/availability assertions passed.
