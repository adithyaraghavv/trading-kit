# trading-kit

A research and discipline kit for Indian stocks, for swing, long-term and intraday styles, used through Claude Code. It helps you study, size, plan and review trades.

**It does not place orders or tell you what to buy or sell. It is not financial advice.**

## Flowchart

```mermaid
flowchart TD
    A["market-check"] --> B{"style?"}
    B -- "swing" --> C["screener"]
    B -- "long-term" --> D["stock-brief"]
    B -- "intraday" --> E["intraday-routine"]
    C --> F["stock-brief"]
    F --> G["position-size"]
    D --> G
    E --> G
    G --> H{"trade-plan:<br/>inside your rules?"}
    H -- "no" --> X["REFUSED"]
    H -- "yes" --> I["paper trade<br/>or your own order"]
    I --> J["journal"]
    J --> K["review mistakes"]
    K --> A
    D -.-> L["long-term-review<br/>every quarter"]
    C -.-> M["backtest your rule"]
```

## Look into the market

Say `/trading-kit look into the market`.

1. Checks overall market strength.
2. With no stock named, shows a watchlist and asks which trade you have in mind.
3. Runs the pre-trade check.
4. Argues both sides: for, against, risk, events, and whether you are chasing.
5. Ends with GREEN, RED or INCOMPLETE. The discussion can lower a verdict, never raise it.

## 15-year history test

Tries **1,000 variations** of a breakout rule on up to 15 years of one stock (at least 10 needed).

It says **GOOD** only if, on the last third of the history:

- at least 60% of variations made money
- the typical variation beat simply buying and holding
- the typical variation made at least 5 trades, and also made money in the earlier years

With fewer than 15 typical trades the result is marked **WEAK EVIDENCE**: too few trades to trust much, even if it says GOOD.

Otherwise **NOT GOOD**, or **NOT ENOUGH DATA**. It judges the typical result, not the luckiest one. A swing trade cannot be GREEN without a GOOD.

You supply the file (`INFY.csv` with Date, Open, High, Low, Close), adjusted for splits and bonuses. It does not test intraday trading, taxes or slippage.

## Pre-trade check

Run before any trade. It gives one verdict:

- **GREEN:** every check below passed.
- **RED:** at least one failed.
- **INCOMPLETE:** something could not be checked.

**GREEN does not mean the trade is safe or will profit.** It only means the listed checks passed.

| Checked by the script | Verified by Claude with a source |
|---|---|
| Your rules: size, capital used, one-stock limit, reward to risk, daily loss | Results, dividend, split dates |
| Price files are recent | Company news and announcements |
| Price above its 50-day (long-term: 200-day) average; below it for a short | NSE surveillance lists |
| Market breadth agrees with the direction | Debt, promoter pledge, auditor notes (not intraday) |
| Enough trading in the stock | |
| Entry within 3% of the last close | |
| Stop outside normal daily movement | |
| No unexplained large price jump | |

Price checks need your bhavcopy folder. A live plan is refused without a GREEN check the same day.

The script cannot tell whether a "verified" source is true, so open the sources before trusting a GREEN.

## Skills

| Skill | What it does | Say |
|---|---|---|
| market-check | Is the market strong, mixed or weak? | "how is the market?" |
| screener | Filters stocks by your rules | "screen for stocks near 50-day highs" |
| stock-brief | One page on a company, with sources | "brief me on INFY" |
| position-size | Shares allowed by your limits | "how many shares at 500, stop 480?" |
| trade-plan | Records reason, entry, stop, target | "paper plan a swing trade" |
| journal | Closes trades and reviews mistakes | "close trade 1 at 520" |
| backtest | Tests a breakout rule on past prices | "backtest INFY" |
| long-term-review | Rechecks why you hold something | "review my holdings" |
| intraday-routine | Before, during and after the day | "start my trading day" |

## Your rules (`trading/rules.json`)

| Setting | Default |
|---|---|
| capital | 0 (you must set it) |
| Swing: risk per trade / largest position / open trades | 1% / 20% / 5 |
| Swing: smallest reward to risk | 2 |
| Long-term: largest position | 10% |
| Intraday: risk per trade / trades a day / daily loss limit | 0.5% / 3 / 1.5% |
| round_trip_cost_pct | 0.3, an assumption; set it from your contract notes |
| live_allowed | empty, so every style is paper-only |

These defaults are starting points, not advice.

## Data

- **TradingView MCP (optional):** needs a paid TradingView plan. Connect `https://mcp.tradingview.com/mcp`.
- **NSE daily price files (bhavcopy):** download from NSE after checking its terms, unzip them into one folder. `breadth` and `screen` need at least 50 days.

## Check a stock

In Claude Code, type `check TCS`. It fetches the prices, then runs: scanner and risk checks, a 10,000-run replay ("time machine"), headlines, and a PASS or BLOCK verdict. Claude then checks news and dates. For intraday, type `check TCS intraday`: 5-minute prices, today's average price, your daily limits, and a replay of the rest of the day. Or run it yourself: `python -m trading_kit.cli look TCS` (add `--intraday`).

## Morning report

In Claude Code on your computer, type: `good morning, check nifty 50 today`. It reports whether the market is strong, mixed or weak, which Nifty 50 stocks pass the automatic checks, and whether any recorded trade hit its stop or target.

First time: `python -m trading_kit.cli setup` and `python -m trading_kit.cli capital 100000` (your own figure). Without Claude: `python -m trading_kit.cli nifty`.

## Watch during market hours

`python -m trading_kit.cli watch TCS RELIANCE INFY`

Alerts when a 5-minute candle closes above the first 15 minutes' high (TRIGGERED), then STOP HIT or TARGET HIT. It places no orders. The rule has not been shown to be profitable; paper trade first.

## Test any stock with one command

On your own computer (needs internet):

```powershell
python -m pip install yfinance https://github.com/adithyaraghavv/trading-kit/archive/refs/heads/main.zip
python -m trading_kit.cli test INFY RELIANCE TCS
```

It downloads each stock's history, saves it in `trading/history/`, and prints one line per stock. yfinance is an unofficial source; check important prices against NSE.

## Install

Add to your Claude Code environment setup script, then start a new session and type `/trading-kit`:

    pip install --force-reinstall --no-deps git+https://github.com/adithyaraghavv/trading-kit.git && trading-kit setup

## Limitations

- Not yet tried with real NSE files, TradingView or a real trading day.
- Price files are not adjusted for splits, bonuses or dividends.
- Backtest results include your cost estimate but not taxes or slippage.
- The daily loss limit counts closed losses and planned stops. It cannot see your broker account or stop you trading.
- The journal only knows what you enter.
- Add `trading/` to your project's `.gitignore`.

## Test

    python3 -m unittest discover tests
