# history-test

`<kit>` is the folder that holds SKILL.md. Run commands from the project's root.

1. Get a daily price CSV for the stock with Date, Open, High, Low, Close, at least 10 years (15 used if present), adjusted for splits and bonuses. Name it like `INFY.csv`. Ask where it came from; never invent or fill in prices.
2. `python3 <kit>/scripts/trade.py robust PATH SYMBOL`
3. Explain GOOD, NOT GOOD or NOT ENOUGH DATA in simple words. If `weak_evidence` is true, say there were too few trades to trust the result much. It tests a breakout rule on that stock, not the user's own idea, and excludes taxes and slippage. Picking a stock because it already did well makes results look better than they will be.

Always: no orders are placed and no buy or sell calls are given. GOOD is not a promise.
