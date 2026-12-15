"""Regression tests using only values and references printed by the corpus."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "spectra-v2"))
from corpus import load_docs

from evidence.dependency import flat


class FlatLookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = flat.build(load_docs())

    def setUp(self):
        self.item = {
            "table": "6.7.2-4a",
            "scenario": "Urban",
            "los": "NLOS",
            "band": "S",
            "angle": 20,
        }

    def test_named_channel_table_requires_reference_traversal(self):
        source_id = self.index["6.7.2-4a"]["id"]
        destination_id = self.index["6.6.2-2"]["id"]
        self.assertEqual(
            flat.resolve(self.index, self.item, follow=False),
            {"value": None, "target": None, "path": [source_id]},
        )
        self.assertEqual(
            flat.resolve(self.index, self.item),
            {"value": 6.0, "target": "6.6.2-2", "path": [source_id, destination_id]},
        )

    def test_direct_loss_table_uses_shadow_fading_before_clutter_loss(self):
        item = {
            **self.item,
            "table": "6.6.2-1",
            "scenario": "Dense Urban",
            "band": "Ka",
        }
        self.assertEqual(
            flat.resolve(self.index, item, follow=False),
            {"value": 17.1, "target": "6.6.2-1", "path": [self.index["6.6.2-1"]["id"]]},
        )

    def test_reference_can_use_caption_without_see(self):
        item = {
            **self.item,
            "table": "6.7.2-7b",
            "scenario": "Rural",
            "los": "LOS",
            "band": "Ka",
        }
        self.assertEqual(flat.resolve(self.index, item)["value"], 1.6)

    def test_reference_is_bound_to_one_coordinate(self):
        source = dict(self.index[self.item["table"]])
        source["table"] = source["table"].replace(
            "See Table 6.6.2-2", "See Table 6.6.2-1", 1
        )
        self.assertEqual(flat.read_reference(source, {**self.item, "angle": 10}), "6.6.2-1")
        self.assertEqual(flat.read_reference(source, self.item), "6.6.2-2")
        for wrong_coordinate in ({"band": "Ka"}, {"scenario": "Rural"}, {"angle": 25}, {"los": "LOS"}):
            with self.subTest(wrong_coordinate=wrong_coordinate):
                self.assertIsNone(flat.read_reference(source, {**self.item, **wrong_coordinate}))

    def test_missing_target_keeps_source_provenance(self):
        index = {self.item["table"]: self.index[self.item["table"]]}
        self.assertEqual(
            flat.resolve(index, self.item),
            {"value": None, "target": "6.6.2-2", "path": [index[self.item["table"]]["id"]]},
        )


if __name__ == "__main__":
    unittest.main()
