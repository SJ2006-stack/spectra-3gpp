"""Synthetic checks for the flat cell lookup."""

import unittest

from lookup import key, lookup, parse


class LookupTest(unittest.TestCase):
    def setUp(self):
        self.cell = {
            "spec": "3GPP TR 99.999",
            "table": "Table 1.2-3",
            "row_path": "Synthetic scenario / 30°",
            "col_path": "Downlink > Mean",
            "url": "https://example.invalid/spec",
        }
        self.records = [
            dict(self.cell, version="15.1.0", value="1"),
            dict(self.cell, version="15.2.0", value="2"),
            dict(self.cell, version="16.0.0", value="3"),
        ]

    def question(self, scope):
        return (
            f"In 3GPP TR 99.999 {scope}, what is the value in 1.2-3 "
            "for Synthetic scenario, 30°, Downlink, Mean?"
        )

    def test_parser_matches_record_paths(self):
        self.assertEqual(
            parse(self.question("version 15.2.0")),
            (key(self.cell), "15.2.0", None),
        )

    def test_pinned_question_filters_version(self):
        self.assertEqual(
            lookup(self.question("version 15.2.0"), self.records),
            {"status": "single", "candidates": [{"value": "2", "version": "15.2.0"}]},
        )

    def test_release_question_keeps_competing_values(self):
        self.assertEqual(
            lookup(self.question("Release 15"), self.records),
            {
                "status": "ambiguous",
                "candidates": [
                    {"value": "1", "version": "15.1.0"},
                    {"value": "2", "version": "15.2.0"},
                ],
            },
        )

    def test_unchanged_release_is_single(self):
        self.records[1]["value"] = self.records[0]["value"]
        result = lookup(self.question("Release 15"), self.records)
        self.assertEqual(result, {
            "status": "single", "candidates": [{"value": "1", "version": "15.1.0"}],
        })

    def test_blind_lookup_ignores_version_and_release(self):
        records = [{"value": record["value"], **self.cell} for record in self.records]
        records.append(records[0])
        expected = {
            "status": "ambiguous",
            "candidates": [{"value": value, "version": None} for value in ("1", "2", "3")],
        }
        for scope in ("version 15.2.0", "Release 15"):
            with self.subTest(scope=scope):
                self.assertEqual(lookup(self.question(scope), records, blind=True), expected)

    def test_missing_evidence_and_unsupported_question(self):
        self.assertEqual(
            lookup(self.question("version 15.0.0"), self.records),
            {"status": "unresolved", "candidates": []},
        )
        self.assertEqual(
            lookup("What is the value?", self.records),
            {"status": "unsupported", "candidates": []},
        )


if __name__ == "__main__":
    unittest.main()
