"""Summaries of complete paired simulation receipts; no observations are acquired."""

import hashlib
import math

import numpy as np
from scipy.stats import beta

from src.core import POLICIES, LABELS
from src.data import REGIMES, REPLICATES

BOOTSTRAPS = 2000
BOOTSTRAP_SEED = 20261129


def projections(row):
    mask = row["confidence"]["retained_mask"]
    weights = np.array([1, 2, 1, 4]) / 8
    values = sorted(
        {float(LABELS[index] @ weights) for index in range(16) if mask & (1 << index)}
    )
    truth = float(np.array(row["truth_bits"]) @ weights)
    return {
        "values": values,
        "covered": truth in values,
        "width": values[-1] - values[0] if values else 0.0,
    }


def cost_curve(rows):
    result = []
    for budget in range(0, 257, 4):
        losses = []
        widths = []
        for row in rows:
            completed = [
                event
                for event in row["events"]
                if 256 - event["budget_after"] <= budget
            ]
            losses.append(completed[-1]["loss"] if completed else 1.0)
            widths.append(completed[-1]["raw_width"] if completed else 1.0)
        result.append(
            {
                "cost": budget,
                "mean_loss": sum(losses) / len(rows),
                "mean_width": sum(widths) / len(rows),
            }
        )
    return result


def noncoverage_upper(failures, total):
    if not total or failures == total:
        return 1.0
    return float(beta.ppf(0.95, failures + 1, total - failures))


def primary_ceiling(loss_units):
    if loss_units.ndim != 3 or loss_units.shape[-1] != len(POLICIES):
        raise ValueError("Expected the proposal and all six controls")
    totals = loss_units.sum(axis=(0, 1))
    return (int(totals[1:].min()) - int(totals[0])) / (
        4 * loss_units.shape[0] * loss_units.shape[1]
    )


def paired_bootstrap(loss_units):
    generator = np.random.Generator(np.random.PCG64(BOOTSTRAP_SEED))
    hasher = hashlib.sha256()
    differences = []
    for _ in range(BOOTSTRAPS):
        sampled = generator.integers(
            0, loss_units.shape[1], size=loss_units.shape[:2], dtype=np.int64
        )
        hasher.update(sampled.astype("<u2").tobytes())
        differences.append(
            primary_ceiling(
                loss_units[np.arange(loss_units.shape[0])[:, None], sampled]
            )
        )
    interval = np.quantile(differences, [0.025, 0.975], method="linear").tolist()
    return {
        "draws": BOOTSTRAPS,
        "seed": BOOTSTRAP_SEED,
        "method": "Paired within-regime trajectory resampling; minimum of all six controls reselected in every draw",
        "indices_encoding": "Each draw is a regime-major little-endian uint16 array",
        "indices_sha256": hasher.hexdigest(),
        "differences": differences,
        "interval95": interval,
    }


def summarize(records):
    expected = {
        (regime["id"], replicate, policy)
        for regime in REGIMES
        for replicate in range(REPLICATES)
        for policy in POLICIES
    }
    keys = [(row["regime"], row["replicate"], row["policy"]) for row in records]
    if (
        len(keys) != len(expected)
        or len(set(keys)) != len(keys)
        or set(keys) != expected
    ):
        raise ValueError("Incomplete or duplicate simulation receipt keys")
    failed = [row for row in records if row["status"] != "ok"]
    if failed:
        return {
            "inconclusive": True,
            "reason": "One or more trajectory receipts failed",
            "failed_keys": [
                [row["regime"], row["replicate"], row["policy"]] for row in failed
            ],
        }
    lookup = {(row["regime"], row["replicate"], row["policy"]): row for row in records}
    units = np.empty((len(REGIMES), REPLICATES, len(POLICIES)), dtype=np.int64)
    by_regime = {}
    for regime_index, regime in enumerate(REGIMES):
        rows = {}
        for policy_index, policy in enumerate(POLICIES):
            chosen = [
                lookup[(regime["id"], replicate, policy)]
                for replicate in range(REPLICATES)
            ]
            losses = [row["confidence"]["loss"] for row in chosen]
            if any(
                not math.isfinite(value) or value not in (0, 0.25, 0.5, 0.75, 1)
                for value in losses
            ):
                raise ValueError("Invalid finite-set width loss")
            units[regime_index, :, policy_index] = np.array(losses) * 4
            failures = sum(
                row["truth_quality"] not in row["confidence"]["qualities"]
                for row in chosen
            )
            empty = sum(row["confidence"]["empty"] for row in chosen)
            errors = [
                abs(
                    (
                        row["confidence"]["qualities"][0]
                        + row["confidence"]["qualities"][-1]
                    )
                    / 2
                    - row["truth_quality"]
                )
                for row in chosen
                if row["confidence"]["qualities"]
            ]
            weighted = [projections(row) for row in chosen]
            hull_failures = sum(
                not row["confidence"]["qualities"]
                or not row["confidence"]["qualities"][0]
                <= row["truth_quality"]
                <= row["confidence"]["qualities"][-1]
                for row in chosen
            )
            rows[policy] = {
                "trajectories": REPLICATES,
                "mean_loss": sum(losses) / REPLICATES,
                "mean_raw_width": sum(row["confidence"]["width"] for row in chosen)
                / REPLICATES,
                "noncoverage": failures,
                "noncoverage_upper95": noncoverage_upper(failures, REPLICATES),
                "hull_noncoverage": hull_failures,
                "empty_sets": empty,
                "midpoint_absolute_error_nonempty": (
                    sum(errors) / len(errors) if errors else None
                ),
                "midpoint_defined": len(errors),
                "priority_noncoverage": sum(not value["covered"] for value in weighted),
                "priority_mean_raw_width": sum(value["width"] for value in weighted)
                / REPLICATES,
                "cost_curve": cost_curve(chosen),
                "blocks": sum(len(row["events"]) for row in chosen),
                "draws": 4 * sum(len(row["events"]) for row in chosen),
                "spent": sum(sum(row["spent_per_arm"]) for row in chosen),
                "zero_transfers": sum(
                    event["grid_index"] == 0
                    for row in chosen
                    for event in row["events"]
                ),
                "precision_actions": sum(
                    event["precision_fallback"]
                    for row in chosen
                    for event in row["events"]
                ),
                "exact_count_outcomes_evaluated": sum(
                    event["exact_count_outcomes_evaluated"]
                    for row in chosen
                    for event in row["events"]
                ),
                "entropy_log_evaluations": sum(
                    event["entropy_log_evaluations"]
                    for row in chosen
                    for event in row["events"]
                ),
                "confidence_precision_fallbacks": sum(
                    event["confidence_precision_fallback"]
                    for row in chosen
                    for event in row["events"]
                ),
                "no_stake_blocks": sum(
                    event["no_stake"] for row in chosen for event in row["events"]
                ),
                "near_boundary_candidates": sum(
                    event["near_boundary_candidates"]
                    for row in chosen
                    for event in row["events"]
                ),
                "count_outcomes_evaluated": sum(
                    event["count_outcomes_evaluated"]
                    for row in chosen
                    for event in row["events"]
                ),
                "selector_seconds": sum(
                    event["elapsed_ns"] for row in chosen for event in row["events"]
                )
                / 1e9,
            }
        by_regime[regime["id"]] = rows
    aggregate = {
        policy: sum(by_regime[regime["id"]][policy]["mean_loss"] for regime in REGIMES)
        / len(REGIMES)
        for policy in POLICIES
    }
    bootstrap = paired_bootstrap(units)
    gain = primary_ceiling(units)
    coverage_gate = all(
        by_regime[regime["id"]][POLICIES[0]]["noncoverage_upper95"] <= 0.125
        for regime in REGIMES
    )
    return {
        "inconclusive": False,
        "regimes": by_regime,
        "aggregate_mean_loss": aggregate,
        "primary": {
            "proposed": POLICIES[0],
            "controls": list(POLICIES[1:]),
            "gain": gain,
            "target": 0.05,
            "coverage_gate": coverage_gate,
            "target_met": gain >= 0.05
            and bootstrap["interval95"][0] > 0
            and coverage_gate,
            "strongest_controls": [
                policy
                for policy in POLICIES[1:]
                if aggregate[policy] == min(aggregate[item] for item in POLICIES[1:])
            ],
        },
        "bootstrap": bootstrap,
    }
