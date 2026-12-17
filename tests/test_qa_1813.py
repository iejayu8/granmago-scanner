"""1.8.13: QA 17/12/2026.

1. POST /api/start applied the body's riskPct/leverage in DEMO, although risk
   and leverage come only from the add-on options there (/api/settings answers
   409 and the panel disables both inputs). The panel sends them with every
   Start, so the demo sizing (risk) and the notional room (leverage) changed
   until the next restart while the exchange kept the option leverage.
2. An add-on leverage option that is not in the panel's selector (1/2/3/5),
   e.g. 4 or 10, left the <select> empty: Start, Reset and the settings change
   sent leverage 0 and the server turned it into 1x; a risk option outside the
   panel range (0.25 %) was clamped to 0.5 % on every Start. leverage Infinity
   answered 500 (OverflowError).
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_demo_server as demo_base  # noqa: E402
from test_panel_contract import INDEX, _jsdom_env  # noqa: E402

server = demo_base.server


class _DemoHarness(unittest.TestCase):
    """DemoServerTest's fixtures without re-running its tests."""
    http = demo_base.DemoServerTest.http
    setUp = demo_base.DemoServerTest.setUp
    tearDown = demo_base.DemoServerTest.tearDown
    demo = demo_base.DemoServerTest.demo


class DemoStartKeepsOptionsTest(_DemoHarness):
    def test_start_in_demo_does_not_change_risk_or_leverage(self):
        self.demo()
        server.STATE["running"] = False
        before = (server.STATE["settings"]["riskPct"], server.STATE["settings"]["leverage"])
        r = self.client.post("/api/start", json={"riskPct": 5, "leverage": 1, "initialBalance": 10000})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(server.STATE["running"])
        self.assertEqual((server.STATE["settings"]["riskPct"], server.STATE["settings"]["leverage"]), before)
        self.assertEqual(server.TRADER.config.leverage, server._leverage())
        self.assertEqual(self.client.post("/api/settings", json={"leverage": 1}).status_code, 409)


class PaperOptionValuesTest(_DemoHarness):
    def setUp(self):
        super().setUp()
        server.STATE["settings"].update(riskPct=0.25, leverage=10)

    def settings(self):
        return server.STATE["settings"]["riskPct"], server.STATE["settings"]["leverage"]

    def test_echoed_option_values_and_invalid_leverage_are_kept(self):
        for body in ({"riskPct": 0.25, "leverage": 0}, {"riskPct": 0.25, "leverage": 10}, {"leverage": -3}):
            r = self.client.post("/api/start", json=body)
            self.assertEqual(r.status_code, 200, body)
            self.assertEqual(self.settings(), (0.25, 10), body)
        for raw in (b'{"leverage": Infinity}', b'{"riskPct": Infinity}', b'{"riskPct": NaN}', b'[1, 2]'):
            r = self.client.post("/api/settings", data=raw, content_type="application/json")
            self.assertEqual(r.status_code, 200, raw)
            self.assertEqual(self.settings(), (0.25, 10), raw)

    def test_real_panel_changes_still_apply_with_panel_limits(self):
        self.client.post("/api/settings", json={"riskPct": 2, "leverage": 5})
        self.assertEqual(self.settings(), (2.0, 5))
        self.client.post("/api/settings", json={"riskPct": 9, "leverage": 20})
        self.assertEqual(self.settings(), (5.0, 10))


class PanelLeverageOptionTest(unittest.TestCase):
    PROBE = r"""
const fs = require("fs"); const { JSDOM } = require("jsdom");
const html = fs.readFileSync(process.argv[2], "utf8").replace(/__INGRESS__/g, "");
const snap = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
(async () => {
  const dom = new JSDOM(html, { runScripts: "dangerously", url: "http://localhost/", beforeParse(w) {
    w.fetch = async () => ({ ok: true, status: 200, json: async () => snap }); w.setInterval = () => 0; } });
  await new Promise((r) => setTimeout(r, 30));
  dom.window.render(snap);
  process.stdout.write(JSON.stringify(dom.window.payload()));
  dom.window.close();
})();
"""

    def test_option_leverage_outside_selector_is_sent_back(self):
        node, env = _jsdom_env()
        if not node:
            self.fail("node/jsdom no disponibles (render headless omitido)")
        snap = json.loads(json.dumps(server.public_state()))
        snap["settings"].update(leverage=10, riskPct=0.25)
        with tempfile.TemporaryDirectory() as tmp:
            probe, path = Path(tmp) / "probe.js", Path(tmp) / "snap.json"
            probe.write_text(self.PROBE, encoding="utf-8")
            path.write_text(json.dumps(snap), encoding="utf-8")
            out = subprocess.run([node, str(probe), str(INDEX), str(path)], capture_output=True, text=True,
                                 env=env, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr[-500:])
        payload = json.loads(out.stdout)
        self.assertEqual(payload["leverage"], 10)
        self.assertEqual(payload["riskPct"], 0.25)


if __name__ == "__main__":
    unittest.main()
