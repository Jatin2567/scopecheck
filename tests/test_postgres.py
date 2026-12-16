"""Tests for the offline cross-check. No database installation is needed here."""
import json
from pathlib import Path
import unittest
from uuid import UUID

from policy import assess, LIVE
from run import run
from verify_postgres import PHASES, SLOTS, reduce_log


def simulated_transcript():
    lines = []
    for pi, phase in enumerate(PHASES):
        for si, slot in enumerate(SLOTS):
            revision = str(UUID(int=pi * 3 + si + 1))
            allowed = slot == "roster" or (slot == "assignment" and phase not in ("direct", "repair"))
            acl, value = ("true", revision) if allowed else ("false", "denied")
            lines.append(f'observation = "sc|{phase}|{slot}|sc_reader|{acl}|{value}"')
            lines.append(f'expected = "owner|{phase}|{slot}|{revision}"')
    return "\n".join(lines)


class OfflineTests(unittest.TestCase):
    def test_observations(self):
        data = reduce_log(simulated_transcript())
        self.assertEqual([assess(data[k])["status"] for k in LIVE],
                         ["Match", "Conflict", "Match"])

    def test_missing_or_duplicate_row(self):
        lines = simulated_transcript().splitlines()
        for changed in (lines[:-1], lines + lines[0:2], lines[2:4] + lines[2:]):
            with self.assertRaises(ValueError):
                reduce_log("\n".join(changed))

    def test_wrong_role(self):
        with self.assertRaises(ValueError):
            reduce_log(simulated_transcript().replace("sc_reader", "sc_owner", 1))

    def test_inconsistent_privilege(self):
        for old, new in [("|true|", "|false|"), ("|false|", "|true|")]:
            with self.assertRaises(ValueError):
                reduce_log(simulated_transcript().replace(old, new, 1))

    def test_stale_or_reused_revision(self):
        old, new = str(UUID(int=1)), str(UUID(int=3))
        for count in (1, 2):
            with self.assertRaises(ValueError):
                reduce_log(simulated_transcript().replace(new, old, count))

    def test_distributed_results_match_fresh_local_exercise(self):
        # This compares saved PostgreSQL observations with a fresh SQLite run.
        # To repeat the PostgreSQL measurements, run python run.py --postgres.
        path = Path(__file__).resolve().parents[1] / "examples" / "observations.json"
        bundle = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(bundle["format"], "scopecheck/3")
        pg = bundle["comparison"]
        self.assertEqual(pg["reads"], 15)
        local = run()
        for key in LIVE:
            self.assertTrue(pg["comparisons"][key])
            self.assertEqual(pg["observations"][key], local["cases"][key]["evidence"])
            self.assertEqual(pg["observations"][key], bundle["cases"][key]["evidence"])
            self.assertEqual(pg["findings"][key], assess(pg["observations"][key])["status"])


if __name__ == "__main__":
    unittest.main()
