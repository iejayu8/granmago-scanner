"""1.8.12: QA 13/12/2026.

1. requests_transport() only turned requests.Timeout / ConnectionError into
   AmbiguousResult. A response body cut mid-read (requests raises
   ChunkedEncodingError "Connection broken: IncompleteRead", reproduced below
   with a local socket) or a ContentDecodingError escaped as a raw exception:
   - POST /trade/order: Blofin already had the order, but open_position did not
     look it up by clientOrderId; the intent stayed "pending", server marked
     error_entrada and the real position was missing from the local book.
   - GET /account/positions in reconcile(): no report and no
     reconciliacion_fallida, the trader stayed "safe" while the reconcile
     (SL check on the exchange) aborted every cycle.
2. main() marks "arranque_trading: <type>" when start_trading() raises, and
   nothing ever cleared it: entries stayed blocked until a manual restart even
   after the 1.8.10 prepare_account retry succeeded.
"""
import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "granmago"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import blofin_trading as bt  # noqa: E402
from fake_blofin import KEY, PASSPHRASE, SECRET, FakeBlofin  # noqa: E402
from test_blofin_trading import XMR, plan  # noqa: E402


class _Resp:
    def __init__(self, status, body, date):
        self.status_code, self._body, self.headers = status, body, {"Date": date}

    def json(self):
        return self._body


def fake_session(fake, broken_paths):
    """requests.Session.request backed by FakeBlofin; the request reaches the
    fake (it acts on it) and then the body read fails for `broken_paths`."""
    def request(self, method, url, headers=None, data=None, timeout=None, allow_redirects=True):
        status, body, date = fake(method, url, headers, data, timeout)
        if url.split("?")[0].endswith(tuple(broken_paths)):
            broken_paths.discard(next(p for p in broken_paths if url.split("?")[0].endswith(p)))
            raise requests.exceptions.ChunkedEncodingError("Connection broken: IncompleteRead(15 bytes read)")
        return _Resp(status, body, date)
    return request


class TruncatedBodyTest(unittest.TestCase):
    def test_body_cut_mid_read_is_ambiguous(self):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        self.addCleanup(srv.close)

        def serve():
            conn, _ = srv.accept()
            conn.recv(65536)
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 200\r\n\r\n{\"code\":\"0\",\"da")
            conn.close()
        threading.Thread(target=serve, daemon=True).start()
        call = bt.requests_transport()
        with self.assertRaises(bt.AmbiguousResult) as ctx:
            call("POST", "http://127.0.0.1:%d/api/v1/trade/order" % srv.getsockname()[1], {}, "{}", (2, 2))
        self.assertIn("ChunkedEncodingError", str(ctx.exception))

    def trader(self, fake):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        return bt.DemoTrader(bt.TradingConfig("demo", KEY, SECRET, PASSPHRASE, leverage=3), self.tmp.name,
                             transport=bt.requests_transport(), sleep=lambda s: None,
                             instrument_meta=lambda inst, force=False: dict(XMR))

    def test_order_whose_answer_is_cut_is_looked_up_not_lost(self):
        fake = FakeBlofin()
        broken = set()
        with patch.object(requests.Session, "request", fake_session(fake, broken)):
            trader = self.trader(fake)
            self.assertTrue(trader.prepare_account())
            broken.add("/api/v1/trade/order")
            fill = trader.open_position(plan())
        self.assertIsNotNone(fill)
        self.assertEqual(len(fake.posts("/api/v1/trade/order")), 1)  # no blind resend
        lookups = [c for c in fake.calls if c[1] == "/api/v1/trade/order-detail"]
        self.assertEqual(lookups[0][2]["clientOrderId"], fill["clientOrderId"])
        self.assertEqual(fill["contracts"], 48.0)

    def test_positions_cut_mid_read_fails_the_reconcile(self):
        fake = FakeBlofin()
        broken = set()
        with patch.object(requests.Session, "request", fake_session(fake, broken)):
            trader = self.trader(fake)
            self.assertTrue(trader.prepare_account())
            broken.add("/api/v1/account/positions")
            report = trader.reconcile([])
        self.assertFalse(report["ok"])
        self.assertIn("reconciliacion_fallida", trader.unsafe_reasons)
        self.assertFalse(trader.can_open())


import test_blofin_only as base  # noqa: E402  (sets DATA_DIR, imports server)

server = base.server
DEMO_ENV = {"TRADING_MODE": "demo", "BLOFIN_API_KEY": KEY, "BLOFIN_API_SECRET": SECRET,
            "BLOFIN_API_PASSPHRASE": PASSPHRASE, "LEVERAGE": "3"}


class StartupErrorRecoveryTest(unittest.TestCase):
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

    def boot_with_raw_error(self):
        self.assertEqual(server.init_trading(DEMO_ENV, transport=self.fake, sleep=lambda s: None), "demo")
        good = server.TRADER.prepare_account
        calls = []

        def once(*a, **k):
            if not calls:
                calls.append(1)
                raise RuntimeError("boom")
            return good(*a, **k)
        server.TRADER.prepare_account = once
        server.start_trading_guarded()
        self.assertIn("arranque_trading: RuntimeError", server.TRADER.unsafe_reasons)
        self.assertFalse(server.TRADER.can_open())

    def test_arranque_trading_clears_once_the_cycle_redoes_the_startup(self):
        self.boot_with_raw_error()
        server.trading_cycle(force_reconcile=True)
        self.assertTrue(server.TRADER.account_ready)
        self.assertFalse([r for r in server.TRADER.unsafe_reasons if r.startswith("arranque_trading")])
        self.assertTrue(server.TRADER.can_open(), server.TRADER.status())

    def test_pending_entry_skipped_at_boot_is_resolved_and_still_blocks(self):
        # An entry intent left pending by the previous run with a real fill on
        # Blofin: the boot error skipped resolve_pending_intents; the retry runs
        # it and its own reason keeps entries blocked.
        self.assertEqual(server.init_trading(DEMO_ENV, transport=self.fake, sleep=lambda s: None), "demo")
        cid = "gmeQA1812pending"
        server.TRADER.intents.append({"clientOrderId": cid, "kind": "entry", "status": "pending",
                                      "pair": "XMR-USDT", "side": "long", "size": "48"})
        self.fake.orders["9001"] = dict(orderId="9001", clientOrderId=cid, instId="XMR-USDT", state="filled",
                                        filledSize="48", averagePrice="613.76", fee="-0.1", side="buy",
                                        createTime="1", updateTime="1")
        with patch.object(server.TRADER, "resolve_pending_intents", side_effect=RuntimeError("boom")):
            server.start_trading_guarded()
        self.assertIn("arranque_trading: RuntimeError", server.TRADER.unsafe_reasons)
        server.trading_cycle(force_reconcile=True)
        self.assertFalse([r for r in server.TRADER.unsafe_reasons if r.startswith("arranque_trading")])
        self.assertIn("intenciones_sin_resolver", server.TRADER.unsafe_reasons)
        self.assertFalse(server.TRADER.can_open())


if __name__ == "__main__":
    unittest.main()
