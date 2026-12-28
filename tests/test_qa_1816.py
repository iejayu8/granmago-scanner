"""1.8.16: minRR, max stop and momentum exit are add-on options.

granmago_min_rr (default 0.75, 0–3), granmago_max_stop_pct (default 0.06,
0.01–0.15) and granmago_momentum_exit (default true). run.sh exports them as
GRANMAGO_MIN_RR, GRANMAGO_MAX_STOP_PCT and GRANMAGO_MOMENTUM_EXIT.
"""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_blofin_only as base  # noqa: E402

server = base.server
import granmago_strategy as g  # noqa: E402

ADDON = Path(__file__).resolve().parent.parent / "granmago"
ENVS = ("GRANMAGO_MIN_RR", "GRANMAGO_MAX_STOP_PCT", "GRANMAGO_MOMENTUM_EXIT")


class ConfigurableParamsTest(unittest.TestCase):
    def setUp(self):
        self.saved = {k: os.environ.get(k) for k in ENVS}
        for k in ENVS:
            os.environ.pop(k, None)

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def apply(self, saved=None, **env):
        os.environ.update(env)
        s = dict(saved or {})
        server._apply_runtime_options(s)
        return s

    def test_defaults(self):
        s = server.default_state()["settings"]
        self.assertEqual((s["granmagoMinRr"], s["granmagoMaxStopPct"], s["granmagoMomentumExit"]), (0.75, 0.06, True))
        self.assertNotIn("granmagoMinRr", server.FIXED_BEHAVIOUR)
        self.assertNotIn("granmagoMomentumExit", server.FIXED_BEHAVIOUR)
        cfg = (ADDON / "config.yaml").read_text(encoding="utf-8")
        self.assertIn("  granmago_min_rr: 0.75\n", cfg)
        self.assertIn("  granmago_max_stop_pct: 0.06\n", cfg)
        self.assertIn("  granmago_momentum_exit: true\n", cfg)
        self.assertIn('granmago_min_rr: "float(0,3)"', cfg)
        self.assertIn('granmago_max_stop_pct: "float(0.01,0.15)"', cfg)
        run = (ADDON / "run.sh").read_text(encoding="utf-8")
        block = run[run.index("obsolete=("):run.index(")", run.index("obsolete=("))]
        self.assertNotIn("granmago_min_rr", block)
        self.assertNotIn("granmago_momentum_exit", block)

    def test_overrides_from_options(self):
        s = self.apply(GRANMAGO_MIN_RR="1.2", GRANMAGO_MAX_STOP_PCT="0.1", GRANMAGO_MOMENTUM_EXIT="false")
        self.assertEqual((s["granmagoMinRr"], s["granmagoMaxStopPct"], s["granmagoMomentumExit"]), (1.2, 0.1, False))
        # The option wins over a saved copy; saved copies of the other fixed keys are still ignored.
        s = self.apply({"granmagoMinRr": 0.0, "granmagoMaxHoldBars": 3}, GRANMAGO_MIN_RR="0.5")
        self.assertEqual((s["granmagoMinRr"], s["granmagoMaxHoldBars"]), (0.5, 24))

    def test_out_of_range_is_clamped_and_logged(self):
        with self.assertLogs(server.log, "WARNING") as logs:
            s = self.apply(GRANMAGO_MIN_RR="5", GRANMAGO_MAX_STOP_PCT="0.5")
        self.assertEqual((s["granmagoMinRr"], s["granmagoMaxStopPct"]), (3.0, 0.15))
        self.assertEqual(len(logs.output), 2)
        s = self.apply(GRANMAGO_MIN_RR="-1", GRANMAGO_MAX_STOP_PCT="0.001")
        self.assertEqual((s["granmagoMinRr"], s["granmagoMaxStopPct"]), (0.0, 0.01))

    def test_invalid_falls_back_to_default_and_logs(self):
        with self.assertLogs(server.log, "WARNING"):
            s = self.apply(GRANMAGO_MIN_RR="abc", GRANMAGO_MAX_STOP_PCT="nan", GRANMAGO_MOMENTUM_EXIT="maybe")
        self.assertEqual((s["granmagoMinRr"], s["granmagoMaxStopPct"], s["granmagoMomentumExit"]), (0.75, 0.06, True))
        with self.assertLogs(server.log, "WARNING"):
            s = self.apply(GRANMAGO_MIN_RR="inf")
        self.assertEqual(s["granmagoMinRr"], 0.75)

    def test_scan_passes_max_stop_pct(self):
        seen = {}

        def spy(*a, **k):
            seen.update(k)
            return [], []
        saved = server.STATE
        try:
            server.STATE = {"settings": self.apply(GRANMAGO_MAX_STOP_PCT="0.04")}
            with patch.object(server.granmago_strategy, "find_signals", spy), \
                    patch.object(server, "fetch_candles", lambda *a, **k: [dict(ts=i * 14400000, o=1, h=1, l=1, c=1)
                                                                          for i in range(300)]):
                server.analyze_pair("BTC-USDT", 100)
        finally:
            server.STATE = saved
        self.assertEqual(seen.get("max_stop_pct"), 0.04)

    def test_strategy_uses_max_stop_pct(self):
        # Long: swept extreme 93, price 100 -> stop distance about 7 % (+ pad).
        confirm = [dict(ts=i * 14400000, o=100, h=101, l=99, c=100) for i in range(60)]
        confirm[10]["l"] = 93.0
        args = (93.0, 100.0, 1.0, 0.2, confirm, 59, "long")
        wide = g._stop_price(*args)
        self.assertIsNotNone(wide)
        self.assertGreater(100.0 - wide, 6.5)
        self.assertIsNone(g._stop_price(*args, max_stop_pct=0.06))
        self.assertEqual(g._stop_price(*args, max_stop_pct=0.08), wide)
        self.assertEqual(g._stop_price(*args, max_stop_pct=0.15), wide)


if __name__ == "__main__":
    unittest.main()
