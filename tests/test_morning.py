import sys, unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "trading_kit" / "skill" / "scripts"))
import look


class MorningTest(unittest.TestCase):
    def test_report_shows_date_short_term_and_reasons(self):
        closes = [100 + i for i in range(259)] + [350]  # long uptrend, sharp fall on the last day
        rows = [{"Date": str(date(2026, 1, 1) + timedelta(i)), "Close": c} for i, c in enumerate(closes)]
        for name, value in (("download", lambda *a: rows), ("nifty_symbols", lambda: ["AAA"] + [f"S{i}" for i in range(49)]),
                            ("look", lambda s, today=None: f"{s}\nVERDICT: BLOCK. Failed: 15-year history test")):
            self.addCleanup(setattr, look, name, getattr(look, name))
            setattr(look, name, value)
        out = look.nifty(today=rows[-1]["Date"])
        self.assertTrue(out.startswith(f"Daily closing prices from {rows[-1]['Date']}. NOT LIVE."), out)
        self.assertIn("Short term is weak", out)
        self.assertIn("AAA: Failed: 15-year history test", out)


if __name__ == "__main__":
    unittest.main()
