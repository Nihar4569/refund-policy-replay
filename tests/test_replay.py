import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import replay


class ReplayTests(unittest.TestCase):
    def run_replay(self, *args):
        return subprocess.run(
            [sys.executable, str(replay.ROOT / "replay.py"), "--json", *args],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_policy_replay_detects_three_stale_results(self):
        result = self.run_replay()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        baseline, grounded = report["runs"]
        self.assertEqual(report["order_count"], 12)
        self.assertEqual([item["order_id"] for item in baseline["differences"]], [102, 103, 109])
        self.assertEqual(baseline["net_cents"], 68200)
        self.assertEqual(grounded["net_cents"], 66700)
        self.assertEqual(grounded["differences"], [])

    def test_wrong_current_window_fails_the_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture_dir = Path(temp) / "fixtures"
            shutil.copytree(replay.ROOT / "fixtures", fixture_dir)
            policy = fixture_dir / "refund_windows.csv"
            original = policy.read_text(encoding="utf-8")
            policy.write_text(original.replace("2026-07-01,3,30", "2026-07-01,3,14"), encoding="utf-8")
            result = self.run_replay("--fixtures", str(fixture_dir))
        self.assertEqual(result.returncode, 1, result.stderr)
        grounded = json.loads(result.stdout)["runs"][1]
        self.assertEqual([item["order_id"] for item in grounded["differences"]], [102])

    def test_sandbox_example_agrees_with_both_local_queries(self):
        inputs = replay.load_inputs(replay.ROOT / "fixtures")
        sandbox_sql = (replay.ROOT / "sql" / "bigquery_comparison.sql").read_text(encoding="utf-8")
        with sqlite3.connect(":memory:") as db:
            db.create_function("LEAST", 2, min)
            examples = db.execute(sandbox_sql).fetchall()
            baseline = {
                row[0]: row[-1] for row in db.execute(replay.build_query(inputs, "baseline"))
            }
            grounded = {
                row[0]: row[-1] for row in db.execute(replay.build_query(inputs, "grounded"))
            }
        self.assertEqual(examples, [(order, baseline[order], grounded[order]) for order in sorted(grounded)])


if __name__ == "__main__":
    unittest.main()
