"""1.8.17: the entry check uses the configured maximum stop in paper and demo."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_blofin_only as base  # noqa: E402
import test_demo_server as tds  # noqa: E402

server = base.server


def signal(side="long", pct=0.05, price=613.76):
    sign = 1 if side == "long" else -1
    return dict(pair=base.PAIR, side=side, price=price, market=price,
                sl=price * (1 - sign * pct), tp=price * (1 + sign * 0.30),
                setup="A", closeMs=int(base.NOW * 1000), confirmMs=14400000)


class ConfiguredMaxStopTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ)
        self.env.start()
        self.addCleanup(self.env.stop)
        for key in ("GRANMAGO_MIN_RR", "GRANMAGO_MAX_STOP_PCT", "GRANMAGO_MOMENTUM_EXIT"):
            os.environ.pop(key, None)

    def harness(self, demo=False):
        h = tds.DemoServerTest("test_demo_entry_lives_on_exchange_with_sl")
        h.setUp()

        def cleanup():
            try:
                h.tearDown()
            finally:
                # Runs the base fixture's patches (HTTP_MIN_INTERVAL, HTTP), which
                # unittest only runs automatically for the test it executes.
                h.doCleanups()

        self.addCleanup(cleanup)
        if demo:
            h.demo()
        return h

    def configure(self, value):
        if value is None:
            os.environ.pop("GRANMAGO_MAX_STOP_PCT", None)
            server.STATE["settings"].pop("granmagoMaxStopPct", None)
        else:
            os.environ["GRANMAGO_MAX_STOP_PCT"] = str(value)
        server._apply_runtime_options(server.STATE["settings"])

    def test_plan_respects_configured_limit_long_and_short(self):
        self.harness()
        server.STATE["settings"]["slippagePctPerSide"] = 0
        for side in ("long", "short"):
            for limit, pct, allowed in (
                (0.01, 0.005, True), (0.01, 0.02, False),
                (None, 0.05, True), (None, 0.07, False),
                (0.06, 0.06, True),
                (0.10, 0.09, True), (0.10, 0.11, False),
                (0.15, 0.14, True), (0.15, 0.16, False),
            ):
                with self.subTest(side=side, limit=limit, pct=pct):
                    self.configure(limit)
                    plan = server._granmago_plan(signal(side, pct, 100.0))
                    self.assertEqual(bool(plan), allowed)
                    if not allowed:
                        self.assertEqual(server._PLAN_REJECT.reason, "sl_mayor_%gpct" % ((limit or .06) * 100))

    def test_slippage_cannot_exceed_configured_limit(self):
        self.harness()
        self.configure(0.06)
        for side in ("long", "short"):
            with self.subTest(side=side):
                server.STATE["settings"]["slippagePctPerSide"] = 0
                self.assertTrue(server._granmago_plan(signal(side, 0.0599)))
                server.STATE["settings"]["slippagePctPerSide"] = 0.1
                self.assertFalse(server._granmago_plan(signal(side, 0.0599)))
                self.assertFalse(server.open_granmago(signal(side, 0.0599)))
                self.assertEqual(server.STATE["openPositions"], [])

    def _entry(self, demo, limit, pct):
        h = self.harness(demo)
        self.configure(limit)
        row = base.scan_row()
        row["granmago"] = signal("long", pct)
        server.STATE["lastScan"] = [row]
        server.maybe_open()
        return h, list(server.STATE["openPositions"])

    def test_paper_rejects_narrower_limit(self):
        _, positions = self._entry(False, 0.02, 0.03)
        self.assertEqual(positions, [])

    def test_paper_accepts_wider_limit(self):
        _, positions = self._entry(False, 0.12, 0.10)
        self.assertEqual(len(positions), 1)

    def test_demo_rejects_narrower_limit_without_order(self):
        h, positions = self._entry(True, 0.02, 0.03)
        self.assertEqual(positions, [])
        self.assertEqual(h.fake.posts("/api/v1/trade/order"), [])

    def test_demo_accepts_wider_limit(self):
        h, positions = self._entry(True, 0.12, 0.10)
        self.assertEqual(len(positions), 1)
        self.assertEqual(len(h.fake.posts("/api/v1/trade/order")), 1)

    def test_changed_limit_applies_after_restart_and_keeps_open_position(self):
        h, positions = self._entry(False, 0.12, 0.10)
        self.assertEqual(len(positions), 1)
        os.environ["GRANMAGO_MAX_STOP_PCT"] = "0.03"
        h.restart({})
        self.assertEqual(server.granmago_max_stop_pct(), 0.03)
        self.assertEqual(server.STATE["openPositions"][0]["sl"], positions[0]["sl"])
        other = dict(signal("long", 0.04), pair="BTC-USDT")
        self.assertFalse(server._granmago_plan(other))

    def test_huge_saved_integer_falls_back_and_state_loads(self):
        self.harness()
        for key, default in (("granmagoMinRr", .75), ("granmagoMaxStopPct", .06)):
            with self.subTest(key=key):
                server.STATE["settings"][key] = 10 ** 400
                tds.persist()
                with self.assertLogs(server.log, "WARNING"):
                    loaded = server.load_state()
                self.assertEqual(loaded["settings"][key], default)


if __name__ == "__main__":
    unittest.main()
