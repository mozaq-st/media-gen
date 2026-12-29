import json
import os
import unittest
from unittest import mock

from tests.helpers import LINKS, quiet, settings
import vizgen


class VizgenTest(unittest.TestCase):
    def setUp(self):
        ctx = settings(local={"backend": "vizcom", "vizcom": LINKS})
        self.dir = ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.prompt = self.file("p.txt", "a mug")
        self.ref = self.file("ref.png", "x")

    def file(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_prices(self):
        out = os.path.join(self.dir, "a.png")
        for opts, want in (({}, 4), ({"resolution": "4K"}, 32), ({"mode": "Pro"}, 30), ({"image": [self.ref]}, 24), ({"image": [self.ref], "mode": "Pro"}, 30)):
            job = vizgen.image(out, {"prompt_file": self.prompt, **opts})
            self.assertEqual(vizgen.COST[(job["mode"], job["resolution"])], want, opts)

    def test_a_pending_job_is_never_submitted_again(self):
        out = os.path.join(self.dir, "a.png")
        self.file("a.png.task", "{}")
        self.assertRaises(SystemExit, vizgen.image, out, {"prompt_file": self.prompt})
        self.assertRaises(SystemExit, vizgen.video, out, {"prompt_file": self.prompt})

    def test_unknown_clip_price_needs_a_cost(self):
        out = os.path.join(self.dir, "c.mp4")
        self.assertRaises(SystemExit, vizgen.video, out, {"prompt_file": self.prompt, "duration": "9"})
        self.assertEqual(vizgen.video(out, {"prompt_file": self.prompt, "duration": "9", "cost": "99"})["cost"], 99)

    def test_batch_uses_the_mode_and_stops_at_the_first_failure(self):
        jobs = [{"out": os.path.join(self.dir, f"{n}.png"), "prompt_file": self.prompt, "mode": "Pro"} for n in range(3)]
        batch = self.file("b.json", json.dumps({"jobs": jobs}))
        with quiet(), mock.patch.object(vizgen, "make", side_effect=SystemExit("boom")) as make:
            with self.assertRaises(SystemExit) as stop:
                vizgen.images(batch, False)
        self.assertEqual(make.call_count, 1)
        self.assertEqual(make.call_args[0][1]["mode"], "Pro")
        self.assertIn("2 not submitted", str(stop.exception))


if __name__ == "__main__":
    unittest.main()
