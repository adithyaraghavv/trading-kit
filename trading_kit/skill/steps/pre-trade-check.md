# pre-trade-check

`<kit>` is the folder that holds SKILL.md. Run commands from the project's root, where records live in `trading/`.

1. Get symbol, style, entry, stop and target from the user. Do not choose them.
2. Verify each item from a current source (NSE, BSE, the company, or TradingView if connected):
   - events: results, dividend, split or bonus dates inside the holding period
   - news: recent announcements and news
   - surveillance: NSE ASM and GSM lists
   - company (swing and long-term): debt, promoter pledge, auditor notes
3. Run `python3 <kit>/scripts/trade.py check SYMBOL --style S --entry P --stop S --target T --data FOLDER --history SYMBOL.csv --paper --verified "events=pass:SOURCE and date"` with one `--verified` per item. Drop `--paper` for a live check.
4. Show every line, then the verdict: GREEN, RED or INCOMPLETE.

Never mark an item pass without a source you actually read. If you could not verify it, leave it out so the result is INCOMPLETE. Never turn RED or INCOMPLETE into GREEN by changing the rules or the numbers.

Always: no orders are placed, no buy or sell calls are given. GREEN is not advice and not a promise of safety.
