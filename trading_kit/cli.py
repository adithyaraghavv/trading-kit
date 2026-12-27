import json, shutil, sys
from pathlib import Path


def test(symbols):
    """Download each stock, save its CSV, run the 1000-variation history test, print one line each."""
    sys.path.insert(0, str(Path(__file__).parent / "skill" / "scripts"))
    import look, trade
    # The history test does not need capital, so fall back to the template's cost assumption.
    template = json.loads((Path(__file__).parent / "skill" / "templates" / "rules.json").read_text())
    cost = (trade.load("rules.json", None) or template)["round_trip_cost_pct"]
    print(f"{'STOCK':<12}{'RESULT':<18}{'MADE MONEY':>11}{'TYPICAL':>10}{'JUST HOLDING':>14}{'TRADES':>8}  LAST PRICE")
    for symbol in (s.upper().removesuffix(".NS") for s in symbols):
        try:
            _, history = look.history(symbol)
            if not history:
                print(f"{symbol:<12}NO DATA (check the NSE symbol, or try again later)")
                continue
            r = trade.robust(history, cost)
        except (Exception, SystemExit) as e:  # one bad stock must not stop the others
            if str(e).startswith("yfinance is not installed"):
                raise
            print(f"{symbol:<12}ERROR: {e}")
            continue
        if "profitable_on_unseen_pct" not in r:
            print(f"{symbol:<12}{r['result']}")
            continue
        print(f"{symbol:<12}{r['result']:<18}{r['profitable_on_unseen_pct']:>10}%{r['typical_unseen_return_pct']:>9}%"
              f"{r['buy_and_hold_unseen_pct']:>13}%{r['typical_trades']:>8}  {history[-1]['date']}"
              + ("  WEAK EVIDENCE (few trades)" if r["weak_evidence"] else ""))
    print("\nThis tests one breakout rule on past prices. It is not advice and not a full safety check.")


def main():
    if sys.argv[1:2] == ["look"] and sys.argv[2:]:
        sys.path.insert(0, str(Path(__file__).parent / "skill" / "scripts"))
        import look
        return look.main(sys.argv[2:])
    if sys.argv[1:2] == ["watch"] and sys.argv[2:]:
        sys.path.insert(0, str(Path(__file__).parent / "skill" / "scripts"))
        import look
        try:
            return look.watch(sys.argv[2:])
        except KeyboardInterrupt:
            return print("Stopped.")
    if sys.argv[1:] == ["nifty"] or (sys.argv[1:2] == ["capital"] and len(sys.argv) == 3):
        sys.path.insert(0, str(Path(__file__).parent / "skill" / "scripts"))
        import look
        return print(look.nifty()) if sys.argv[1] == "nifty" else look.set_capital(float(sys.argv[2]))
    if sys.argv[1:2] == ["test"] and sys.argv[2:]:
        return test(sys.argv[2:])
    if sys.argv[1:] != ["setup"]:
        sys.exit("Usage: trading-kit setup | trading-kit nifty | trading-kit capital AMOUNT | trading-kit look SYMBOL | trading-kit watch SYMBOL [SYMBOL ...] | trading-kit test SYMBOL [SYMBOL ...]")
    dest = Path.home() / ".claude" / "skills" / "trading-kit"
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(Path(__file__).parent / "skill", dest,
                    ignore=shutil.ignore_patterns("__pycache__"))
    print(f"Installed {dest}")


if __name__ == "__main__":
    main()
