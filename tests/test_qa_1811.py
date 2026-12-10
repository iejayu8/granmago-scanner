"""1.8.11: QA 09/12/2026.

1.8.10 retries DemoTrader.prepare_account() on every reconcile (60 s) while the
account is not ready, but a successful retry only cleared the "cuenta_*"
reasons. The other reasons that prepare_account sets itself stayed forever:

- "reloj_desfasado_<skew>s": besides, every retry with a slightly different
  skew appended a NEW reason (and a new error alert): unsafe_reasons grew
  without bound (~1440 entries a day) while the clock was off. Once the clock
  was fine again, the account was prepared but can_open() stayed False and
  health red until a manual restart.
- "position_mode_no_net_con_posiciones" (the user closes the positions so the
  add-on can switch to net_mode) and "api_key_solo_lectura" (the key's
  permissions are fixed on Blofin): same, blocked until a restart.
"""
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "granmago"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import blofin_trading as bt  # noqa: E402
from fake_blofin import KEY, PASSPHRASE, SECRET, FakeBlofin  # noqa: E402
from test_blofin_trading import XMR  # noqa: E402


class SkewedTransport:
    """FakeBlofin whose Date header is `offset` seconds behind the box clock."""

    def __init__(self, fake):
        self.fake = fake
        self.offset = 0.0

    def __call__(self, *a, **k):
        status, data, _ = self.fake(*a, **k)
        return status, data, time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime(time.time() - self.offset))


def skew_reasons(trader):
    return [r for r in trader.unsafe_reasons if r.startswith("reloj_desfasado")]


class PrepareAccountRecoveryTest(unittest.TestCase):
    def trader(self, transport):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        return bt.DemoTrader(bt.TradingConfig("demo", KEY, SECRET, PASSPHRASE, leverage=3), self.tmp.name,
                             transport=transport, sleep=lambda s: None,
                             instrument_meta=lambda inst, force=False: dict(XMR))

    def test_clock_skew_is_one_reason_and_clears_when_the_clock_is_fine(self):
        tr = SkewedTransport(FakeBlofin())
        trader = self.trader(tr)
        for offset in (6, 7, 8, 9, 10, 11):
            tr.offset = offset
            self.assertFalse(trader.prepare_account())
        self.assertEqual(len(skew_reasons(trader)), 1, trader.unsafe_reasons)
        self.assertEqual(len([a for a in trader.alerts if "reloj_desfasado" in a["msg"]]), 1, list(trader.alerts))
        self.assertFalse(trader.can_open())
        tr.offset = 0
        self.assertTrue(trader.prepare_account())
        self.assertEqual(skew_reasons(trader), [])
        self.assertTrue(trader.can_open(), trader.status())

    def test_position_mode_reason_clears_after_the_positions_are_closed(self):
        fake = FakeBlofin(position_mode="long_short_mode")
        fake.positions["XMR-USDT"] = {"positions": 48.0, "averagePrice": 400.0}
        trader = self.trader(fake)
        self.assertFalse(trader.prepare_account())
        self.assertIn("position_mode_no_net_con_posiciones", trader.unsafe_reasons)
        fake.positions["XMR-USDT"]["positions"] = 0.0
        self.assertTrue(trader.prepare_account())
        self.assertEqual(fake.position_mode, "net_mode")
        self.assertTrue(trader.can_open(), trader.status())

    def test_read_only_reason_clears_once_the_key_can_trade(self):
        fake = FakeBlofin()
        fake.read_only = 1
        trader = self.trader(fake)
        self.assertFalse(trader.prepare_account())
        self.assertIn("api_key_solo_lectura", trader.unsafe_reasons)
        fake.read_only = 0
        self.assertTrue(trader.prepare_account())
        self.assertTrue(trader.can_open(), trader.status())

    def test_other_reasons_are_kept(self):
        trader = self.trader(FakeBlofin())
        trader.mark_unsafe("intenciones_sin_resolver")
        self.assertTrue(trader.prepare_account())
        self.assertEqual(trader.unsafe_reasons, ["intenciones_sin_resolver"])
        self.assertFalse(trader.can_open())


import test_blofin_only as base  # noqa: E402  (sets DATA_DIR, imports server)

server = base.server
DEMO_ENV = {"TRADING_MODE": "demo", "BLOFIN_API_KEY": KEY, "BLOFIN_API_SECRET": SECRET,
            "BLOFIN_API_PASSPHRASE": PASSPHRASE, "LEVERAGE": "3"}


class ServerRetryTest(unittest.TestCase):
    http = base.BlofinOnlyTest.http

    def setUp(self):
        base.BlofinOnlyTest.setUp(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.data = patch.object(server, "DATA_DIR", Path(self.tmp.name))
        self.data.start()

    def tearDown(self):
        server.init_trading({})  # back to paper
        self.data.stop()
        base.BlofinOnlyTest.tearDown(self)
        self.tmp.cleanup()

    def test_skewed_clock_at_boot_recovers_through_the_reconcile_retry(self):
        tr = SkewedTransport(FakeBlofin())
        tr.offset = 8
        self.assertEqual(server.init_trading(DEMO_ENV, transport=tr, sleep=lambda s: None), "demo")
        server.start_trading()
        for offset in (8.5, 9, 9.5, 10):
            tr.offset = offset
            server.trading_cycle(force_reconcile=True)
        self.assertEqual(len(skew_reasons(server.TRADER)), 1, server.TRADER.unsafe_reasons)
        self.assertFalse(server.health()["ok"])
        tr.offset = 0
        server.trading_cycle(force_reconcile=True)
        self.assertTrue(server.TRADER.can_open(), server.TRADER.status())
        self.assertEqual(server.TRADER.unsafe_reasons, [])


if __name__ == "__main__":
    unittest.main()
