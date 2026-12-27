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
