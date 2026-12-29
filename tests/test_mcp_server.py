import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tests.helpers import LINKS, TOOLS, settings
import mcp_server
import mcp_tools


def rpc(*lines):
    """Send raw lines to a real server process; returns its replies."""
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "mcp_server.py")], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    return [json.loads(line) for line in r.stdout.splitlines()]


def hello(version):
    return json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": version}})


class ProtocolTest(unittest.TestCase):
    def test_version_negotiation(self):
        for asked, want in (("2024-11-05", "2024-11-05"), ("2025-11-25", "2025-11-25"), ("2099-01-01", "2025-11-25")):
            self.assertEqual(rpc(hello(asked))[0]["result"]["protocolVersion"], want)

    def test_bad_lines_do_not_stop_the_server(self):
        replies = rpc("not json", "[]", "5", json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}))
        self.assertEqual(replies[-1], {"jsonrpc": "2.0", "id": 2, "result": {}})

    def test_every_tool_has_hints(self):
        for p in ("flow", "vizcom"):
            tools = {t["name"]: t for t in mcp_tools.tools(p)}
            self.assertEqual(len(tools), 8)
            self.assertTrue(tools["get_credits"]["annotations"]["readOnlyHint"])
            self.assertFalse(tools["generate_video"]["annotations"]["readOnlyHint"])


class ApprovalTest(unittest.TestCase):
    """The Vizcom lock: real --dry-run prices, and a stand-in for anything that would submit."""

    def call(self, name, **args):
        real, self.submitted = mcp_server.run_cli, []

        def run(cmd, **kw):
            if "--dry-run" not in cmd:
                self.submitted.append(cmd)
                return True, "ok"
            out, cmd = cmd[1], [c for c in cmd if c != "--dry-run"]
            job = {"image": vizgen.image, "video": vizgen.video}[cmd[0]](out, vizgen.parse(cmd[2:]))
            price = job.get("cost") or vizgen.COST[(job["mode"], job["resolution"])]
            return True, f'"vizcom_credits": {price}'
        import vizgen
        with tempfile.TemporaryDirectory() as d, settings(local={"backend": "vizcom", "vizcom": LINKS}), mock.patch.object(mcp_server, "run_cli", run):
            self.assertIsNot(real, mcp_server.run_cli)
            return mcp_server.call_tool(name, {"workdir": d, **args})

    def test_no_approval_no_job(self):
        for approved in (None, 3, 5, "4"):
            ok, text = self.call("generate_image", prompt="x", out_path="a.png", approved_credits=approved)
            self.assertFalse(ok)
            self.assertIn("costs 4 Vizcom credits", text)
            self.assertEqual(self.submitted, [])

    def test_exact_approval_runs(self):
        ok, _ = self.call("generate_image", prompt="x", out_path="a.png", approved_credits=4)
        self.assertTrue(ok)
        self.assertEqual(len(self.submitted), 1)

    def test_a_batch_needs_the_total(self):
        jobs = [{"prompt": "x", "out_path": f"{n}.png"} for n in range(3)]
        self.assertFalse(self.call("generate_images_batch", jobs=jobs, approved_credits=4)[0])
        self.assertTrue(self.call("generate_images_batch", jobs=jobs, approved_credits=12)[0])
        self.assertEqual(len(self.submitted), 3)

    def test_a_flow_batch_never_passes_off_old_files_as_new(self):
        with tempfile.TemporaryDirectory() as d, settings(local={"backend": "flow"}), mock.patch.object(mcp_server, "run_cli") as run:
            open(os.path.join(d, "a.png"), "w").close()
            jobs = [{"prompt": "x", "out_path": n} for n in ("a.png", "b.png")]
            ok, text = mcp_server.call_tool("generate_images_batch", {"workdir": d, "jobs": jobs})
        self.assertFalse(ok)
        self.assertIn("a.png already exists", text)
        run.assert_not_called()

    def test_video(self):
        self.assertFalse(self.call("generate_video", prompt="x", out_path="a.mp4")[0])
        self.assertTrue(self.call("generate_video", prompt="x", out_path="a.mp4", approved_credits=55)[0])
        self.assertIn("Animate block", self.call("generate_video", prompt="x", out_path="a.mp4", duration=10)[1])


if __name__ == "__main__":
    unittest.main()
