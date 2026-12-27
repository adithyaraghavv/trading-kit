#!/usr/bin/env python3
"""Position sizing, plans, journal, screening and backtests. Standard library only, no network, no orders."""
import argparse, csv, glob, json, math, os, sys
from datetime import date, datetime

STYLES = ["swing", "longterm", "intraday"]
DIR = os.environ.get("TRADING_DIR", "trading")


def load(name, default):
    path = os.path.join(DIR, name)
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def save(name, data):
    os.makedirs(DIR, exist_ok=True)
    tmp = os.path.join(DIR, name + ".tmp")
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, os.path.join(DIR, name))


def rules():
    r = load("rules.json", None)
    if not r or r.get("capital", 0) <= 0:
        sys.exit(f"Set your capital in {DIR}/rules.json first")
    return r


def size(r, style, entry, stop=None, side="buy"):
    """Whole shares allowed by both the risk limit and the position limit. No leverage."""
    s, capital = r[style], r["capital"]
    if entry <= 0:
        sys.exit("Entry must be above zero")
    cap_qty = math.floor(capital * s["max_position_pct"] / 100 / entry)
    if style == "longterm":
        return cap_qty
    if stop is None or stop <= 0:
        sys.exit("A stop is required")
    if (side == "buy" and stop >= entry) or (side == "sell" and stop <= entry):
        sys.exit("The stop is on the wrong side of the entry")
    per_share = abs(entry - stop) + entry * r["round_trip_cost_pct"] / 100
    return min(cap_qty, math.floor(capital * s["risk_pct"] / 100 / per_share))


def pnl(r, t):
    sign = 1 if t["side"] == "buy" else -1
    cost = t["entry"] * t["qty"] * r["round_trip_cost_pct"] / 100
    return sign * (t["exit"] - t["entry"]) * t["qty"] - cost


def plan_problems(r, trades, a, today, new_risk=0):
    s, out = r[a.style], []
    if a.side == "sell" and a.style != "intraday":
        out.append("short selling is only supported for intraday")
    if not a.paper and a.style not in r["live_allowed"]:
        out.append(f"{a.style} is paper-only; add it to live_allowed in rules.json after reviewing paper results")
    mine = [t for t in trades if t["style"] == a.style and t["paper"] == a.paper]
    if a.style != "longterm":
        if a.target is None:
            out.append("a target is required")
        elif a.stop is not None and a.stop != a.entry:
            reward = (a.target - a.entry) if a.side == "buy" else (a.entry - a.target)
            if reward / abs(a.entry - a.stop) < s["min_reward_to_risk"]:
                out.append(f"reward is under {s['min_reward_to_risk']} times the risk")
    if a.style == "swing" and sum(t["exit"] is None for t in mine) >= s["max_open"]:
        out.append(f"already {s['max_open']} open swing trades")
    if a.style == "intraday":
        if sum(t["opened"] == today for t in mine) >= s["max_trades_per_day"]:
            out.append(f"daily limit of {s['max_trades_per_day']} trades reached")
        # Realised losses today plus what open trades could still lose.
        lost = -sum(min(0, pnl(r, t)) for t in mine if t["closed"] == today)
        at_risk = sum(abs(t["entry"] - t["stop"]) * t["qty"] for t in mine if t["exit"] is None)
        limit = r["capital"] * s["max_daily_loss_pct"] / 100
        if lost >= limit or lost + at_risk + new_risk > limit:
            out.append(f"daily loss limit of {limit:.0f} would be passed")
    return out


COLUMNS = {
    "symbol": ["TckrSymb", "SYMBOL"], "series": ["SctySrs", "SERIES"],
    "date": ["TradDt", "DATE1", "TIMESTAMP"], "open": ["OpnPric", "OPEN_PRICE", "OPEN"],
    "high": ["HghPric", "HIGH_PRICE", "HIGH"], "low": ["LwPric", "LOW_PRICE", "LOW"],
    "close": ["ClsPric", "CLOSE_PRICE", "CLOSE"], "volume": ["TtlTradgVol", "TTL_TRD_QNTY", "TOTTRDQTY"],
}


def parse_date(text):
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    sys.exit(f"Unknown date format: {text!r}")


def read_prices(folder):
    """{symbol: rows sorted by date} from NSE bhavcopy CSVs, equity series only."""
    files = glob.glob(os.path.join(folder, "*.csv"))
    if not files:
        sys.exit(f"No CSV files in {folder}")
    data = {}
    for path in files:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, skipinitialspace=True)
            heads = {h.strip(): h for h in reader.fieldnames or []}
            col = {}
            for key, names in COLUMNS.items():
                col[key] = next((heads[n] for n in names if n in heads), None)
                if col[key] is None:
                    sys.exit(f"{path}: no {key} column. Found: {', '.join(heads)}")
            for row in reader:
                if row[col["series"]].strip() != "EQ":
                    continue
                day = parse_date(row[col["date"]])
                data.setdefault(row[col["symbol"]].strip(), {})[day] = {
                    "date": day, **{k: float(row[col[k]]) for k in ("open", "high", "low", "close", "volume")}}
    return {s: [d[k] for k in sorted(d)] for s, d in data.items()}


def suspicious(rows):
    """A one-day move over 35% is often a split or bonus, which these files do not adjust for."""
    return any(abs(b["close"] / a["close"] - 1) > .35 for a, b in zip(rows, rows[1:]) if a["close"])


def screen(data, days, near_pct, min_turnover):
    latest = max(rows[-1]["date"] for rows in data.values())
    out = []
    for symbol, rows in data.items():
        if len(rows) < days or rows[-1]["date"] != latest or suspicious(rows[-days:]):
            continue
        win = rows[-days:]
        close = win[-1]["close"]
        average = sum(x["close"] for x in win) / days
        high = max(x["high"] for x in win)
        turnover = sum(x["close"] * x["volume"] for x in win) / days
        away = (high - close) / high * 100
        if close > average and away <= near_pct and turnover >= min_turnover:
            out.append((away, symbol, close))
    return latest, sorted(out)


def breadth(data, days):
    ok = [rows for rows in data.values() if len(rows) >= days and not suspicious(rows[-days:])]
    if not ok:
        sys.exit(f"Need at least {days} days of files")
    above = sum(r[-1]["close"] > sum(x["close"] for x in r[-days:]) / days for r in ok)
    return 100 * above / len(ok), len(ok)


def backtest(rows, entry_days, exit_days, cost_pct):
    """Buy after a close above the last N highs; sell after a close below the last M lows. Fills at next open."""
    trades, bought = [], None
    for i in range(entry_days, len(rows) - 1):
        close, nxt = rows[i]["close"], rows[i + 1]["open"]
        if bought is None and close > max(x["high"] for x in rows[i - entry_days:i]):
            bought = nxt
        elif bought is not None and close < min(x["low"] for x in rows[max(0, i - exit_days):i]):
            trades.append(nxt / bought - 1 - cost_pct / 100)
            bought = None
    if bought is not None:
        trades.append(rows[-1]["close"] / bought - 1 - cost_pct / 100)
    equity, peak, drop = 1.0, 1.0, 0.0
    for t in trades:
        equity *= 1 + t
        peak = max(peak, equity)
        drop = max(drop, 1 - equity / peak)
    start = rows[entry_days]["close"] if len(rows) > entry_days else rows[0]["close"]
    return {"trades": len(trades), "wins": sum(t > 0 for t in trades), "return_pct": (equity - 1) * 100,
            "worst_drop_pct": drop * 100, "buy_and_hold_pct": (rows[-1]["close"] / start - 1) * 100}


def main(argv=None):
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    for name in ("size", "plan"):
        a = s.add_parser(name)
        if name == "plan":
            a.add_argument("symbol"); a.add_argument("--reason", required=True)
            a.add_argument("--target", type=float); a.add_argument("--paper", action="store_true")
        a.add_argument("--style", choices=STYLES, required=True)
        a.add_argument("--entry", type=float, required=True); a.add_argument("--stop", type=float)
        a.add_argument("--side", choices=["buy", "sell"], default="buy")
    c = s.add_parser("close"); c.add_argument("id", type=int); c.add_argument("--exit", type=float, required=True)
    c.add_argument("--followed-plan", choices=["yes", "no"], required=True); c.add_argument("--lesson", default="")
    s.add_parser("open")
    s.add_parser("review").add_argument("--style", choices=STYLES)
    for name in ("screen", "breadth", "backtest"):
        a = s.add_parser(name); a.add_argument("folder")
        if name == "screen":
            a.add_argument("--days", type=int, default=50); a.add_argument("--near", type=float, default=5)
            a.add_argument("--min-turnover", type=float, default=5e7)
        if name == "breadth":
            a.add_argument("--days", type=int, default=50)
        if name == "backtest":
            a.add_argument("symbol"); a.add_argument("--entry-days", type=int, default=20)
            a.add_argument("--exit-days", type=int, default=10)
    args = p.parse_args(argv)
    today = date.today().isoformat()

    if args.cmd in ("size", "plan"):
        r = rules()
        qty = size(r, args.style, args.entry, args.stop, args.side)
        risk = abs(args.entry - args.stop) * qty if args.stop else None
        summary = f"{qty} shares, value {qty * args.entry:.0f}" + (f", loss at stop about {risk + qty * args.entry * r['round_trip_cost_pct'] / 100:.0f}" if risk is not None else "")
        if args.cmd == "size":
            print(summary)
            return
        trades = load("journal.json", [])
        problems = plan_problems(r, trades, args, today, risk or 0)
        if qty < 1:
            problems.append("the limits allow zero shares")
        if problems:
            print("REFUSED: " + "; ".join(problems))
            return
        trades.append({"id": len(trades) + 1, "symbol": args.symbol.upper(), "style": args.style, "side": args.side,
                       "entry": args.entry, "stop": args.stop, "target": args.target, "qty": qty,
                       "reason": args.reason, "paper": args.paper, "opened": today, "closed": None,
                       "exit": None, "followed_plan": None, "lesson": ""})
        save("journal.json", trades)
        print(f"Plan {len(trades)} saved ({'paper' if args.paper else 'live'}): {summary}. No order was placed.")
    elif args.cmd == "close":
        trades = load("journal.json", [])
        t = next((x for x in trades if x["id"] == args.id and x["exit"] is None), None)
        if not t:
            sys.exit("No open trade with that id")
        t.update(exit=args.exit, closed=today, followed_plan=args.followed_plan == "yes", lesson=args.lesson)
        save("journal.json", trades)
        print(f"Closed. Result after estimated costs: {pnl(rules(), t):.0f}")
    elif args.cmd == "open":
        for t in load("journal.json", []):
            if t["exit"] is None:
                print(f"{t['id']} {t['symbol']} {t['style']} {t['side']} {t['qty']} @ {t['entry']} stop {t['stop']}" + (" (paper)" if t["paper"] else ""))
    elif args.cmd == "review":
        r, trades = rules(), load("journal.json", [])
        for paper in (True, False):
            done = [t for t in trades if t["exit"] is not None and t["paper"] == paper and args.style in (None, t["style"])]
            if done:
                results = [pnl(r, t) for t in done]
                print(f"{'paper' if paper else 'live'}: {len(done)} closed, {sum(x > 0 for x in results)} won, "
                      f"total {sum(results):.0f}, broke plan {sum(not t['followed_plan'] for t in done)}")
    elif args.cmd == "screen":
        latest, found = screen(read_prices(args.folder), args.days, args.near, args.min_turnover)
        print(f"Prices up to {latest}: {len(found)} match")
        for away, symbol, close in found[:30]:
            print(f"{symbol} close {close:.2f}, {away:.1f}% below {args.days}-day high")
    elif args.cmd == "breadth":
        pct, n = breadth(read_prices(args.folder), args.days)
        print(f"{pct:.0f}% of {n} stocks are above their {args.days}-day average")
    elif args.cmd == "backtest":
        rows = read_prices(args.folder).get(args.symbol.upper())
        if not rows or len(rows) <= args.entry_days + 1:
            sys.exit("Not enough data for that symbol")
        if suspicious(rows):
            print("WARNING: a very large one-day move is in this data (possible split or bonus). Do not trust the result.")
        res = backtest(rows, args.entry_days, args.exit_days, rules()["round_trip_cost_pct"])
        print(json.dumps({k: round(v, 1) for k, v in res.items()}))
        if res["trades"] < 30:
            print("Fewer than 30 trades: too few to judge this rule.")


if __name__ == "__main__":
    main()
