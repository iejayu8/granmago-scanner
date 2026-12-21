"""1.8.14: QA 21/12/2026. Non-object JSON bodies never answer 500 and JSON
booleans are not accepted as numbers."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_qa_1813 import _DemoHarness, server  # noqa: E402

RAW = (b'[1]', b'["enabled"]', b'["pair"]', b'1', b'"x"', b'null', b'true')


class NonObjectBodyTest(_DemoHarness):
    def post(self, path, raw):
        return self.client.post(path, data=raw, content_type="application/json")

    def test_paper_endpoints_never_500(self):
        server.STATE["running"] = False
        for raw in RAW:
            self.assertEqual(self.post("/api/reset", raw).status_code, 200, raw)
            self.assertEqual(server.STATE["balance"], server.STATE["initialBalance"])
            self.assertEqual(self.post("/api/settings", raw).status_code, 200, raw)
            r = self.post("/api/kill_switch", raw)
            self.assertEqual(r.status_code, 400, raw)
            self.assertEqual(r.get_json()["error"], "falta_enabled")
            r = self.post("/api/close_position", raw)
            self.assertIn(r.status_code, (400, 409), raw)
            self.assertEqual(self.post("/api/start", raw).status_code, 200, raw)
            server.STATE["running"] = False


class BooleanNumberTest(_DemoHarness):
    def test_booleans_rejected_numbers_and_strings_accepted(self):
        server.STATE["running"] = False
        bal = server.STATE["balance"]
        lev = server.STATE["settings"]["leverage"]
        for path in ("/api/start", "/api/settings", "/api/reset"):
            for key in ("initialBalance", "riskPct", "leverage"):
                for val in (True, False):
                    r = self.client.post(path, json={key: val})
                    self.assertEqual(r.status_code, 400, (path, key, val))
                    body = r.get_json()
                    self.assertEqual((body["error"], body["field"]), ("valor_no_numerico", key))
        self.assertFalse(server.STATE["running"])
        self.assertEqual(server.STATE["balance"], bal)
        self.assertEqual(server.STATE["settings"]["leverage"], lev)
        self.assertEqual(self.client.post("/api/settings", json={"leverage": "3"}).status_code, 200)
        self.assertEqual(server.STATE["settings"]["leverage"], 3)
        self.assertEqual(self.client.post("/api/settings", json={"leverage": 2}).status_code, 200)
        self.assertEqual(server.STATE["settings"]["leverage"], 2)
        self.assertEqual(self.client.post("/api/reset", json={"initialBalance": "2500"}).status_code, 200)
        self.assertEqual(server.STATE["balance"], 2500.0)


if __name__ == "__main__":
    unittest.main()
