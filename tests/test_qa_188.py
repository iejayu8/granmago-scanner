"""1.8.8: QA 01/12/2026.

1) Malformed Blofin list answers (code "0" but `data` not a list of objects) in
   GET orders-tpsl-pending / orders-pending made DemoTrader.reconcile raise
   AttributeError: no report, no "reconciliacion_fallida", the trader stayed
   safe and kept opening while the missing-SL check never ran. GET
   account/positions answering an object was read as "no positions" (every
   local position "missingOnExchange"; close_position reported "closed";
   prepare_account could switch the position mode).
2) With trading blocked (demo without keys, or live) the market-regime and
   signal_events log labelled its rows "paper".
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "granmago"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import blofin_trading as bt  # noqa: E402
from fake_blofin import KEY, PASSPHRASE, SECRET, FakeBlofin  # noqa: E402
from test_blofin_trading import XMR, plan  # noqa: E402

LOCAL = [{"pair": "XMR-USDT", "side": "long", "contracts": 48}]
MALFORMED = {
    "object": {"tpslId": "1", "instId": "XMR-USDT"},
    "null item": [None],
    "string item": ["XMR-USDT"],
}


class MalformedListAnswersTest(unittest.TestCase):
    def setUp(self):
        if getattr(self, "tmp", None) is not None:  # fresh trader per subTest
            self.tmp.cleanup()
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = FakeBlofin()
        self.trader = bt.DemoTrader(bt.TradingConfig("demo", KEY, SECRET, PASSPHRASE, leverage=3), self.tmp.name,
                                    transport=self.fake, sleep=lambda s: None,
                                    instrument_meta=lambda inst, force=False: dict(XMR))

    def tearDown(self):
        self.tmp.cleanup()

    def answer(self, handler, data):
        setattr(self.fake, handler, lambda p, b: {"code": "0", "msg": "success", "data": data})

    def assert_failed_reconcile(self, report):
        self.assertFalse(report["ok"])
        self.assertIn("code=parse", report["error"])
        self.assertEqual(report["missingOnExchange"], [])
        self.assertFalse(self.trader.safe)
        self.assertIn("reconciliacion_fallida", self.trader.unsafe_reasons)
        self.assertFalse(self.trader.can_open())
        self.assertIsNotNone(self.trader.last_reconcile)

    def test_malformed_tpsl_list_marks_reconcile_failed(self):
        for name, data in MALFORMED.items():
            with self.subTest(name):
                self.setUp()
                self.answer("h_get_trade_orders_tpsl_pending", data)
                self.assert_failed_reconcile(self.trader.reconcile(LOCAL))

    def test_malformed_pending_orders_marks_reconcile_failed(self):
        for name, data in MALFORMED.items():
            with self.subTest(name):
                self.setUp()
                self.answer("h_get_trade_orders_pending", data)
                self.assert_failed_reconcile(self.trader.reconcile(LOCAL))

    def test_positions_object_is_unreadable_not_empty(self):
        for name, data in dict(MALFORMED, object={"instId": "XMR-USDT", "positions": "48"}).items():
            with self.subTest(name):
                self.setUp()
                self.answer("h_get_account_positions", data)
                self.assert_failed_reconcile(self.trader.reconcile(LOCAL))

    def test_good_reconcile_clears_the_failure(self):
        good = self.fake.h_get_trade_orders_tpsl_pending
        self.answer("h_get_trade_orders_tpsl_pending", {"x": 1})
        self.trader.reconcile([])
        self.assertFalse(self.trader.safe)
        self.fake.h_get_trade_orders_tpsl_pending = good
        self.assertTrue(self.trader.reconcile([])["ok"])
        self.assertTrue(self.trader.safe)

    def test_empty_answers_are_still_empty(self):
        for data in (None, []):
            self.answer("h_get_trade_orders_tpsl_pending", data)
            self.answer("h_get_trade_orders_pending", data)
            self.answer("h_get_account_positions", data)
            self.assertEqual(self.trader.positions(), {})
            self.assertEqual(self.trader.active_tpsl(), [])
            self.assertEqual(self.trader.pending_orders(), [])

    def test_close_with_unreadable_positions_is_not_done(self):
        self.trader.prepare_account()
        fill = self.trader.open_position(plan())
        self.assertIsNotNone(fill)
        self.answer("h_get_account_positions", {"instId": "XMR-USDT"})
        self.assertFalse(self.trader.close_position("XMR-USDT", "manual", fill["clientOrderId"]))
        self.assertTrue(any("posiciones ilegibles" in a["msg"] for a in self.trader.alerts))

    def test_entry_with_malformed_tpsl_list_never_raises(self):
        # The attached SL cannot be confirmed: ensure_protection's fail-closed path
        # (close at market) instead of an AttributeError escaping open_position.
        self.trader.prepare_account()
        self.fake.ignore_attached = True
        self.answer("h_get_trade_orders_tpsl_pending", [None])
        self.assertIsNone(self.trader.open_position(plan()))
        self.assertTrue(self.fake.posts("/api/v1/trade/close-position"))

    def test_prepare_account_with_unreadable_positions_does_not_switch_mode(self):
        for data in ({"instId": "XMR-USDT", "positions": "48"}, ["XMR-USDT"]):
            with self.subTest(data=data):
                self.setUp()
                self.answer("h_get_account_positions", data)
                self.assertFalse(self.trader.prepare_account())
                self.assertFalse(self.fake.posts("/api/v1/account/set-position-mode"))
                self.assertTrue(any(r.startswith("cuenta_no_preparada") for r in self.trader.unsafe_reasons))


class BlockedRegimeModeTest(unittest.TestCase):
    def test_blocked_mode_labels_rows_with_the_configured_mode(self):
        import test_blofin_only as base
        server = base.server
        cases = (("demo", "demo"), ("live", "real"), ("paper", "paper"), ("", "paper"))
        for configured, label in cases:
            with self.subTest(configured=configured), \
                    patch.object(server, "TRADING_ERROR", "bloqueado"), \
                    patch.object(server, "TRADING_CONFIG", None), \
                    patch.dict(os.environ, {"TRADING_MODE": configured}):
                self.assertEqual(server.trading_mode(), "blocked")
                self.assertEqual(server._regime_mode(), label)

    def test_unblocked_modes_unchanged(self):
        import test_blofin_only as base
        server = base.server
        with patch.object(server, "TRADING_ERROR", None), patch.object(server, "TRADING_CONFIG", None):
            self.assertEqual(server._regime_mode(), "paper")


if __name__ == "__main__":
    unittest.main()
