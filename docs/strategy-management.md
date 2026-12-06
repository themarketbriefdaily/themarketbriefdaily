# Private strategy management

Five cards: Trading212 VP-MACD, Felix Prehn, Financial Education, options paper research, and AURORA. Each has an explicit GBP allocation field. Changing an allocation never transfers funds or submits a broker order. AURORA allocations are planning metadata only and do not alter production risk.

## Existing Trading212
On 8 November 2026 at 22:47 UTC, the read-only account API returned total value £1,090.99 and available cash £552.05. The fixed deployment budget was set to £1,090.99, replacing the earlier £1,000 proposal. Additional deposits do not automatically increase this budget. The supplied desktop runner has a pre-buy capital guard. Market gains can lift holdings above this entry ceiling; saving a lower budget does not force sales. No active runner or task controlling this account has been verified; no live runner was executed. Unknown exposure blocks buys. An uncapped market-order fallback is blocked.

## Paper books
The two creator books and options book start at £0 virtual capital until the user assigns amounts. Capital cannot be reset after fills or open positions; a future capital-flow feature is required instead. Records are private in the InvestmentHub runtime, not public website assets.

Creator research checks official channel RSS feeds, retrieves available public captions and retains source versions, timestamps, hashes and bounded exact evidence. Auto captions can be wrong. An extracted past purchase is not proof of a current instruction. The Felix heartbeat proxy is an experimental range-breakout interpretation, not an exact replication or validated edge. Paper entries require independent financial evidence and gates; unsupported recommendations remain HOLD. Isolated long-only paper books: 5% maximum per name, 50% gross, 0.5% modeled entry risk, 10% drawdown latch, 2% daily-loss gate, 0.1% illustrative costs per side. Queued proposals fill only at a subsequent completed H1 bar's open, with prior available FX. Gapping stops can exceed planned losses. Daily checks are not continuous risk protection.

Daily creator research: 09:05 Europe/London through the existing local Codex automation. Requires the PC and Codex available. Max one new captioned video per creator per run; shared existing GLM hub budget 50,000 tokens/day and package expiry controls. Uncertain paid failures are not automatically retried. Portfolio-wide AI reviews remain click-only. Public evidence archives mirror to the separate Contabo archive, with hashes and integrity checks; private broker balances and credentials are excluded.

Options: SPY defined-risk debit-spread screening, 30–60 days to expiry, regular 100-share contracts, maximum modeled premium loss including illustrative fees of 0.5% virtual NAV. No naked shorts. Free chains cannot certify synchronized executable leg quotes; hold cash instead of inventing fills. This is a candidate screener, not a complete AI-managed options execution system. No risk-free return or outperformance over interest rates is established.

## P&L
The absolute GBP chart records actual broker-reported open-position unrealised P&L from hub snapshots. It excludes realised gains, dividends and lifetime cash-flow-adjusted returns; it is explicitly labeled. Old NAV observations are not relabeled as profit. There is no invented historical curve.

No production AURORA code, state, holdout or real broker pies are changed by the paper books.

## Page structure
My Portfolio is the default control room at /investment-hub.html. All five strategy cards link to dedicated /hub-strategies/<id>.html pages. Markets and charting remain at /investment-hub.html?view=chart. Strategy pages use the existing allocation API and do not run research on page load. The reorganization introduces no new transcript downloads, model rules, paid calls or automation changes.
