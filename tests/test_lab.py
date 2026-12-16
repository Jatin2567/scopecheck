import json
from itertools import product
from pathlib import Path
import tempfile
import unittest

from feedback import decode, summarize
from policy import assess
from render import build
from run import lab_session

BASE = Path(__file__).resolve().parents[1]


class Lab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lab = lab_session()

    def test_all_grants_and_controls(self):
        self.assertEqual(len(self.lab["states"]), 8)
        self.assertEqual(self.lab["read_count"], 27)
        for direct, group, shared in product([0, 1], repeat=3):
            entry = self.lab["states"][f"{direct}{group}{shared}"]
            self.assertEqual(entry["grants"], dict(direct=bool(direct), group=bool(group), shared=bool(shared)))
            self.assertEqual(entry["evidence"]["before"], ["original", "denied", "original"])
            self.assertEqual(entry["evidence"]["after"], [
                "fresh" if direct or group else "denied", "denied", "fresh" if shared else "denied"])
            self.assertEqual(entry["status"], "Conflict" if direct or group else
                             "Match" if shared else "Inconclusive")
            self.assertEqual(entry["status"], assess(entry["evidence"])["status"])

    def test_bundled_lab_matches_new_run(self):
        bundle = json.loads((BASE / "examples/observations.json").read_text(encoding="utf8"))
        self.assertEqual(bundle["lab"]["states"], self.lab["states"])

    def test_page_is_reproducible(self):
        bundle = json.loads((BASE / "examples/observations.json").read_text(encoding="utf8"))
        html = build(bundle)
        for f in ["docs/index.html", "examples/ScopeCheck_Demo.html"]:
            self.assertEqual((BASE / f).read_text(encoding="utf8"), html)
        self.assertNotIn("__REVIEW__", html)
        self.assertNotIn("localStorage", html)
        self.assertIn("default-src 'none'", html)


class Feedback(unittest.TestCase):
    def setUp(self):
        self.example = {"format": "scopecheck/feedback-1", "synthetic": True, "setting": "club",
                        "answers": {"group": "pause", "repair": "pause", "old": "evidence"},
                        "feedback": {"manages": "sometimes", "assistant": "no", "experience": "unknown",
                                     "clarity": "skip", "followup": "maybe"}, "aggregate_consent": True}

    def test_exclude_unapproved_and_repeated_path(self):
        with tempfile.TemporaryDirectory() as base:
            p, q, r = (Path(base) / f"{k}.json" for k in "pqr")
            p.write_text(json.dumps(self.example), encoding="utf8")
            q.write_text(json.dumps(dict(self.example, aggregate_consent=False)), encoding="utf8")
            r.write_text("{}", encoding="utf8")
            stats = summarize([p, q, p, r])
            self.assertEqual(stats["consented_files"], 1)
            self.assertEqual(stats["repeated_path"], 1)
            self.assertEqual(stats["excluded_no_consent"], 1)
            self.assertEqual(stats["invalid"], 1)
            self.assertEqual(stats["decisions_matching_rule"], {"group": 1, "repair": 0, "old": 1})
            self.assertEqual(stats["response_counts"]["assistant"], {"no": 1})
            self.assertNotIn("club", json.dumps(stats))

    def test_reject_wrong_types_and_free_text(self):
        for change in [dict(aggregate_consent="true"), dict(synthetic=1), dict(setting="company"),
                       dict(notes="unexpected"), dict(feedback={}), dict(answers=None),
                       dict(feedback=dict(self.example["feedback"], followup="please contact me")),
                       dict(answers=dict(self.example["answers"], group="yes"))]:
            with self.assertRaises(ValueError):
                decode(json.dumps(dict(self.example, **change)))

    def test_reject_duplicate_keys_and_oversized_files(self):
        body = json.dumps(self.example)
        for s in [body[:-1] + ', "aggregate_consent": true}', body + " " * 4097]:
            with self.assertRaises(ValueError):
                decode(s)


if __name__ == "__main__":
    unittest.main()
