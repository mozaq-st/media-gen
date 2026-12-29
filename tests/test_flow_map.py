import unittest

import tests.helpers  # noqa: F401  (puts tools/ on the path)
import flow_map


def tile(id=None, label="", state="pending"):
    return {"id": id, "label": label, "state": state}


class FlowMapTest(unittest.TestCase):
    def test_newest_tile_is_the_last_submit(self):
        got, why = flow_map.assign([tile(label="two"), tile(label="one"), tile("old", "x", "done")], ["one", "two"], {"old"})
        self.assertIsNone(why)
        self.assertEqual((got[0]["label"], got[1]["label"]), ("one", "two"))

    def test_anything_unexpected_assigns_nothing(self):
        self.assertIsNone(flow_map.assign([tile(label="one")], ["one", "two"], set())[0])
        self.assertIsNone(flow_map.assign([tile(label="stranger")], ["one"], set())[0])


if __name__ == "__main__":
    unittest.main()
