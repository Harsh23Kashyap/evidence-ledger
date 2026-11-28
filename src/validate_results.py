"""Independent source, policy, rational-state and aggregate audit of saved receipts."""

from copy import deepcopy
from itertools import product
import argparse
import gzip
import hashlib
import importlib.metadata
import json
import math
import platform
from pathlib import Path
import subprocess

import numpy as np
from scipy.optimize import brentq
from scipy.special import bdtr

from src.independent import RationalEvidence
from src.audit_precision import arms_for_method, precise_choice

BASE = Path(__file__).resolve().parents[1]
METHODS = (
    "exact_per_cost",
    "exact_blind",
    "surrogate_per_cost",
    "surrogate_blind",
    "cyclic",
    "least_spend",
    "entropy_per_cost",
)
FAMILIES = [
    f"{scale}-{price}-{dependence}"
    for scale in ("half", "full")
    for price in ("cheap", "expensive")
    for dependence in ("independent", "shared")
]
VECTORS = np.array(list(product((0, 1), repeat=4)), dtype=int)
QUARTERS = VECTORS.sum(axis=1)
STEPS = np.array([(1 / 5) ** k * (9 / 5) ** (4 - k) for k in range(5)])


def keyset(rows, expected=None):
    assert all(
        type(row["replicate"]) is int for row in rows
    ), "Malformed replicate identity"
    if expected is None:
        expected = {
            (family, replicate, method)
            for family in FAMILIES
            for replicate in range(128)
            for method in METHODS
        }
    keys = [(row["regime"], row["replicate"], row["policy"]) for row in rows]
    assert (
        len(keys) == len(set(keys)) == len(expected)
    ), "Duplicate or missing receipt key"
    assert set(keys) == expected, "Unexpected receipt key"


def probability_weights(positive, negative):
    denominator = math.prod(positive + negative + j for j in (2, 3, 4, 5))
    return np.array(
        [
            math.comb(4, k)
            * math.prod(positive + j for j in range(1, k + 1))
            * math.prod(negative + j for j in range(1, 5 - k))
            / denominator
            for k in range(5)
        ]
    )


def prepare_state(exact):
    common_exact = exact.common
    common = float(common_exact)
    left = np.array([float(max(a - b, 0)) for a, b in zip(exact.left, exact.right)])
    right = np.array([float(max(b - a, 0)) for a, b in zip(exact.left, exact.right)])
    base = common + VECTORS.dot(left) + (1 - VECTORS).dot(right)
    keep = base < 10
    if np.any(np.abs(base - 10) < 1e-8):
        keep = np.array([value < 10 for _, value in exact.candidates()])
    values = QUARTERS[keep]
    loss = (int(values.max()) - int(values.min())) / 4 if len(values) else 1.0
    return common_exact, common, left, right, base, loss


def forecasts(exact, arm, positive, negative, prepared=None):
    common_exact, common, left, right, base, _ = (
        prepared if prepared is not None else prepare_state(exact)
    )
    indices = np.arange(1 if common_exact >= 10 else 33)
    transfers = common * indices / 32
    first_weights = left[arm] + transfers
    second_weights = right[arm] + transfers
    first_delta = first_weights[:, None] * (STEPS[None, :] - 1)
    second_delta = second_weights[:, None] * (STEPS[::-1][None, :] - 1)
    future = base[None, None, :] + first_delta[:, :, None] * VECTORS[:, arm]
    future += second_delta[:, :, None] * (1 - VECTORS[:, arm])
    keep = future < 10
    near = np.any(np.abs(future - 10) < 1e-8, axis=-1)
    resolved = 0
    for grid_position, count in zip(*np.where(near)):
        rational = deepcopy(exact)
        rational.apply(arm, int(indices[grid_position]), int(count))
        keep[grid_position, count] = [value < 10 for _, value in rational.candidates()]
        resolved += 1
    smallest = np.where(keep, QUARTERS, 9).min(axis=2)
    largest = np.where(keep, QUARTERS, -9).max(axis=2)
    losses = np.where(largest < 0, 1, (largest - smallest) / 4)
    probabilities = probability_weights(positive, negative)
    loss_forecast = np.sum(losses * probabilities, axis=1)
    if common_exact >= 10:
        surrogate_forecast = np.zeros(len(indices))
        current_surrogate = 0.0
    else:
        eta = 0.25 / (10 - common)
        first_balance = first_weights[:, None] * STEPS
        second_balance = second_weights[:, None] * STEPS[::-1]
        minima = np.minimum(first_balance, second_balance)
        post_common = common - transfers[:, None] + minima
        post_gap = np.abs(first_balance - second_balance)
        other_terms = sum(
            max(0.25 - eta * (left[j] + right[j]), 0) for j in range(4) if j != arm
        )
        surrogate = (
            2 * eta * (10 - post_common)
            + other_terms
            + np.maximum(0.25 - eta * post_gap, 0)
        )
        surrogate_forecast = np.sum(surrogate * probabilities, axis=1)
        current_surrogate = 2 * eta * (10 - common) + sum(
            max(0.25 - eta * (left[j] + right[j]), 0) for j in range(4)
        )
    assert (
        np.isfinite(loss_forecast).all() and np.isfinite(surrogate_forecast).all()
    ), "Nonfinite audit forecast"
    return indices, loss_forecast, surrogate_forecast, current_surrogate, resolved


def choose_independently(method, exact, positive, negative, spent, remaining, cursor):
    prices = (1, 2, 4, 8)
    arms, entropy_work = arms_for_method(
        method, positive, negative, spent, remaining, cursor
    )
    if not arms:
        return None
    prepared = prepare_state(exact)
    current_loss = prepared[-1]
    candidates = []
    evaluations = 0
    resolutions = 0
    for arm in arms:
        indices, losses, surrogates, current_surrogate, resolved = forecasts(
            exact, arm, positive[arm], negative[arm], prepared
        )
        evaluations += len(indices) * 5
        resolutions += resolved
        if method.startswith("exact"):
            scores = current_loss - losses
        else:
            scores = current_surrogate - surrogates
        if method in ("exact_per_cost", "surrogate_per_cost"):
            scores /= 4 * prices[arm]
        for index, grid in enumerate(indices):
            candidates.append(
                (
                    arm,
                    int(grid),
                    float(scores[index]),
                    float(losses[index]),
                    float(surrogates[index]),
                )
            )
    maximum = max(row[2] for row in candidates)
    selected = next(row for row in candidates if row[2] >= maximum - 1e-12)
    return selected, evaluations, resolutions, entropy_work


def hidden_inputs(family_index, replicate):
    family = FAMILIES[family_index]
    source = np.random.Generator(
        np.random.PCG64(np.random.SeedSequence([20261128, family_index, replicate, 0]))
    )
    if family.endswith("shared"):
        common = int(source.integers(0, 2))
        signs = np.bitwise_xor(common, source.random(4) < 0.2).astype(int)
    else:
        signs = source.integers(0, 2, size=4)
    effects = np.array([0.4, 0.3, 0.2, 0.1])
    if family.startswith("half"):
        effects /= 2
    if "expensive" in family:
        effects = effects[::-1]
    probabilities = 0.5 + (2 * signs - 1) * effects
    observations = np.random.Generator(
        np.random.PCG64(np.random.SeedSequence([20261128, family_index, replicate, 1]))
    )
    return probabilities, signs.tolist(), observations


def close(actual, expected, label, absolute=1e-300):
    assert type(actual) in (int, float) and math.isfinite(
        actual
    ), f"Nonfinite or malformed {label}"
    assert math.isclose(
        actual, float(expected), rel_tol=2e-9, abs_tol=absolute
    ), f"Changed {label}"


def audit_row(row):
    family_index = FAMILIES.index(row["regime"])
    probabilities, bits, future = hidden_inputs(family_index, row["replicate"])
    return audit_execution(row, probabilities, bits, future)


def audit_execution(row, probabilities, bits, future):
    assert row["status"] == "ok" and row["error"] is None, "Failed trajectory receipt"
    declared = [
        {
            "formal_time": 1,
            "arm": arm,
            "e": 1,
            "ebar": 1,
            "bets": [0, 0],
            "transfer": 0,
            "cost": 0,
        }
        for arm in range(4)
    ]
    assert (
        row["declarations"] == declared
    ), "The four-decision neutral declaration was changed"
    assert (
        row["truth_bits"] == bits and row["truth_quality"] == sum(bits) / 4
    ), "Incorrect hidden truth"
    exact = RationalEvidence()
    positive = [0] * 4
    negative = [0] * 4
    spent = [0] * 4
    remaining = 256
    cursor = 0
    resolutions = 0
    for formal_time, event in enumerate(row["events"], 2):
        assert event["status"] == "ok", "Failed execution event"
        assert (
            type(event["arm"]) is int and type(event["grid_index"]) is int
        ), "Malformed action identity"
        assert type(event["no_stake"]) is bool, "Malformed no-stake flag"
        assert (
            type(event["confidence_precision_fallback"]) is bool
        ), "Malformed confidence precision flag"
        assert (
            event["formal_time"] == formal_time
        ), "Purchased observation time disagrees with declaration step"
        selected = choose_independently(
            row["policy"], exact, positive, negative, spent, remaining, cursor
        )
        assert selected is not None, "Request after budget exhaustion"
        action, evaluations, resolved, entropy_work = selected
        assert type(event["precision_fallback"]) is bool, "Invalid precision flag"
        if (
            event["precision_fallback"]
            or (event["arm"], event["grid_index"]) != action[:2]
        ):
            action, tied = precise_choice(
                row["policy"], exact, positive, negative, spent, remaining, cursor
            )
            resolutions += 1
            if event["precision_fallback"]:
                tie_hash = hashlib.sha256(
                    json.dumps(tied, separators=(",", ":")).encode()
                ).hexdigest()
                assert event["precise_tie_sha256"] == tie_hash and event[
                    "precise_tie_count"
                ] == len(tied), "Incorrect exact tie candidate set"
        elif not event["precision_fallback"]:
            assert (
                event["precise_tie_count"] == 0 and event["precise_tie_sha256"] is None
            ), "Unperformed exact tie set claimed"
        assert (
            event["entropy_log_evaluations"] == entropy_work
        ), "Entropy work count changed"
        expected_extra = evaluations if event["precision_fallback"] else 0
        assert (
            event["exact_count_outcomes_evaluated"] == expected_extra
        ), "Exact objective work count changed"
        resolutions += resolved
        arm, grid, score, loss, surrogate = action
        assert (event["arm"], event["grid_index"]) == (
            arm,
            grid,
        ), "Policy action or tie rule disagrees with independent audit"
        close(event["score"], score, "action score", 1e-10)
        close(event["expected_loss"], loss, "predicted loss", 1e-12)
        close(event["expected_surrogate"], surrogate, "predicted surrogate", 1e-10)
        assert (
            type(event["elapsed_ns"]) is int and event["elapsed_ns"] >= 0
        ), "Invalid selector timing"
        assert (
            event["count_outcomes_evaluated"] == evaluations + expected_extra
        ), "Incorrect count-outcome work"
        assert (
            type(event["near_boundary_candidates"]) is int
            and 0 <= event["near_boundary_candidates"] <= evaluations * 16
        ), "Invalid boundary diagnostic count"
        assert event["budget_before"] == remaining, "Changed pre-request budget"
        actual = (future.random(4) < probabilities[arm]).astype(int).tolist()
        assert (
            type(event["observations"]) is list
            and len(event["observations"]) == 4
            and all(
                type(value) is int and value in (0, 1)
                for value in event["observations"]
            )
        ), "Malformed native observation types"
        assert (
            event["observations"] == actual
        ), "Skipped, reused, altered or unrequested oracle observations"
        assert event["no_stake"] == (
            exact.left[arm] == exact.right[arm] and (exact.common == 0 or grid == 0)
        ), "Changed no-stake count"
        exact.apply(arm, grid, sum(actual))
        assert exact.common >= 0, "Negative exact common wealth"
        candidates = exact.candidates()
        keep = [value < 10 for _, value in candidates]
        mask = sum(int(flag) << index for index, flag in enumerate(keep))
        qualities = sorted(
            {sum(bits) / 4 for (bits, _), flag in zip(candidates, keep) if flag}
        )
        width = qualities[-1] - qualities[0] if qualities else 0.0
        assert event["retained_mask"] == mask, "Incorrect checkpoint confidence mask"
        assert event["raw_width"] == width and event["loss"] == (
            width if qualities else 1
        ), "Incorrect checkpoint width or empty penalty"
        positive[arm] += sum(actual)
        negative[arm] += 4 - sum(actual)
        price = 4 * (1, 2, 4, 8)[arm]
        remaining -= price
        spent[arm] += price
        cursor = (arm + 1) % 4
        assert (
            remaining >= 0 and event["budget_after"] == remaining
        ), "Illegal observation spend"
    assert (
        choose_independently(
            row["policy"], exact, positive, negative, spent, remaining, cursor
        )
        is None
    ), "Premature policy termination"
    assert (
        row["remaining"] == remaining and row["spent_per_arm"] == spent
    ), "Incorrect final cost"
    assert (
        row["positive_counts"] == positive and row["negative_counts"] == negative
    ), "Incorrect observed history"
    qualities = exact.qualities()
    expected_set = [float(value) for value in qualities]
    expected_width = float(qualities[-1] - qualities[0]) if qualities else 0.0
    assert (
        row["confidence"]["qualities"] == expected_set
    ), "Incorrect exact confidence set"
    assert row["confidence"]["empty"] == (not qualities), "Empty set was hidden"
    assert row["confidence"]["width"] == expected_width, "Incorrect raw width"
    assert row["confidence"]["loss"] == (
        expected_width if qualities else 1
    ), "Empty-set primary penalty changed"
    mask = sum(
        (int(value < 10) << index)
        for index, (_, value) in enumerate(exact.candidates())
    )
    assert row["confidence"]["retained_mask"] == mask, "Incorrect retained vector mask"
    distance = min(abs(value - 10) for _, value in exact.candidates())
    close(row["confidence"]["boundary_distance"], distance, "boundary distance", 1e-10)
    close(row["wealth"]["common"], exact.common, "final common wealth")
    for arm in range(4):
        close(
            row["wealth"]["excess"][arm],
            max(exact.left[arm] - exact.right[arm], 0),
            "final excess",
        )
        close(
            row["wealth"]["reverse"][arm],
            max(exact.right[arm] - exact.left[arm], 0),
            "final reverse excess",
        )
        close(
            row["wealth"]["minima"][arm],
            min(exact.left[arm], exact.right[arm]),
            "final offset",
            1e-12,
        )
    return resolutions


def exact_binomial_upper(failures, count):
    if failures == count:
        return 1.0
    return brentq(
        lambda chance: float(bdtr(failures, count, chance)) - 0.05, 0.0, 1.0, xtol=1e-14
    )


def bootstrap_check(saved, units):
    assert (
        saved["draws"] == 2000 and saved["seed"] == 20261129
    ), "Bootstrap metadata changed"
    assert len(saved["differences"]) == 2000, "Truncated bootstrap artifact"
    assert len(saved["interval95"]) == 2, "Missing bootstrap interval endpoint"
    generator = np.random.Generator(np.random.PCG64(20261129))
    digest = hashlib.sha256()
    values = []
    for _ in range(2000):
        positions = generator.integers(
            0, units.shape[1], size=units.shape[:2], dtype=np.int64
        )
        digest.update(positions.astype("<u2").tobytes())
        sample = units[np.arange(units.shape[0])[:, None], positions]
        totals = sample.sum(axis=(0, 1))
        values.append(
            (min(int(value) for value in totals[1:]) - int(totals[0]))
            / (4 * units.shape[0] * units.shape[1])
        )
    assert (
        saved["indices_sha256"] == digest.hexdigest()
    ), "Bootstrap draw identities changed"
    assert saved["differences"] == values, "Bootstrap did not reselect all six controls"
    ordered = sorted(values)
    for probability, reported in zip((0.025, 0.975), saved["interval95"]):
        position = probability * 1999
        left = math.floor(position)
        fraction = position - left
        expected = (
            ordered[left] * (1 - fraction) + ordered[math.ceil(position)] * fraction
        )
        close(reported, expected, "bootstrap endpoint", 1e-12)


def aggregates(study, records, families=FAMILIES, replicates=128):
    lookup = {(row["regime"], row["replicate"], row["policy"]): row for row in records}
    units = np.zeros((len(families), replicates, 7), dtype=int)
    coverage = []
    for family_index, family in enumerate(families):
        for policy_index, method in enumerate(METHODS):
            rows = [
                lookup[(family, replicate, method)] for replicate in range(replicates)
            ]
            values = [row["confidence"]["loss"] for row in rows]
            units[family_index, :, policy_index] = np.array(values) * 4
            reported = study["regimes"][family][method]
            failures = sum(
                row["truth_quality"] not in row["confidence"]["qualities"]
                for row in rows
            )
            assert reported["noncoverage"] == failures, "Changed coverage numerator"
            upper = exact_binomial_upper(failures, replicates)
            close(reported["noncoverage_upper95"], upper, "binomial bound", 1e-12)
            if policy_index == 0:
                coverage.append(upper <= 0.125)
            assert (
                reported["trajectories"] == replicates
                and reported["mean_loss"] == sum(values) / replicates
            ), "Changed primary denominator"
            expected = {
                "mean_raw_width": sum(row["confidence"]["width"] for row in rows)
                / replicates,
                "empty_sets": sum(row["confidence"]["empty"] for row in rows),
                "hull_noncoverage": sum(
                    not row["confidence"]["qualities"]
                    or not row["confidence"]["qualities"][0]
                    <= row["truth_quality"]
                    <= row["confidence"]["qualities"][-1]
                    for row in rows
                ),
                "blocks": sum(len(row["events"]) for row in rows),
                "draws": sum(len(row["events"]) * 4 for row in rows),
                "spent": sum(sum(row["spent_per_arm"]) for row in rows),
                "zero_transfers": sum(
                    event["grid_index"] == 0 for row in rows for event in row["events"]
                ),
                "precision_actions": sum(
                    event["precision_fallback"]
                    for row in rows
                    for event in row["events"]
                ),
                "exact_count_outcomes_evaluated": sum(
                    event["exact_count_outcomes_evaluated"]
                    for row in rows
                    for event in row["events"]
                ),
                "entropy_log_evaluations": sum(
                    event["entropy_log_evaluations"]
                    for row in rows
                    for event in row["events"]
                ),
                "confidence_precision_fallbacks": sum(
                    event["confidence_precision_fallback"]
                    for row in rows
                    for event in row["events"]
                ),
                "no_stake_blocks": sum(
                    event["no_stake"] for row in rows for event in row["events"]
                ),
                "near_boundary_candidates": sum(
                    event["near_boundary_candidates"]
                    for row in rows
                    for event in row["events"]
                ),
                "count_outcomes_evaluated": sum(
                    event["count_outcomes_evaluated"]
                    for row in rows
                    for event in row["events"]
                ),
            }
            for key, value in expected.items():
                assert reported[key] == value, f"Changed secondary {key}"
            errors = [
                abs(
                    (
                        row["confidence"]["qualities"][0]
                        + row["confidence"]["qualities"][-1]
                    )
                    / 2
                    - row["truth_quality"]
                )
                for row in rows
                if row["confidence"]["qualities"]
            ]
            assert reported["midpoint_defined"] == len(
                errors
            ), "Changed midpoint missing denominator"
            assert reported["midpoint_absolute_error_nonempty"] == (
                sum(errors) / len(errors) if errors else None
            ), "Changed descriptive midpoint error"
            weighted_failures = 0
            weighted_width = 0.0
            for row in rows:
                mask = row["confidence"]["retained_mask"]
                weighted = sorted(
                    {
                        sum(value * weight for value, weight in zip(bits, (1, 2, 1, 4)))
                        / 8
                        for index, bits in enumerate(VECTORS.tolist())
                        if mask & (1 << index)
                    }
                )
                target = (
                    sum(
                        value * weight
                        for value, weight in zip(row["truth_bits"], (1, 2, 1, 4))
                    )
                    / 8
                )
                weighted_failures += target not in weighted
                weighted_width += weighted[-1] - weighted[0] if weighted else 0.0
            assert (
                reported["priority_noncoverage"] == weighted_failures
            ), "Changed priority-target coverage"
            assert (
                reported["priority_mean_raw_width"] == weighted_width / replicates
            ), "Changed priority width"
            assert len(reported["cost_curve"]) == 65, "Missing cost checkpoints"
            for checkpoint, budget in zip(reported["cost_curve"], range(0, 257, 4)):
                loss_sum = 0.0
                width_sum = 0.0
                for row in rows:
                    last_loss, last_width = 1.0, 1.0
                    for event in row["events"]:
                        if 256 - event["budget_after"] > budget:
                            break
                        last_loss, last_width = event["loss"], event["raw_width"]
                    loss_sum += last_loss
                    width_sum += last_width
                assert checkpoint == {
                    "cost": budget,
                    "mean_loss": loss_sum / replicates,
                    "mean_width": width_sum / replicates,
                }, "Incorrect equal-cost step curve"
            seconds = (
                sum(event["elapsed_ns"] for row in rows for event in row["events"])
                / 1e9
            )
            close(reported["selector_seconds"], seconds, "CPU observation", 1e-9)
    totals = units.sum(axis=(0, 1))
    means = {
        method: int(total) / (4 * len(families) * replicates)
        for method, total in zip(METHODS, totals)
    }
    assert study["aggregate_mean_loss"] == means, "Incorrect aggregate means"
    primary = study["primary"]
    assert (
        primary["controls"] == list(METHODS[1:]) and primary["proposed"] == METHODS[0]
    ), "Missing declared comparator"
    gain = (int(totals[1:].min()) - int(totals[0])) / (4 * len(families) * replicates)
    assert (
        primary["gain"] == gain and primary["target"] == 0.05
    ), "Incorrect primary contrast"
    strongest = [
        method
        for method, total in zip(METHODS[1:], totals[1:])
        if total == min(totals[1:])
    ]
    assert primary["strongest_controls"] == strongest, "Incorrect strongest controls"
    bootstrap_check(study["bootstrap"], units)
    assert primary["coverage_gate"] == all(coverage), "Coverage gate was changed"
    assert primary["target_met"] == (
        gain >= 0.05 and study["bootstrap"]["interval95"][0] > 0 and all(coverage)
    ), "Target result was changed"


def main():
    parser = argparse.ArgumentParser()
    parser.parse_args()
    report = {
        "result": "fail",
        "scope": "Independent exact-input, saved-observation, policy and rational-confidence replay; no model or study acquisition",
    }
    try:
        frozen = json.loads((BASE / "freeze.json").read_text())
        expected_environment = {
            "python": platform.python_version(),
            "packages": {
                name: importlib.metadata.version(name) for name in ("numpy", "scipy")
            },
        }
        assert (
            frozen["environment"] == expected_environment
        ), "Validation environment changed"
        for name, expected in frozen["files"].items():
            actual = (BASE / name).read_bytes()
            assert (
                hashlib.sha256(actual).hexdigest() == expected
            ), "Changed frozen scientific path"
            original = subprocess.check_output(
                ["git", "show", frozen["input_commit"] + ":" + name], cwd=BASE
            )
            assert actual == original, "Changed original Git input"
        expected_ids = [
            {
                "regime": family,
                "regime_index": index,
                "replicate": replicate,
                "seed": [20261128, index, replicate],
            }
            for index, family in enumerate(FAMILIES)
            for replicate in range(128)
        ]
        assert (
            json.loads((BASE / "data/trajectory-ids.json").read_text()) == expected_ids
        ), "Changed source ID or seed inventory"
        assert json.loads((BASE / "data/replay-ids.json").read_text()) == [
            row for row in expected_ids if row["replicate"] < 2
        ], "Replay examples were selected after outcomes"
        study = json.loads((BASE / "results/study.json").read_text())
        assert not study["inconclusive"], "Study contains failed executions"
        assert (
            study["freeze_sha256"]
            == hashlib.sha256((BASE / "freeze.json").read_bytes()).hexdigest()
        ), "Study used another manifest"
        raw = (BASE / "results/trajectories.jsonl.gz").read_bytes()
        assert (
            hashlib.sha256(raw).hexdigest() == study["receipt_sha256"]
        ), "Receipt file changed"
        records = [json.loads(line) for line in gzip.decompress(raw).splitlines()]
        keyset(records)
        assert study["receipt_rows"] == len(records) == 7168, "Incorrect receipt count"
        resolved = 0
        for index, row in enumerate(records, 1):
            resolved += audit_row(row)
            if index % 1024 == 0:
                print(
                    json.dumps({"audited_rows": index, "total": len(records)}),
                    flush=True,
                )
        aggregates(study, records)
        assert (
            math.isfinite(study["elapsed_seconds"]) and study["elapsed_seconds"] >= 0
        ), "Invalid study timing"
        report.update(
            {
                "result": "pass",
                "rows": len(records),
                "regimes": 8,
                "policies": 7,
                "bootstrap_draws": 2000,
                "rational_candidate_resolutions": resolved,
                "scientific_paths": len(frozen["files"]),
                "study_sha256": hashlib.sha256(
                    (BASE / "results/study.json").read_bytes()
                ).hexdigest(),
            }
        )
    except Exception as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    folder = BASE / "results"
    folder.mkdir(exist_ok=True)
    (folder / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)
    if report["result"] != "pass":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
