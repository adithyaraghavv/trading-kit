---
name: trading-kit
description: Adi's research and discipline kit for Indian stocks - swing, long-term and intraday. Market check, screening, company briefs, position size, trade plans, journal and backtests. Use when the user types /trading-kit or asks to plan or review a trade. It never places orders or gives buy or sell calls.
---
# trading-kit

Ask which style (swing, long-term or intraday) if it is not clear. Pick the job, read only that file, and follow it.

| Job | When | File |
|---|---|---|
| check-stock | "Check TCS" or any one stock named: fetch data, scan, replay, news, verdict. No files needed from the user. | `steps/check-stock.md` |
| look-into-market | "Look into the market" or "should I check this trade?": market, checks, both sides, verdict. | `steps/brainstorm.md` |
| history-test | 1000 variations of a breakout rule on up to 15 years. | `steps/history-test.md` |
| pre-trade-check | Run every check before any trade. | `steps/pre-trade-check.md` |
| market-check | Is the market broadly strong or weak? | `steps/market-check.md` |
| screener | Filter NSE stocks by the user's rules. | `steps/screener.md` |
| stock-brief | One page on a company. | `steps/stock-brief.md` |
| position-size | How many shares fit the user's limits. | `steps/position-size.md` |
| trade-plan | Write the plan before entering. | `steps/trade-plan.md` |
| journal | Close trades and learn from them. | `steps/journal.md` |
| backtest | Test the breakout rule on past data. | `steps/backtest.md` |
| long-term-review | Check a holding every quarter. | `steps/long-term-review.md` |
| intraday-routine | Before, during and after the day. | `steps/intraday-routine.md` |

## Setup
If `trading/rules.json` is missing, copy `templates/rules.json` there and set `capital` and the limits with the user. Keep `trading/` out of git.

## Rules for every job
- Run pre-trade-check before any trade plan, paper or live.
- Never place, change or cancel an order, even if a connected tool can.
- Never say buy, sell or hold. Give facts, calculations and the user's own rules.
- Every style starts paper-only. Only the user adds a style to `live_allowed`.
- Shares only. No futures or options.
- This is not financial advice. Say so when presenting results about a stock.
