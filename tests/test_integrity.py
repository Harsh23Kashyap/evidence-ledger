from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from src.evaluate import paired_bootstrap, summarize
from src.core import POLICIES
from src.data import Oracle
from src.experiment import schedule
from src.freeze import digest, refuse_existing_outputs, seal, verify
from src.independent import RationalEvidence
from src.validate_results import (
    bootstrap_check,
    exact_binomial_upper,
    forecasts,
    keyset,
    audit_execution,
    aggregates,
)


class IntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture_rows = []
        probabilities = np.array([0.6, 0.4, 0.6, 0.4])
        for method in POLICIES:
            source = np.random.Generator(np.random.PCG64(42))
            oracle = Oracle(probabilities.copy(), source.random((64, 4)))
            row = schedule(oracle, method)
            row.update(
                {
                    "regime": "authored-fixture-not-a-study-id",
                    "replicate": -1,
                    "policy": method,
                    "truth_bits": [1, 0, 1, 0],
                    "truth_quality": 0.5,
                }
            )
            cls.fixture_rows.append(json.loads(json.dumps(row, allow_nan=False)))

    def test_complete_authored_receipts_pass_the_actual_execution_checker(self):
        for row in self.fixture_rows:
            audit_execution(
                row,
                np.array([0.6, 0.4, 0.6, 0.4]),
                [1, 0, 1, 0],
                np.random.Generator(np.random.PCG64(42)),
            )

    def test_actual_execution_checker_rejects_corrupt_native_fields(self):
        mutations = [
            lambda row: row["declarations"].pop(),
            lambda row: row["events"][0].update({"elapsed_ns": -1}),
            lambda row: row["events"][0].update({"budget_after": 99}),
            lambda row: row["events"][0].update({"retained_mask": 0}),
            lambda row: row["events"][0].update({"observations": [9, 9, 9, 9]}),
            lambda row: row["events"][0].update({"formal_time": 1}),
            lambda row: row["events"][0].update(
                {
                    "observations": [
                        bool(value) for value in row["events"][0]["observations"]
                    ]
                }
            ),
        ]
        for mutate in mutations:
            broken = deepcopy(self.fixture_rows[0])
            mutate(broken)
            with self.assertRaises(AssertionError):
                audit_execution(
                    broken,
                    np.array([0.6, 0.4, 0.6, 0.4]),
                    [1, 0, 1, 0],
                    np.random.Generator(np.random.PCG64(42)),
                )

    def test_exact_fallback_tie_set_hash_is_independently_bound(self):
        row = deepcopy(
            next(
                row
                for row in self.fixture_rows
                if any(event["precision_fallback"] for event in row["events"])
            )
        )
        event = next(event for event in row["events"] if event["precision_fallback"])
        event["precise_tie_count"] += 1
        with self.assertRaises(AssertionError):
            audit_execution(
                row,
                np.array([0.6, 0.4, 0.6, 0.4]),
                [1, 0, 1, 0],
                np.random.Generator(np.random.PCG64(42)),
            )

    def test_complete_aggregate_checker_binds_curves_and_precision_work(self):
        families = ["authored-fixture-a", "authored-fixture-b"]
        rows = []
        for family in families:
            for replicate in range(3):
                for original in self.fixture_rows:
                    row = deepcopy(original)
                    row.update({"regime": family, "replicate": replicate})
                    rows.append(row)
        with patch(
            "src.evaluate.REGIMES", [{"id": family} for family in families]
        ), patch("src.evaluate.REPLICATES", 3):
            result = summarize(rows)
        aggregates(result, rows, families=families, replicates=3)
        damaged = deepcopy(result)
        damaged["regimes"][families[0]]["entropy_per_cost"][
            "exact_count_outcomes_evaluated"
        ] += 1
        with self.assertRaises(AssertionError):
            aggregates(damaged, rows, families=families, replicates=3)
        damaged = deepcopy(result)
        damaged["regimes"][families[0]]["exact_per_cost"]["cost_curve"][1][
            "mean_loss"
        ] = 9
        with self.assertRaises(AssertionError):
            aggregates(damaged, rows, families=families, replicates=3)

    def test_duplicate_receipt_cannot_hide_a_missing_policy(self):
        rows = [
            {"regime": "fixture", "replicate": 0, "policy": "one"},
            {"regime": "fixture", "replicate": 0, "policy": "two"},
        ]
        expected = {("fixture", 0, "one"), ("fixture", 0, "two")}
        keyset(rows, expected)
        with self.assertRaises(AssertionError):
            keyset([rows[0], rows[0]], expected)

    def test_actual_bootstrap_checker_rejects_truncation_and_wrong_endpoint(self):
        units = np.array(
            [
                [[2, 4, 3, 2, 1, 2, 4], [1, 3, 4, 1, 4, 4, 4], [3, 4, 4, 2, 2, 2, 4]],
                [[3, 2, 4, 2, 4, 3, 1], [1, 4, 3, 4, 4, 2, 4], [1, 3, 2, 4, 4, 1, 4]],
            ]
        )
        saved = paired_bootstrap(units)
        bootstrap_check(saved, units)
        broken = deepcopy(saved)
        broken["differences"].pop()
        with self.assertRaises(AssertionError):
            bootstrap_check(broken, units)
        broken = deepcopy(saved)
        broken["interval95"][1] += 0.25
        with self.assertRaises(AssertionError):
            bootstrap_check(broken, units)

    def test_independent_forecasts_match_exact_authored_transfer(self):
        exact = RationalEvidence()
        exact.apply(0, 16, 0)
        grid, loss, _, _, _ = forecasts(exact, 1, 0, 0)
        for position in (0, 16, 32):
            result = 0.0
            for count in range(5):
                candidate = deepcopy(exact)
                candidate.apply(1, int(grid[position]), count)
                qualities = candidate.qualities()
                result += (float(qualities[-1] - qualities[0]) if qualities else 1) / 5
            self.assertAlmostEqual(loss[position], result, places=14)

    def test_binomial_bound_has_exact_zero_failure_solution(self):
        for count in (128, 512):
            self.assertAlmostEqual(
                exact_binomial_upper(0, count), 1 - 0.05 ** (1 / count), places=13
            )
        self.assertEqual(exact_binomial_upper(512, 512), 1)

    def test_freeze_and_launch_gate_reject_uncommitted_or_stale_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)

            def git(*args):
                return subprocess.check_output(
                    ["git", *args], cwd=base, stderr=subprocess.DEVNULL
                )

            def commit(message):
                git("add", ".")
                git(
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=fixture@example.invalid",
                    "-c",
                    "commit.gpgsign=false",
                    "commit",
                    "-m",
                    message,
                )

            git("init", "-q")
            (base / "sample.txt").write_text("original\n")
            (base / "FREEZE_INPUTS.txt").write_text("sample.txt\nFREEZE_INPUTS.txt\n")
            commit("Record fixture inputs")
            seal(base)
            with self.assertRaises(subprocess.CalledProcessError):
                verify(base, self.write_gate(base, git))
            commit("Record fixture manifest")
            gate = self.write_gate(base, git)
            self.assertEqual(verify(base, gate), digest(base / "freeze.json"))
            (base / "sample.txt").write_text("changed\n")
            with self.assertRaises(ValueError):
                verify(base, gate)

    @staticmethod
    def write_gate(base, git):
        gate = base / "fixture-gate.json"
        gate.write_text(
            json.dumps(
                {
                    "authorized": True,
                    "outcomes_absent": True,
                    "freeze_sha256": digest(base / "freeze.json"),
                    "head": git("rev-parse", "HEAD").decode().strip(),
                    "observed_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
        )
        return gate

    def test_existing_outputs_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            (base / "results").mkdir()
            (base / "results/trajectories.jsonl.gz").write_bytes(b"original-receipt")
            with self.assertRaises(FileExistsError):
                refuse_existing_outputs(base)
            self.assertEqual(
                (base / "results/trajectories.jsonl.gz").read_bytes(),
                b"original-receipt",
            )


if __name__ == "__main__":
    unittest.main()
