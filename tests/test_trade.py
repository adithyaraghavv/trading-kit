import contextlib, io, json, os, sys, tempfile, unittest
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
        self.assertIn("GREEN.", self.check("--data", folder, *ok))
        self.assertIn("RED.", self.check("--data", folder, *ok, "--verified", "news=fail:test"))
        self.assertIn("INCOMPLETE.", self.check("--data", folder, *ok, "--verified", "news=pass:"))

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


if __name__ == "__main__":
    unittest.main()
