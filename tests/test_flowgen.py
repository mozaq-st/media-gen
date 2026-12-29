import json
import os
import tempfile
import time
import unittest
from unittest import mock

from tests.helpers import quiet
import flowgen
import flowguard


class FlowgenTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        env = mock.patch.dict(os.environ, {"FLOW_KIT_HOME": os.path.join(self.dir, "state"), "ADSTUDIO_FLOW_KEEP_OPEN": "1"})
        env.start()
        self.addCleanup(env.stop)

    def batch(self, *names):
        jobs = [{"out": os.path.join(self.dir, n), "prompt_file": "p.txt"} for n in names]
        path = os.path.join(self.dir, "b.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"jobs": jobs}, f)
        return path

    def test_a_single_leftover_still_is_made(self):
        def make(cmd, **kw):
            open(cmd[3], "w").close()
        with quiet(), mock.patch.object(flowgen.subprocess, "run", side_effect=make) as run:
            flowgen.images(self.batch("only.png"))
        self.assertEqual(run.call_count, 1)

    def test_a_missing_still_is_an_error(self):
        with quiet(), mock.patch.object(flowgen, "images_batch", return_value={os.path.join(self.dir, "a.png")}):
            self.assertRaises(SystemExit, flowgen.images, self.batch("a.png"))

    def test_a_finished_still_survives_without_pillow(self):
        src, out = os.path.join(self.dir, "dl.jpg"), os.path.join(self.dir, "a.png")
        with open(src, "wb") as f:
            f.write(b"jpeg")
        with quiet(), mock.patch.dict("sys.modules", {"PIL": None}):
            flowgen.save_still(src, out)
        with open(out, "rb") as f:
            self.assertEqual(f.read(), b"jpeg")

    def test_a_long_running_job_keeps_its_lock(self):
        flowgen.lock(1)
        old = time.time() - 3600
        os.utime(flowgen.lock_path(), (old, old))
        self.assertRaises(SystemExit, flowgen.lock, 0)
        flowgen.unlock()
        self.assertFalse(os.path.exists(flowgen.lock_path()))

    def test_a_dead_jobs_lock_is_taken(self):
        flowgen.lock(1)
        with mock.patch.object(flowgen, "_alive", return_value=False):
            flowgen.lock(1)
        flowgen.unlock()

    def test_the_guard_pauses_after_a_flag(self):
        self.assertIsNone(flowguard.guard_blocked())
        flowguard.guard_note_failure("We noticed some unusual activity")
        self.assertEqual(flowguard.guard_blocked()["cls"], "flag")


if __name__ == "__main__":
    unittest.main()
