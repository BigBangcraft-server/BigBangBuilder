"""Synthetic evidence only. These tests never read or write participant answers."""

import unittest
from copy import deepcopy

from comparar import compare, paired, parse


class TestOutcome(unittest.TestCase):
    def setUp(self):
        cases = []
        rows = []
        self.estimates = {"works": {}, "pairs": {}}
        for key in ["Centro", "Test"]:
            views = [{"file": "front", "sha": "abc"}, {"file": "hall", "sha": "xyz"}]
            case = {"hash": "trial", "artifact": "test.schem", "views": views}
            cases.append({"key": key, **case})
            scores = {"composition": 9, "site": 9}
            if key == "Centro":
                scores["reference"] = 9
            rows.append(
                {
                    "id": key,
                    **deepcopy(case),
                    "seen": [1, 0],
                    "scores": scores,
                    "reason": "trial",
                    "rating": 0,
                }
            )
            self.estimates["works"][key] = {"scores": scores.copy(), "reason": "trial"}
        self.p = {
            "form": "trial",
            "rubric": {
                "cases": cases,
                "weights": {"composition": 20, "site": 75, "reference": 5},
            },
        }
        self.packet = {
            "kind": "human_review_draft",
            "reviewer": "trial",
            "form": "trial",
            "works": rows,
        }
        self.row = rows[1]

    def run_report(self):
        return compare(self.p, self.estimates, self.packet)

    def test_boundary_and_stale_total(self):
        for r in self.packet["works"]:
            r["scores"].update(composition=7.5, site=9.4)
        report = self.run_report()
        self.assertTrue(report["all_meet_target"])
        self.assertEqual(report["mae"], 0)
        self.row["scores"]["site"] = 9.3
        report = self.run_report()
        self.assertFalse(report["all_meet_target"])
        self.assertTrue(report["works"][1]["overestimated_pass"])
        self.assertEqual(report["works"][1]["human"], 8.921)

    def test_partial_no_early_disclosure(self):
        for field, value in [
            ("seen", [0]),
            ("reason", " "),
            ("scores", {"composition": 10}),
        ]:
            with self.subTest(field=field):
                original = self.row[field]
                self.row[field] = value
                report = self.run_report()
                self.assertIsNone(report["all_meet_target"])
                self.assertEqual(report["pending"], ["Test"])
                self.assertEqual([w["id"] for w in report["works"]], ["Centro"])
                self.row[field] = original

    def test_no_review(self):
        for r in self.packet["works"]:
            r["scores"] = {}
        self.assertEqual(self.run_report()["works"], [])
        self.assertIsNone(self.run_report()["mae"])

    def test_mismatch(self):
        for k, v in [
            ("seen", [True, 0]),
            ("seen", [1, 1]),
            ("seen", [0, 2]),
            ("id", "Centro"),
            ("views", self.row["views"][::-1]),
            ("hash", "other"),
            ("artifact", "other"),
            ("scores", {"reference": 1}),
        ]:
            old = self.row[k]
            self.row[k] = v
            with self.assertRaises(ValueError):
                self.run_report()
            self.row[k] = old

    def test_bad_grade(self):
        for grade in (False, 9.21, 11, -1, float("nan"), float("inf"), "10"):
            self.row["scores"]["site"] = grade
            with self.assertRaises(ValueError):
                self.run_report()

    def test_bad_json(self):
        for data in (b'{"k":2,"k":3}', b"NaN", b"Infinity"):
            with self.assertRaises(ValueError):
                parse(data)

    def test_pair_order_and_tie(self):
        self.estimates["pairs"] = {
            "x": {"style": "s", "A": 8, "B": 9},
            "y": {"style": "t", "A": 6, "B": 6},
        }
        answers = [
            {"id": "y", "A": 7, "B": 7, "reason": "trial"},
            {"id": "x", "A": 9, "B": 8, "reason": "trial"},
        ]
        result = paired(self.estimates, answers)
        self.assertEqual(result["agreement"], 0.5)
        self.assertEqual(result["mae"], 1)
        answers[1]["id"] = "y"
        with self.assertRaises(ValueError):
            paired(self.estimates, answers)
