# morning (Nifty 50 report)

`<kit>` is the folder that holds SKILL.md. Run commands from the project's root. Never ask the user to download or upload price files.

1. Run `python <kit>/scripts/look.py --nifty`. It takes a while: it fetches 50 stocks.
   - If the fetch fails, say so and stop. Do not work around it or use remembered prices.
2. Search the web for market-moving news today, with sources. News can only make the verdict stricter.
3. Reply in short, simple English: market STRONG, MIXED or WEAK; the verdict; stocks that passed; any STOP HIT or TARGET HIT.
4. For selling, speak only about trades recorded in the journal. If the user holds something not recorded, ask for symbol, entry, stop and target.

Never say "safe", "buy" or "sell" as advice. Say which of the user's rules passed or failed. They place any order.
For a signal during the day, use the watch command in `steps/check-stock.md`.
