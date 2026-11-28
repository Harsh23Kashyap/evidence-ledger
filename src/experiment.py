"""Execute a policy through the purchased-observation interface."""

from dataclasses import asdict
import math
from time import perf_counter_ns

from src.core import ARMS, BLOCK, Wealth, choose, confidence


def declarations():
    return [
        {
            "formal_time": 1,
            "arm": arm,
            "e": 1,
            "ebar": 1,
            "bets": [0, 0],
            "transfer": 0,
            "cost": 0,
        }
        for arm in range(ARMS)
    ]


def schedule(oracle, policy, emit=None):
    wealth = Wealth()
    positives = [0] * ARMS
    negatives = [0] * ARMS
    spent = [0] * ARMS
    cursor = 0
    events = []
    error = None
    pending = None
    try:
        while True:
            started = perf_counter_ns()
            action = choose(
                policy,
                wealth,
                positives,
                negatives,
                oracle.costs,
                spent,
                oracle.remaining,
                cursor,
            )
            elapsed = perf_counter_ns() - started
            if action is None:
                break
            if not all(
                math.isfinite(value)
                for value in (
                    action.score,
                    action.expected_loss,
                    action.expected_surrogate,
                )
            ):
                raise ArithmeticError("Nonfinite action forecast")
            no_stake = wealth.excess[action.arm] == wealth.reverse[
                action.arm
            ] == 0 and (wealth.common == 0 or action.grid_index == 0)
            pending = asdict(action) | {
                "formal_time": len(events) + 2,
                "status": "requested",
                "observations": None,
                "budget_before": oracle.remaining,
                "elapsed_ns": elapsed,
                "no_stake": bool(no_stake),
            }
            events.append(pending)
            outcomes = oracle.request(action.arm)
            pending["observations"] = outcomes
            pending["budget_after"] = oracle.remaining
            if len(outcomes) != BLOCK or any(
                type(value) is not int or value not in (0, 1) for value in outcomes
            ):
                raise ArithmeticError("Malformed observation block")
            positive = sum(outcomes)
            wealth.update(action.arm, action.grid_index, positive)
            positives[action.arm] += positive
            negatives[action.arm] += BLOCK - positive
            spent[action.arm] += BLOCK * oracle.costs[action.arm]
            cursor = (action.arm + 1) % ARMS
            wealth.check()
            pending["status"] = "ok"
            current = confidence(wealth)
            pending["retained_mask"] = current["retained_mask"]
            pending["raw_width"] = current["width"]
            pending["loss"] = current["loss"]
            pending["confidence_precision_fallback"] = current["precision_fallback"]
            if emit:
                emit(pending, wealth, current)
            pending = None
    except Exception as exception:
        error = {"type": type(exception).__name__, "message": str(exception)}
        if pending is not None:
            pending["status"] = "error"
            pending["error"] = error
    return {
        "declarations": declarations(),
        "status": "error" if error else "ok",
        "error": error,
        "events": events,
        "remaining": oracle.remaining,
        "spent_per_arm": spent,
        "positive_counts": positives,
        "negative_counts": negatives,
        "wealth": wealth.snapshot(),
        "confidence": confidence(wealth) if error is None else None,
    }
