import contextlib, io, json, os, random, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "trading_kit", "skill", "scripts"))
import trade

RULES = json.load(open(os.path.join(os.path.dirname(trade.__file__), "..", "templates", "rules.json")))


class TradeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        trade.DIR = self.tmp.name
        trade.save("rules.json", {**RULES, "capital": 100000})

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            trade.main(list(a))
        return out.getvalue()

    def plan(self, style="swing", target="120", *extra, symbol="abc"):
        return self.run_cmd("plan", symbol, "--style", style, "--entry", "100", "--stop", "95",
                            "--target", target, "--reason", "r", *extra)

    def test_size_respects_risk_and_cost(self):
        r = trade.rules()
        self.assertEqual(trade.size(r, "swing", 100, 95), 188)   # 1000 / 5.3
        self.assertEqual(trade.size(r, "swing", 100, 99.9), 200)  # position cap

    def test_wrong_side_stop(self):
        with self.assertRaises(SystemExit):
            trade.size(trade.rules(), "swing", 100, 105)

    def test_live_refused_by_default(self):
        self.assertIn("paper-only", self.plan())
        self.assertIn("saved", self.plan("swing", "120", "--paper"))

    def test_poor_reward_refused(self):
        self.assertIn("REFUSED", self.plan("swing", "101", "--paper"))

    def test_intraday_trade_count_and_loss_limit(self):
        for name in ("a", "b", "c"):
            self.assertIn("saved", self.plan("intraday", "110", "--paper", symbol=name))
        self.assertIn("daily limit of 3", self.plan("intraday", "110", "--paper"))

    def test_daily_loss_stops_new_plans(self):
        self.plan("intraday", "110", "--paper")
        self.run_cmd("close", "1", "--exit", "80", "--followed-plan", "no")
        self.assertIn("daily loss limit", self.plan("intraday", "110", "--paper"))

    def test_new_trade_counts_toward_daily_limit(self):
        trade.save("rules.json", {**trade.rules(), "intraday": {**RULES["intraday"], "max_daily_loss_pct": 0.6}})
        self.assertIn("saved", self.plan("intraday", "110", "--paper"))
        self.assertIn("daily loss limit", self.plan("intraday", "110", "--paper"))

    def test_capital_and_same_stock_caps(self):
        self.assertIn("saved", self.plan("swing", "120", "--paper"))
        self.assertIn("too much money in ABC", self.plan("swing", "120", "--paper"))

    def check(self, *extra):
        return self.run_cmd("check", "abc", "--style", "swing", "--entry", "100", "--stop", "95",
                            "--target", "120", "--paper", *extra)

    def test_missing_data_is_never_green(self):
        self.assertIn("INCOMPLETE.", self.check())

    def test_green_needs_every_check(self):
        folder = os.path.join(self.tmp.name, "px")
        os.makedirs(folder)
        start = trade.date.today().toordinal() - 59
        for i in range(60):
            with open(os.path.join(folder, f"{i}.csv"), "w") as f:
                f.write("TradDt,TckrSymb,SctySrs,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol\n")
                price = 70.5 + i * .5
                f.write(f"{trade.date.fromordinal(start + i)},ABC,EQ,{price},{price + 1},{price - 1},{price},2000000\n")
        ok = [x for k in ("events", "news", "surveillance", "company") for x in ("--verified", f"{k}=pass:test")]
        history = os.path.join(self.tmp.name, "ABC.csv")
        self.write_history(history, lambda i: 100 * 1.001 ** i if i < 3000 else 100 * 1.001 ** 3000)
        self.assertIn("INCOMPLETE.", self.check("--data", folder, *ok))
        good = {"result": "GOOD"}
        original, trade.robust = trade.robust, lambda rows, cost: good
        self.addCleanup(setattr, trade, "robust", original)
        ok += ["--history", history]
        self.assertIn("GREEN.", self.check("--data", folder, *ok))
        self.assertIn("RED.", self.check("--data", folder, *ok, "--verified", "news=fail:test"))
        self.assertIn("INCOMPLETE.", self.check("--data", folder, *ok, "--verified", "news=pass:"))

    def write_history(self, path, price, days=3900):
        with open(path, "w") as f:
            f.write("Date,Open,High,Low,Close\n")
            for i in range(days):
                p = price(i)
                day = trade.date.fromordinal(trade.date(2011, 1, 1).toordinal() + int(i * 1.45))
                f.write(f"{day},{p},{p * 1.01},{p * .99},{p}\n")

    def test_robust_verdicts(self):
        path = os.path.join(self.tmp.name, "ABC.csv")
        self.write_history(path, lambda i: 100 * .999 ** i)
        self.assertEqual(trade.robust(trade.read_history(path, "abc"), .3)["result"], "NOT GOOD")
        self.write_history(path, lambda i: 100 + i % 7, 500)
        self.assertEqual(trade.robust(trade.read_history(path, "abc"), .3)["result"], "NOT ENOUGH DATA")
        with self.assertRaises(SystemExit):
            trade.read_history(path, "xyz")

    def test_robust_runs_on_up_and_down_prices(self):
        rng, price = random.Random(1), 100.0
        rows = []
        for i in range(3750):
            price *= 1 + rng.gauss(.0004, .018)
            day = trade.date.fromordinal(trade.date(2011, 1, 1).toordinal() + int(i * 1.46))
            rows.append({"date": str(day), "open": price, "high": price * 1.01, "low": price * .99, "close": price})
        out = trade.robust(rows, .3)
        self.assertEqual(out["variations"], 1000)
        self.assertIn(out["result"], ("GOOD", "NOT GOOD"))
        self.assertEqual(out["weak_evidence"], out["typical_trades"] < 15)

    def test_robust_few_trades_can_be_good_but_marked_weak(self):
        # Long rises with sharp falls: the rule trades only a few times and avoids the falls.
        price, rows = 100.0, []
        for i in range(3750):
            price *= 1.004 if i % 180 < 125 else .993
            day = trade.date.fromordinal(trade.date(2011, 1, 1).toordinal() + int(i * 1.46))
            rows.append({"date": str(day), "open": price, "high": price * 1.001, "low": price * .999, "close": price})
        out = trade.robust(rows, .3)
        self.assertTrue(5 <= out["typical_trades"] < 15, out)
        self.assertEqual((out["result"], out["weak_evidence"]), ("GOOD", True), out)

    def test_live_plan_needs_green(self):
        trade.save("rules.json", {**trade.rules(), "live_allowed": ["swing"]})
        self.assertIn("needs a GREEN", self.plan())

    def test_prices_screen_and_backtest(self):
        folder = os.path.join(self.tmp.name, "px")
        os.makedirs(folder)
        for i in range(1, 29):
            with open(os.path.join(folder, f"{i}.csv"), "w") as f:
                f.write("TradDt,TckrSymb,SctySrs,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol\n")
                f.write(f"2026-02-{i:02d},ABC,EQ,{99+i},{100+i},{98+i},{100+i},1000000\n")
        data = trade.read_prices(folder)
        self.assertEqual(trade.screen(data, 10, 5, 0)[1][0][1], "ABC")
        self.assertEqual(trade.breadth(data, 10)[0], 100)
        self.assertEqual(trade.backtest(data["ABC"], 5, 3, 0)["trades"], 1)




class TimeMachineTest(unittest.TestCase):
    def rows(self, high, low):
        return [{"open": 100, "high": high, "low": low, "close": 100} for _ in range(300)]

    def test_levels(self):
        import look
        self.assertEqual(look.time_machine(self.rows(101, 99), 100, 95, 110)["neither_pct"], 100)
        self.assertEqual(look.time_machine(self.rows(120, 99), 100, 95, 110)["target_first_pct"], 100)
        # One day that touches both counts as stop first.
        self.assertEqual(look.time_machine(self.rows(120, 90), 100, 95, 110)["stop_first_pct"], 100)

    def test_intraday_levels(self):
        import look
        bars = [{"day": f"2026-12-{d:02}", "time": t, "open": 100, "high": 101, "low": 99, "close": 100}
                for d in range(1, 21) for t in ("09:15", "09:20", "09:25")]
        self.assertEqual(look.intraday_machine(bars, "", 100, 95, 110)["neither_pct"], 100)
        self.assertEqual(look.intraday_machine(bars, "09:15", 100, 95, 110)["steps"], 2)
        self.assertEqual(look.intraday_machine(bars, "", 100, 99.5, 100.5)["stop_first_pct"], 100)
        self.assertIsNone(look.intraday_machine(bars, "15:25", 100, 95, 110))

    def test_signal_states(self):
        import look
        from datetime import datetime, timedelta, timezone
        india = timezone(timedelta(hours=5, minutes=30))
        def bar(t, high, low, close):
            return {"day": "2026-12-28", "time": t, "open": close, "high": high, "low": low, "close": close}
        def at(h, m):
            return datetime(2026, 12, 28, h, m, tzinfo=india)
        first = [bar(t, 101, 99, 100) for t in ("09:15", "09:20", "09:25")]
        self.assertEqual(look.signal(first, at(9, 30))[0], "WAITING")
        up = first + [bar("09:30", 102.5, 100, 102)]
        self.assertEqual(look.signal(up, at(9, 34))[0], "WAITING")  # candle not finished
        state, v = look.signal(up, at(9, 35))
        self.assertEqual((state, v["entry"], v["stop"], v["target"]), ("TRIGGERED", 102, 99, 106.5))
        self.assertEqual(look.signal(up + [bar("09:35", 107, 101, 106)], at(9, 40))[0], "TARGET HIT")
        self.assertEqual(look.signal(up + [bar("09:35", 107, 98, 100)], at(9, 40))[0], "STOP HIT")
        self.assertEqual(look.signal(first, at(14, 35))[0], "EXPIRED")

    def test_nifty_list_and_report(self):
        import look
        from datetime import date, timedelta
        self.assertEqual(len(set(look.nifty_symbols())), 50)
        def fake(step):
            def download(ticker, period="max"):
                return [{"Date": (date(2026, 12, 24) - timedelta(days=299 - i)).isoformat(),
                         "Close": 1000 + step * i} for i in range(300)]
            return download
        real_download, real_look, real_load = look.download, look.look, look.trade.load
        try:
            look.trade.load = lambda name, default: default
            look.download = fake(-1)
            self.assertIn("BLOCK new buys. The market is weak", look.nifty(today="2026-12-25"))
            look.download = fake(1)
            look.look = lambda symbol, today=None: "VERDICT: PASS on automatic checks only."
            out = look.nifty(today="2026-12-25")
            self.assertIn("NIFTY 50: STRONG", out)
            self.assertIn("TCS", out)
            self.assertIn("Prices are old", look.nifty(today="2027-01-20"))
        finally:
            look.download, look.look, look.trade.load = real_download, real_look, real_load


if __name__ == "__main__":
    unittest.main()
