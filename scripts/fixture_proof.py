"""Run authored finite checks and time selectors without scored trajectory IDs."""

from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
from time import perf_counter_ns
import numpy as np

from src.core import POLICIES, Wealth, choose, confidence
from src.independent import RationalEvidence, adaptive_tree, example_three, storey_grid
from src.data import Oracle
from src.experiment import schedule
from src.validate_results import audit_execution

BASE = Path(__file__).resolve().parents[1]


def main():
    actions = [
        (0, 16, 0),
        (1, 8, 4),
        (0, 32, 2),
        (2, 0, 3),
        (3, 24, 1),
        (2, 7, 3),
        (1, 32, 0),
        (0, 0, 4),
    ]
    wealth = Wealth()
    rational = RationalEvidence()
    state_rows = []
    for arm, grid, positive in actions:
        wealth.update(arm, grid, positive)
        rational.apply(arm, grid, positive)
        wealth.check()
        actual = confidence(wealth)["qualities"]
        expected = [float(value) for value in rational.qualities()]
        assert actual == expected
        state_rows.append(
            {
                "action": [arm, grid, positive],
                "actual_set": actual,
                "rational_set": [str(value) for value in rational.qualities()],
            }
        )
    fresh = Wealth()
    states = (fresh, wealth)
    timings = {}
    for policy in POLICIES:
        values = []
        last = None
        for state in states:
            for _ in range(20):
                started = perf_counter_ns()
                last = choose(
                    policy,
                    state,
                    [3, 7, 2, 1],
                    [5, 1, 2, 7],
                    (1, 2, 4, 8),
                    [4, 8, 16, 32],
                    256,
                )
                values.append((perf_counter_ns() - started) / 1e9)
        timings[policy] = {
            "calls": len(values),
            "median_seconds": statistics.median(values),
            "maximum_seconds": max(values),
            "last_action": asdict(last),
        }
    estimated_max_seconds = (
        1024 * 64 * sum(row["maximum_seconds"] for row in timings.values())
    )
    paths = {}
    bit_growth = []
    authored = Wealth()
    for epoch in range(64):
        authored.update(epoch % 4, 16, (0, 4, 1, 3, 2)[epoch % 5])
        numbers = [
            authored._exact.common,
            *authored._exact.excess,
            *authored._exact.reverse,
            *authored._exact.minima,
        ]
        bit_growth.append(
            {
                "epoch": epoch,
                "maximum_numerator_bits": max(
                    value.numerator.bit_length() for value in numbers
                ),
                "maximum_denominator_bits": max(
                    value.denominator.bit_length() for value in numbers
                ),
            }
        )
    for policy in POLICIES:
        rng = np.random.Generator(np.random.PCG64(42))
        started = perf_counter_ns()
        row = schedule(
            Oracle(np.array([0.6, 0.4, 0.6, 0.4]), rng.random((64, 4))), policy
        )
        elapsed = (perf_counter_ns() - started) / 1e9
        row.update(
            {
                "regime": "authored-fixture-not-a-study-id",
                "replicate": -1,
                "policy": policy,
                "truth_bits": [1, 0, 1, 0],
                "truth_quality": 0.5,
            }
        )
        row = json.loads(json.dumps(row, allow_nan=False))
        audit_started = perf_counter_ns()
        resolved = audit_execution(
            row,
            np.array([0.6, 0.4, 0.6, 0.4]),
            [1, 0, 1, 0],
            np.random.Generator(np.random.PCG64(42)),
        )
        paths[policy] = {
            "source_seconds": elapsed,
            "audit_seconds": (perf_counter_ns() - audit_started) / 1e9,
            "blocks": len(row["events"]),
            "precision_actions": sum(
                event["precision_fallback"] for event in row["events"]
            ),
            "count_outcomes_evaluated": sum(
                event["count_outcomes_evaluated"] for event in row["events"]
            ),
            "exact_count_outcomes_evaluated": sum(
                event["exact_count_outcomes_evaluated"] for event in row["events"]
            ),
            "audit_resolutions": resolved,
        }
    tree = adaptive_tree()
    separate, shared = example_three()
    report = {
        "result": "pass",
        "utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Authored fixed histories and exact finite fixtures only; no scored regime ID or hidden source trajectory generated",
        "equation_recurrence": state_rows,
        "example_three": {
            "separate_failure": str(separate),
            "shared_failure": str(shared),
        },
        "adaptive_tree": {
            key: (
                str(value)
                if key in ("mass", "noncoverage", "expected_true_wealth")
                else value
            )
            for key, value in tree.items()
        },
        "storey_grid": storey_grid(),
        "fixture_timing": timings,
        "fixture_max_full_work_extrapolation_seconds": estimated_max_seconds,
        "authored_complete_paths": paths,
        "path_source_extrapolation_seconds": 1024
        * sum(row["source_seconds"] for row in paths.values()),
        "path_audit_extrapolation_seconds": 1024
        * sum(row["audit_seconds"] for row in paths.values()),
        "rational_bit_growth": bit_growth,
        "timing_limit": "Shared-machine authored-fixture observations only. Static-call maxima and complete homogeneous-p fixture paths are alternative extrapolations, not worst-case runtime bounds or observed study duration. No scored ID was generated, and no policy performance result is selected from these fixtures.",
        "inspected_code_sha256": {
            str(path.relative_to(BASE)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((BASE / "src").glob("*.py"))
        },
    }
    destination = BASE / "analysis/fixture-proof.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "result": "pass",
                "max_estimate_minutes": estimated_max_seconds / 60,
                "fixture_tree": report["adaptive_tree"],
            }
        )
    )


if __name__ == "__main__":
    main()
