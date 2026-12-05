"""1.8.10: QA 05/12/2026.

Blofin object answers (GET query-apikey, position-mode, order-detail) with
code "0" but `data` that is not an object (a list, a string) or `ips` that is
not a list raised AttributeError/TypeError out of DemoTrader.prepare_account /
resolve_pending_intents. Both run in server.start_trading(), called unguarded
from main(): the whole add-on (panel, API, monitor of open positions) stopped
at startup and the supervisor restarted it in a loop. Besides, prepare_account
ran only at startup: one transient Blofin error at boot left demo entries
blocked (cuenta_no_preparada) until a manual restart.
"""
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "granmago"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import blofin_trading as bt  # noqa: E402
from fake_blofin import KEY, PASSPHRASE, SECRET, FakeBlofin  # noqa: E402
from test_blofin_trading import XMR  # noqa: E402

MALFORMED_OBJECT = {"list": [{"positionMode": "net_mode", "readOnly": 0, "ips": ["1.2.3.4"]}], "string": "ok"}


def answer(fake, handler, data):
    setattr(fake, handler, lambda p, b: {"code": "0", "msg": "success", "data": data})


class MalformedObjectAnswersTest(unittest.TestCase):
    def trader(self, fake):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        return bt.DemoTrader(bt.TradingConfig("demo", KEY, SECRET, PASSPHRASE, leverage=3), self.tmp.name,
                             transport=fake, sleep=lambda s: None,
                             instrument_meta=lambda inst, force=False: dict(XMR))

    def assert_not_prepared(self, trader, fake):
        self.assertFalse(trader.account_ready)
        self.assertFalse(trader.can_open())
        self.assertTrue(any(r.startswith("cuenta_no_preparada") and "parse" in r for r in trader.unsafe_reasons),
                        trader.unsafe_reasons)
        self.assertEqual(fake.posts("/api/v1/account/set-position-mode"), [])

    def test_query_apikey_not_an_object_is_cuenta_no_preparada(self):
        for name, data in dict(MALFORMED_OBJECT, ips_int={"readOnly": 0, "ips": 5}).items():
            with self.subTest(name):
                fake = FakeBlofin()
                answer(fake, "h_get_user_query_apikey", data)
                trader = self.trader(fake)
                self.assertFalse(trader.prepare_account())
                self.assert_not_prepared(trader, fake)

    def test_position_mode_not_an_object_is_cuenta_no_preparada(self):
        for name, data in MALFORMED_OBJECT.items():
            with self.subTest(name):
                fake = FakeBlofin()
                answer(fake, "h_get_account_position_mode", data)
                trader = self.trader(fake)
                self.assertFalse(trader.prepare_account())
                self.assert_not_prepared(trader, fake)

    def test_order_detail_not_an_object_leaves_the_intent_unresolved(self):
        for name, data in dict(MALFORMED_OBJECT, list=[{"state": "filled", "filledSize": "48"}]).items():
            with self.subTest(name):
                fake = FakeBlofin()
                trader = self.trader(fake)
                trader.intents.append({"clientOrderId": "gmeXMR1", "kind": "entry", "status": "pending",
                                       "pair": "XMR-USDT"})
                answer(fake, "h_get_trade_order_detail", data)
                self.assertEqual(trader.resolve_pending_intents(), ["gmeXMR1"])
                self.assertIn("intenciones_sin_resolver", trader.unsafe_reasons)
                with self.assertRaises(bt.BlofinError):
                    trader.order_detail("XMR-USDT", cid="gmeXMR1")

    def test_well_formed_answers_unchanged(self):
        fake = FakeBlofin()
        trader = self.trader(fake)
        self.assertTrue(trader.prepare_account())
        self.assertTrue(trader.can_open())
        self.assertEqual(trader.key_info["ips"], ["203.0.113.7"])
        self.assertIsNone(trader.order_detail("XMR-USDT", cid="nope"))  # 404 = absent, as before


import test_blofin_only as base  # noqa: E402  (sets DATA_DIR, imports server)

server = base.server
DEMO_ENV = {"TRADING_MODE": "demo", "BLOFIN_API_KEY": KEY, "BLOFIN_API_SECRET": SECRET,
            "BLOFIN_API_PASSPHRASE": PASSPHRASE, "LEVERAGE": "3"}


class _NoThread:
    def __init__(self, *a, **k):
        pass

    def start(self):
        pass


class ServerStartupTest(unittest.TestCase):
    http = base.BlofinOnlyTest.http

    def setUp(self):
        base.BlofinOnlyTest.setUp(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.data = patch.object(server, "DATA_DIR", Path(self.tmp.name))
        self.data.start()
        self.fake = FakeBlofin()

    def tearDown(self):
        server.init_trading({})  # back to paper
        self.data.stop()
        base.BlofinOnlyTest.tearDown(self)
        self.tmp.cleanup()

    def run_main(self):
        served = []
        orig = server.init_trading
        waitress = types.ModuleType("waitress")
        waitress.serve = lambda app, **kw: served.append(kw)
        with patch.object(server, "init_trading",
                          lambda environ=None, transport=None, sleep=None: orig(DEMO_ENV, transport=self.fake,
                                                                                 sleep=lambda s: None)), \
                patch.object(server, "init_market_regime", lambda *a, **k: None), \
                patch.object(server, "configure_fiscal_export",
                             lambda *a, **k: {"dir": self.tmp.name, "timeout": 1, "minutes": 0}), \
                patch.object(server, "save_state", lambda *a, **k: None), \
                patch.object(server.threading, "Thread", _NoThread), \
                patch.dict(sys.modules, waitress=waitress):
            server.main()
        return served

    def test_malformed_position_mode_does_not_stop_the_add_on(self):
        answer(self.fake, "h_get_account_position_mode", [{"positionMode": "net_mode"}])
        served = self.run_main()
        self.assertEqual(len(served), 1, "the HTTP server must start")
        self.assertFalse(server.TRADER.can_open())
        self.assertTrue(any(r.startswith("cuenta_no_preparada") for r in server.TRADER.unsafe_reasons),
                        server.TRADER.unsafe_reasons)

    def test_unexpected_startup_error_is_unsafe_not_fatal(self):
        with patch.object(server, "start_trading", side_effect=RuntimeError("boom")):
            served = self.run_main()
        self.assertEqual(len(served), 1)
        self.assertFalse(server.TRADER.safe)
        self.assertIn("arranque_trading: RuntimeError", server.TRADER.unsafe_reasons)

    def test_prepare_account_retried_after_transient_boot_error(self):
        self.assertEqual(server.init_trading(DEMO_ENV, transport=self.fake, sleep=lambda s: None), "demo")
        good = self.fake.h_get_user_query_apikey
        self.fake.h_get_user_query_apikey = lambda p, b: {"code": "500", "msg": "Server internal error"}
        server.start_trading()
        self.assertFalse(server.TRADER.account_ready)
        self.assertFalse(server.TRADER.can_open())
        self.fake.h_get_user_query_apikey = good
        server.trading_cycle(force_reconcile=True)
        self.assertTrue(server.TRADER.account_ready)
        self.assertTrue(server.TRADER.can_open(), server.TRADER.status())
        self.assertFalse([r for r in server.TRADER.unsafe_reasons if r.startswith("cuenta_")])


if __name__ == "__main__":
    unittest.main()
