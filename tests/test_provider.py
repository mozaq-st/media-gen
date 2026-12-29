import json
import os
import unittest

from tests.helpers import LINKS, provider, settings


class ProviderTest(unittest.TestCase):
    def test_no_choice_yet_is_the_free_service(self):
        with settings():
            self.assertEqual(provider.active(), "flow")

    def test_switch_writes_only_the_local_file(self):
        with settings(local={"vizcom": LINKS}) as d:
            before = open(os.path.join(d, "config.json"), encoding="utf-8").read()
            provider.switch("vizcom")
            self.assertEqual(provider.active(), "vizcom")
            self.assertEqual(provider.missing_setup("vizcom"), [])
            self.assertEqual(open(os.path.join(d, "config.json"), encoding="utf-8").read(), before)

    def test_links_join_the_shared_defaults(self):
        with settings():
            provider.save_vizcom(LINKS)
            self.assertEqual(provider.load()["vizcom"], {"mode": "Standard", "resolution": "1K", **LINKS})

    def test_bad_values_are_refused(self):
        with settings(local={"backend": "other"}):
            self.assertRaises(ValueError, provider.active)
            self.assertRaises(ValueError, provider.switch, "nope")
            self.assertRaises(ValueError, provider.save_vizcom, {"password": "x"})

    def test_a_broken_local_file_is_an_error_not_a_silent_switch(self):
        with settings(local=[]):
            self.assertRaises(ValueError, provider.active)

    def test_shipped_config_names_no_service_and_no_ids(self):
        with open(os.path.join(provider.ROOT, "config.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertNotIn("backend", cfg)
        self.assertEqual(set(cfg["vizcom"]), {"mode", "resolution"})


if __name__ == "__main__":
    unittest.main()
