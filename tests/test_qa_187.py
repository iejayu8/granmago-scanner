"""1.8.7: QA 29/11/2026.

Right after a boundary Blofin can leave the just-closed candle out, or serve it
provisional (confirm "0", dropped since 1.8.6), for a few seconds. Each series
(4H, 1D, 1W) is a separate request, so at 00:00 UTC the scan could get a
confirmed 4H close and a daily series without yesterday's candle. The course
signal was then computed with yesterday's daily trend and pivots. Real Blofin
candles (public GET, 29/11/2026):

* BNB-USDT 24/10/2026 00:00 UTC: complete data, no signal; daily without the
  just-closed day, a SHORT B (spurious entry).
* BCH-USDT 06/11/2026 00:00 UTC: complete data, SHORT A; daily without the
  just-closed day, nothing. Deferring must not lose it on the next scan.

A provisional/missing 4H close also turned the previous bar (4 h old) into the
"just closed" one. Now the signal waits for the next scan (90 s), only inside
CANDLE_CLOSE_GRACE_SECONDS after the boundary.
"""
import gzip
import os
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_blofin_only as base  # noqa: E402

server = base.server
import granmago_strategy as g  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def load(name):
    with gzip.open(FIXTURES / name, "rt") as fh:
        return json.load(fh)


class CrossTimeframeBoundaryTest(unittest.TestCase):
    http = base.BlofinOnlyTest.http
    tearDown = base.BlofinOnlyTest.tearDown

    def setUp(self):
        base.BlofinOnlyTest.setUp(self)
        server.STATE["settings"]["strategy"] = "granmago"
        # 1.8.16: minRR is the add-on option granmago_min_rr; these fixtures check the candle
        # boundary, not minRR, so the option is set to 0 through the runtime options path.
        self._saved_min_rr = os.environ.get("GRANMAGO_MIN_RR")
        os.environ["GRANMAGO_MIN_RR"] = "0"
        server._apply_runtime_options(server.STATE["settings"])

    def tearDown(self):
        if self._saved_min_rr is None:
            os.environ.pop("GRANMAGO_MIN_RR", None)
        else:
            os.environ["GRANMAGO_MIN_RR"] = self._saved_min_rr
        base.BlofinOnlyTest.tearDown(self)

    def scan(self, fx, at_s=5, drop=(), provisional=()):
        """analyze_pair at boundary + at_s with Blofin's raw rows. drop/provisional:
        bars whose just-closed candle is missing / still confirm "0"."""
        D = fx["boundaryMs"]
        span = {"4H": g.H4_MS, "1D": g.DAY_MS}
        bars = {}
        for bar, rows in fx["bars"].items():
            rows = [list(r) for r in rows]
            if bar in span:
                just_closed = D - span[bar]
                if bar in drop:
                    rows = [r for r in rows if int(r[0]) != just_closed]
                for r in rows:
                    if bar in provisional and int(r[0]) == just_closed:
                        r[8] = "0"
            bars[bar] = rows
        server._clock = lambda: D / 1000 + at_s

        def fetch_json(url):
            return {"code": "0", "data": bars[url.split("bar=")[1].split("&")[0]]}

        with patch.object(server, "fetch_json", fetch_json):
            row = server.analyze_pair(fx["pair"])
        sig = row.get("granmago")
        return sig and (sig["side"], sig["setup"], sig["closeMs"])

    def test_bnb_daily_not_published_yet_no_spurious_signal(self):
        fx = load("candles_bnb_20261024.json.gz")
        self.assertIsNone(self.scan(fx))  # complete data: no entry
        self.assertIsNone(self.scan(fx, provisional=("1D",)))  # was SHORT B
        self.assertIsNone(self.scan(fx, drop=("1D",)))  # was SHORT B

    def test_bch_signal_waits_and_is_not_lost(self):
        fx = load("candles_bch_20261106.json.gz")
        D = fx["boundaryMs"]
        self.assertEqual(self.scan(fx), ("short", "A", D))
        self.assertIsNone(self.scan(fx, provisional=("1D",)))
        self.assertEqual(self.scan(fx, at_s=95), ("short", "A", D))  # next scan, daily confirmed

    def test_previous_4h_bar_is_not_presented_as_just_closed(self):
        fx = load("candles_bnb_20261024.json.gz")
        self.assertIsNone(self.scan(fx, provisional=("4H",)))  # was SHORT A of the 20:00 close
        self.assertIsNone(self.scan(fx, drop=("4H",)))

    def test_outside_grace_behaves_as_before(self):
        fx = load("candles_bnb_20261024.json.gz")
        at = server.CANDLE_CLOSE_GRACE_SECONDS + 60
        self.assertEqual(self.scan(fx, at_s=at, drop=("1D",))[:2], ("short", "B"))


class LastCloseMissingTest(unittest.TestCase):
    def test_week_boundary_is_monday_utc(self):
        monday = 1795392000000  # 2026-11-23 00:00 UTC, a Blofin 1W open
        week = [{"ts": monday - 2 * g.WEEK_MS}]
        off = server.WEEK_OPEN_OFFSET_MS
        self.assertTrue(server._last_close_missing(week, g.WEEK_MS, monday + 5000, off))
        week.append({"ts": monday - g.WEEK_MS})
        self.assertFalse(server._last_close_missing(week, g.WEEK_MS, monday + 5000, off))
        # Thursday 00:00 UTC (epoch alignment) is not a week boundary
        self.assertFalse(server._last_close_missing(week, g.WEEK_MS, monday + 3 * g.DAY_MS + 5000, off))

    def test_grace_and_malformed(self):
        D = 100 * g.DAY_MS
        self.assertTrue(server._last_close_missing([], g.DAY_MS, D + 1000))
        self.assertTrue(server._last_close_missing([{"ts": "x"}], g.DAY_MS, D + 1000))
        self.assertFalse(server._last_close_missing([], g.DAY_MS, D + (server.CANDLE_CLOSE_GRACE_SECONDS + 1) * 1000))


if __name__ == "__main__":
    unittest.main()
