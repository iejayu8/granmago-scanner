"""1.8.18: a Gran Mago signal expires when its next confirmation candle closes."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_blofin_only as base  # noqa: E402
import test_demo_server as tds  # noqa: E402

server = base.server
H4 = 14400
H12 = 43200


class SignalExpiryTest(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ)
        self.env.start()
        self.addCleanup(self.env.stop)
        os.environ["GRANMAGO_MIN_RR"] = "0"

    def harness(self, demo=False):
        h = tds.DemoServerTest("test_demo_entry_lives_on_exchange_with_sl")
        h.setUp()

        def cleanup():
            try:
                h.tearDown()
            finally:
                h.doCleanups()

        self.addCleanup(cleanup)
        if demo:
            h.demo()
        return h

    def set_time(self, h, t):
        server._clock = lambda: t
        h.edit_tick = lambda q: dict(q, ts=str(int(server.now_epoch() * 1000)))

    def attempt(self, demo, delta, side="long", period=H4, cross_during_fetch=False):
        h = self.harness(demo)
        server._apply_runtime_options(server.STATE["settings"])
        boundary = (int(base.NOW) // H12 + 1) * H12
        row = base.scan_row()
        sig = row["granmago"]
        sig.update(closeMs=(boundary - period) * 1000, confirmMs=period * 1000, side=side)
        if side == "short":
            sig.update(price=613.76, sl=628.0, tp=590.0)
        start = boundary - 5 if cross_during_fetch else boundary + delta
        row["analyzedAtMs"] = int((boundary - 30) * 1000)
        self.set_time(h, start)
        server.STATE["lastScan"] = [row]
        if cross_during_fetch:
            original = server.fetch_quote

            def fetch(pair):
                q = original(pair)
                self.set_time(h, boundary + delta)
                # Return a quote that is fresh at the later time as well.
                return original(pair)

            with patch.object(server, "fetch_quote", side_effect=fetch):
                server.maybe_open()
        else:
            server.maybe_open()
        return h

    def check(self, demo):
        allowed = self.attempt(demo, -0.001)
        self.assertEqual(len(server.STATE["openPositions"]), 1)
        if demo:
            self.assertEqual(len(allowed.fake.posts("/api/v1/trade/order")), 1)
        for side in ("long", "short"):
            for delta in (0, 10, 100):
                with self.subTest(side=side, delta=delta):
                    h = self.attempt(demo, delta, side=side)
                    self.assertEqual(server.STATE["openPositions"], [])
                    sig = server.STATE["lastScan"][0]["granmago"]
                    self.assertFalse(server._signal_used(base.PAIR, side, sig["confirmMs"], sig["closeMs"]))
                    if demo:
                        self.assertEqual(h.fake.posts("/api/v1/trade/order"), [])

    def test_paper_signal_expires_at_next_confirmation_close(self):
        self.check(False)

    def test_demo_signal_expires_at_next_confirmation_close(self):
        self.check(True)

    def test_boundary_crossed_while_fetching_quote(self):
        for demo in (False, True):
            with self.subTest(demo=demo):
                h = self.attempt(demo, 1, cross_during_fetch=True)
                self.assertEqual(server.STATE["openPositions"], [])
                if demo:
                    self.assertEqual(h.fake.posts("/api/v1/trade/order"), [])

    def test_signal_uses_its_own_confirmation_period(self):
        # 12H research variant: still valid 8 h after the signal, expired at 12 h.
        boundary = (int(base.NOW) // H12 + 1) * H12
        sig = dict(closeMs=(boundary - H12) * 1000, confirmMs=H12 * 1000)
        h = self.harness()
        for now, expired in ((boundary - H4, False), (boundary - 1, False), (boundary, True)):
            self.set_time(h, now)
            self.assertEqual(server._granmago_signal_expired(sig), expired)
        self.assertFalse(server._granmago_signal_expired({"side": "long"}))
        self.assertFalse(server._granmago_signal_expired({"closeMs": 0, "confirmMs": H4 * 1000}))

        h = self.attempt(False, -1, period=H12)
        self.assertEqual(len(server.STATE["openPositions"]), 1)
        self.attempt(False, 0, period=H12)
        self.assertEqual(server.STATE["openPositions"], [])

    def test_saved_scan_is_not_executed_after_expiry_on_restart(self):
        h = self.harness()
        boundary = (int(base.NOW) // H4 + 1) * H4
        row = base.scan_row()
        row["granmago"]["closeMs"] = (boundary - H4) * 1000
        row["analyzedAtMs"] = int((boundary - 30) * 1000)
        server.STATE["lastScan"] = [row]
        h.restart({"TRADING_MODE": "paper"})
        self.set_time(h, boundary + 5)
        server.maybe_open()
        self.assertEqual(server.STATE["openPositions"], [])


if __name__ == "__main__":
    unittest.main()
