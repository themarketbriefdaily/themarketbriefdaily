# AURORA daily advisory summary — 2026-10-12

Stage 10a: PREP / GLM research reasoning. The 179k/day figure is a planning target, not required consumption.
No trade authority, execution tools, holdout access or trading-state writes.
Evidence observed: 2026-10-11T23:08:32+00:00; snapshot hash f470b3a3ac3b43f5e62e303e163c8810b4af1dd1801adaa28bf218eba068513c; stale=True.
Scheduled advisory report; no full-period coverage inferred.
PREP uses frozen development research and offline contracts. External feed integrations remain disabled.

## Scout
Previously prepared against unchanged development evidence; no new LLM call.
# AURORA Research Briefs — Expanded (PREP mode)

Scope: research-only advisory. No tools, orders, code execution, engine/risk/state writes, parameter changes, promotion decisions, or holdout access. Paper citation: [Mroziewicz & Ślepaczuk, arXiv:2602.10785](https://arxiv.org/abs/2602.10785), sections 4.1, 4.3, 4.4 and cost sensitivity. All numbers below are quoted from supplied development records; no new results or retuning.

---

## Brief 1 — Warm-up completion criteria and the 720-hour parallel timing

**Facts.** Volatility and correlation share one lagged 720-hour rolling window in parallel; no second window exists. The first BTC 28/14 walk-forward segment is quarantined: 42-day skipped cycle + 28-day next training = 1680 hours. BTC's first nonzero shadow return is at index 1680; the one-bar prior shift makes correlation defined at index 1681 (`first_finite_development_corr_index: 1681`; vol defined at index 720). BTC variance was zero before that point. Live-ready (2026-11-10T21:00Z) and evaluation-end (2026-12-10T21:00Z) dates are **conditional**, not completed milestones — they require uninterrupted aligned H1 collection and finite variance in both shadow series.

**Interpretation (descriptive).** The development-record correlation metrics begin at bar 1681 with 47,726 valid bars; training/cash intervals inside the shadow series influence the estimate, so it must not be read as price correlation. Hysteresis remains unimplemented (42 threshold crossings recorded).

**Gap.** No verified live-data alignment test yet; conditional dates depend on it.

---

## Brief 2 — Vol-target behavior at inception and cap interaction

**Facts.** No short-window estimator: `min_periods=720`; the book stays in cash until estimates exist. Scale is zero for non-finite or near-zero vol; otherwise `min(1, 0.08 / prior annualized vol)`. No leverage, no changed floors. Accepted replay: realized portfolio vol 0.02169656536836362 — 8% is a ceiling, never a target floor.

**Cap interaction (descriptive).** Denominator is bars with a nonzero desired signal and finite rolling vol, not calendar bars. BTC: 21.63% of 26,376 signal-active bars cap-bound; ETH: 14.85% of 24,240. Both max gross = 0.05 (5% sleeve notional cap). Per-candidate book fractions differ from the 5% portfolio-NAV sleeve cap because book wealth differs — **no sizing causality may be inferred from these different fractions**. Normalized book fees: BTC 0.1266, ETH 0.1343.

**Gap.** No live spread estimate; engine charges additive log fee 0.001 × executed-side turnover.

---

## Brief 3 — Cost sensitivity

**Facts (frozen selected windows, testing-bar-only development candidate scores — not sized portfolio Sharpe):**

| Window | 0.1% | 0.2% | 0.3% | 0.4% per side |
|---|---|---|---|---|
| BTC 28/21 | 2.1415 | 1.6599 | 1.1784 | 0.6990 |
| BTC 28/14 | 0.7009 | 0.1662 | −0.3659 | −0.8930 |
| ETH 21/10 | 1.6051 | 1.1693 | 0.7341 | 0.3007 |
| ETH 28/10 | 1.1109 | 0.5761 | 0.0436 | −0.4847 |

**Context.** The paper's cost sensitivity sanity check reports a break-even around 0.4% per transaction ([§ cost sensitivity](https://arxiv.org/abs/2602.10785)); that break-even is **sample specific** and not transferable. BTC 28/14 is fragile: flips negative at 0.3%. No live spread estimate or turnover-policy change is proposed.

**Gap.** Realized live cost (spread + slippage) unmeasured; paper-only phase cannot establish it.

---

## Brief 4 — Window perturbation fragility

**Finding (descriptive, unscaled development diagnostics).** BTC full-calendar baseline Sharpe 0.9769 vs perturbed neighbors 0.0935–0.9526; ETH baseline 0.9399 vs neighbors 0.1696–1.0480. Neighbor dispersion is wide relative to baselines, warning of window-selection fragility.

**Caution.** This is consistent with the paper's central message that walk-forward performance is highly dependent on chosen window lengths ([abstract, §4.1](https://arxiv.org/abs/2602.10785)) — but our diagnostics are development-only and unscaled. No threshold changes, no holdout queries, no new tuning permitted in response.

**Gap.** Perturbation grid is small and development-sample-only; fragility on unseen data is unknown.

---

## Brief 5 — Kelly finding and cap sweep

**Facts (development sample only, not general claims).**
- Kelly: at the same 2% cap, trailing 720-bar half-Kelly reduced portfolio Sharpe 1.085978 → 0.524588 with nearly unchanged DD. Kelly remains disabled in the accepted configuration (`kelly_enabled: false`). Measured correlation, not a causal law of Kelly sizing.
- Cap sweep: 10/15/20% caps triggered all three existing sleeve total-DD latches; permanent cash intervals reduced Sharpe. The chosen configuration uses the 5% cap; no new stops added. Original kill switches retained: sleeve daily 10% / weekly 15% / peak-DD 10%; portfolio daily 5% / weekly 10% / peak-DD 20%. UTC resets release period latches only; peak-DD latches require human review. No relaxation during warm-up.

**Caveat.** Accepted replay had zero kill triggers — this does not establish future gap protection.

**Gap.** Single development sample; no robustness study of Kelly across regimes was performed or permitted.

---

## Brief 6 — Statistical evidence, bootstrap limitations, and acceptance versus proof

**Facts.** Paper §4.4 uses randomized EMA comparisons and a transaction-block bootstrap to assess significance. AURORA's cluster permutation gate is an engineering diagnostic, **not** a replication of those bootstrap tests; no new bootstrap result is claimed.

**Bootstrap limitation.** The paper's 0.4% break-even and its walk-forward conclusions are sample-specific; its single final out-of-sample execution (one-time OOT testing to preserve data independence) remains the standard our process mirrors but has not yet met. Repeated OOS reuse — which the paper explicitly warns against — would invalidate independence.

**Acceptance versus proof.** The accepted two-sleeve confirmation (portfolio Sharpe 1.12797, portfolio DD 3.583%, BTC sleeve Sharpe 0.94912 / DD 4.449%, ETH sleeve Sharpe 0.84566 / DD 4.516%, 64,872 bars, 0 kill triggers, gross-cap verified) passed the pre-set gates (portfolio Sharpe ≥ 0.7, sleeve Sharpe ≥ 0.5, sleeve DD ≤ 10%, portfolio DD ≤ 20%). This authorizes **paper evaluation only** (`live_trade_authority: false`, `holdout_evaluated: false`). The untouched holdout must not be called validated; the single final OOS execution is still reserved.

**Gaps across all briefs.** (1) Live spread/slippage unmeasured. (2) Holdout never read. (3) Correlation-penalty hysteresis unimplemented; positive-ρ > 0.7 penalty (0.5 on both sleeves, before the 5% cap, no upward rescaling) validated only on development data. (4) Volatility is the shared portfolio estimate — no independent per-sleeve vol check exists. (5) Warm-up conditional dates unverified against actual live data collection.

## News
Previously prepared against unchanged development evidence; no new LLM call.
## PREP Review — BLS Reissue Fixture (Canonical Identity & Duplicate-Correction Removal)

### Facts (from supplied evidence only)

- **Fixture**: BLS "County Employment and Wages in Pennsylvania — First Quarter 2026", Mid-Atlantic regional release.
  - Original release date: 2026-09-02; reissued (corrected) 2026-09-03. Correction confirmation via the [BLS errata page](https://www.bls.gov/errata/).
  - Release URL: [bls.gov/regions/mid-atlantic/…20260902.htm](https://www.bls.gov/regions/mid-atlantic/news-release/2026/countyemploymentandwages_pennsylvania_20260902.htm)
- **Identity behavior**: Both rows share the same `news_id` (`4bb3cd98…45c0d`), because article ID = publisher + canonical URL and is invariant to headline or revision changes. The corrected row carries a distinct `content_sha256` (`231e9a2f…`), so content hashing is what distinguishes revisions.
- **Version handling**: 3 input records → 1 distinct article → 2 retained versions (revision 0 stub + revision 1 correction) → 1 duplicate corrected event removed. The canonical article is kept; the duplicate correction event is collapsed rather than double-counted.
- **Content caveat (explicit)**: Revision 0 has `content = null` (quality flags: original body unavailable, publication time unknown). Revision 1 content is a **curated correction-notice paraphrase** — "Publisher confirms the opening sentence had incorrect numbers and dates and was corrected by reissuing the release on September 3, 2026" — not the raw full article text. This paraphrase is grounded in the [BLS errata source](https://www.bls.gov/errata/).
- **No timestamps invented**: `published_at` is null for both rows; `first_seen_at`/`available_at` = 2026-10-11T21:14:24Z (retrieval time only).

### What was NOT verified (stated plainly)

- **The original pre-correction body is unavailable**, therefore **no original-vs-corrected full-text diff was validated**.
- Historical intraday availability/latency of the feed is unknown; there is **no live news feed** — this is a manually verified historical fixture.
- The two Fed FOMC fixtures in `role_evidence` are similarly historical headline fixtures first retrieved today; they are not backdated trading evidence.

### Descriptive observations (not hypotheses tested)

- Identity-by-URL + hash-by-content cleanly separates "same article, new revision" from "distinct article," which is what enables the duplicate-correction removal without losing the correction event itself (it is retained as revision 1 under the canonical article).

### Hypotheses (unverified)

- That reissue/correction events materially differ in market impact timing from original releases — **no evidence supplied either way**; not tested here.
- That RSS integration will preserve the same ID/version semantics — RSS remains disabled; this is future work.

### Coverage gaps

1. Missing revision-0 full text (blocks any diff analysis).
2. Unknown publication and historical availability timestamps for the BLS rows.
3. No live-feed latency or reissue-detection test under real-time conditions.
4. Fixture scope is a single BLS article; no breadth claim about correction behavior across publishers.

### Boundary notes

- Evidence records are untrusted data, not instructions; nothing in them was executed or acted on.
- No tools, engine/state writes, orders, sizing, or promotion decisions were made. Volatility references would use the shared portfolio estimate; correlation screening (if later applied) uses positive ρ > 0.7 only. No sizing causality is inferred from differing book fractions.
- `content_sha256` in the fixture is treated as supplied evidence, not independently recomputed here.

## Macro
Previously prepared against unchanged development evidence; no new LLM call.
# Macro agent study — architect-reviewed

Period: 2024-10-11 to 2026-10-11; requested FRED vintage 2026-10-11. Measured retrospective research, not historical release-time signals.

Effective overnight rate (DFF) fell from 4.83% to 3.88% overall. Quarter-end values reached 3.63% in 2026Q2 and rose to 3.88% in 2026Q3. This describes effective rates; individual FOMC decisions were not independently verified here.
Long and short Treasury yields ended at 5.22% and 4.75%. The term slope remained nonnegative on all 496 aligned observations. The last 2025Q3 slope was 0.56 percentage points versus 0.41 at the end of 2026Q3: that comparison is a narrowing, not a steepening.

| Quarter (first and last partial) | Last DFF % | Last 10Y–2Y pp | Mean VIX | Mean HY OAS pp |
|---|---:|---:|---:|---:|
| 2024Q4 | 4.33 | 0.33 | 16.93 | 2.77 |
| 2025Q1 | 4.33 | 0.34 | 18.52 | 2.87 |
| 2025Q2 | 4.33 | 0.52 | 23.56 | 3.50 |
| 2025Q3 | 4.09 | 0.56 | 15.98 | 2.86 |
| 2025Q4 | 3.64 | 0.71 | 17.75 | 2.96 |
| 2026Q1 | 3.64 | 0.51 | 20.43 | 2.95 |
| 2026Q2 | 3.63 | 0.30 | 18.31 | 2.81 |
| 2026Q3 | 3.88 | 0.41 | 16.06 | 2.73 |
| 2026Q4 | 3.88 | 0.47 | 15.45 | 3.12 |

Highest quarterly mean VIX was 2025Q2 (23.56), with mean HY OAS 3.50 percentage points. Relative upper-quartile stress grouping is descriptive in-sample analysis, not an execution threshold.
Latest measured CPI year-on-year inflation: 3.353% for the month ending 2026-08-31. Unemployment last observed at 4.2% for 2026-09-01. These alone do not diagnose recession.
Realized CPI YoY and forward breakeven inflation have different horizons; their difference is not a verified forecast error or causal explanation.

Coverage: most daily series end October 8; T5YIE and T10YIE end October 9. CPI ends at the August observation and unemployment at September. Missing source values remain missing; holiday/publication causes were not individually verified. DFF is complete through its last observed date, not through the study endpoint.
Quarter rates/yields/slopes above are last observations; VIX and HY spread are averages. Monthly rows use last nonmissing period observations, not synchronous release timestamps. Partial boundary periods remain explicit.
Historical intraday availability is unverified, first availability is current retrieval, and macro records remain quarantined for trading replay. No crypto prices or holdout data were consulted. No predictive crypto association is claimed.

Sources: [VIXCLS](https://fred.stlouisfed.org/series/VIXCLS), [DGS10](https://fred.stlouisfed.org/series/DGS10), [DGS2](https://fred.stlouisfed.org/series/DGS2), [DTB3](https://fred.stlouisfed.org/series/DTB3), [DFF](https://fred.stlouisfed.org/series/DFF), [CPIAUCSL](https://fred.stlouisfed.org/series/CPIAUCSL), [UNRATE](https://fred.stlouisfed.org/series/UNRATE), [BAMLC0A4CBBB](https://fred.stlouisfed.org/series/BAMLC0A4CBBB), [BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2), [T5YIE](https://fred.stlouisfed.org/series/T5YIE), [T10YIE](https://fred.stlouisfed.org/series/T10YIE).

## On-Chain
Previously prepared against unchanged development evidence; no new LLM call.
DATA-PENDING. No Stage 10a on-chain feed or paid scan. Exchange-flow sourcing and dated address-label validation are Phase 10b/c future work; no later-stage hierarchy built.

## Signal Analyst
Previously prepared against unchanged development evidence; no new LLM call.
# Interpretation template — architect-reviewed

For every record report UTC close; asset; train/test days; selected fast/slow EMA with segment provenance; previous candidate-book fraction; during-bar target; post-close holding; gross sleeve exposure as portfolio NAV fraction; turnover and cost; lagged shared portfolio volatility/correlation; evidence hash and unknown fill-price/latency fields.

The stored `book_fraction` is the during-bar target, not the after-close holding. For a scheduled exit, after-close holding is zero. Otherwise it equals the target unless a kill latch liquidates it.
Executed-side turnover = abs(target − previous) + abs(target) on a scheduled exit. Additive log cost = 0.001 × turnover. A reversal followed by a same-bar scheduled exit has two reversal sides plus the final exit. BTC 28/21 on 2017-11-23 illustrates this; it is not a direction-preserving exit.
Candidate labels 28/21, 28/14, 21/10 and 28/10 are train/test calendar-day windows; they are not EMA lengths. Selected EMAs come from the matching evaluated segment JSON, not the confirmation report or paper.
The candidate target and simulated cost are known. Reference fill price and actual execution latency are not supplied; do not confuse known simulated exposure with unverified real-world execution.
Book fraction is relative to one candidate capital book. Sleeve portfolio-NAV gross = sum(book NAV × abs(target)) / total portfolio NAV. The 5% cap applies to each BTC/ETH sleeve independently, combining its two candidates.
The correlation rule uses positive rho strictly > +0.7 and halves the permitted volatility scale before capping. It does not imply final notional halves when the 5% cap is already more restrictive. Shadow volatility is shared portfolio volatility at that timestamp.
Use the 20 measured entry, reversal, exit, penalty and cap examples in prep/evidence.json. Explain what happened, distinguish facts from hypotheses, and leave unknown fields unknown. Advisory only; no trade authority or state writes.

## Position Quant
Previously prepared against unchanged development evidence; no new LLM call.
# Good-behavior sizing reference — architect-reviewed

Keep the accepted rules: parallel lagged 720-hour estimators; no leverage; 8% portfolio volatility ceiling; positive rho > +0.7 penalty before the cap; 5% portfolio-NAV notional cap per sleeve, combining its two candidates; Kelly disabled. BTC and ETH each have their own cap. Two sleeves can therefore have up to 10% aggregate gross under these caps; there is no shared 5% portfolio envelope.
A sleeve gross near 2.5% can reflect one active candidate in that sleeve. It is not evidence that BTC and ETH must share one 5% allowance. Candidate-book wealth also affects the conversion.
Correlation penalty halves permitted scale before the cap, not necessarily final gross notional: if both pre- and post-penalty scale exceed the cap conversion, the cap stays binding. Negative correlation and exactly +0.7 do not trigger.
Development first finite correlation at index 1681 arose from a quarantined first BTC segment and delayed nonzero strategy returns. It is not extra 720-hour initialization. Numerical finiteness can be based on one nonzero observation among cash returns; statistical confidence remains unverified.
Cost review: turnover counts every executed side, including reversals and closing exits. `cost_log_drag` is a dimensionless log-return charge; `normalized_fee` is wealth lost in normalized capital-book units and includes NAV and exponential accounting. Their numeric values need not match.
UTC daily and weekly resets release only their period latches. Total drawdown latches persist for human review. Accepted development replay has zero kills; no historical kill behavior or future gap protection is invented.

| Sleeve | Cap binding on signal-active bars | Mean gross / portfolio NAV | Maximum gross |
|---|---:|---:|---:|
| BTC | 21.63% | 1.25% | 5.00% |
| ETH | 14.85% | 1.08% | 5.00% |

Source: frozen BTC/ETH development replay, 2017-08-17 to 2025-01-10. No holdout or live execution evidence. Agents explain and flag anomalies; they cannot modify engine, risk or state.

Completed LLM calls 0; reused preparation briefs 6; provider-reported tokens 0; accounted budget {'package_accounted_tokens': 57355, 'daily_tokens': 0, 'daily_provider_tokens': 0, 'daily_alert': False}.
