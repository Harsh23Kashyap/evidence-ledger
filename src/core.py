"""Shared-wealth acquisition with certified score comparisons."""

from dataclasses import dataclass, field
import math
import hashlib
import json

import numpy as np

from src.precision import (
    BITS,
    ExactWealth,
    PrecisionRequired,
    bounded_forecasts,
    certified_mask,
    certify_first,
    entropy_arm,
    precise_actions,
    probabilities,
    wealth_boxes,
)

ARMS = 4
BLOCK = 4
BUDGET = 256
ALPHA = 0.1
GRID = 32
TIE = 1e-12
POLICIES = (
    "exact_per_cost",
    "exact_blind",
    "surrogate_per_cost",
    "surrogate_blind",
    "cyclic",
    "least_spend",
    "entropy_per_cost",
)
LABELS = np.array(BITS, dtype=float)
QUALITY = LABELS.sum(axis=1) / ARMS


@dataclass
class Wealth:
    common: float = 1.0
    excess: np.ndarray = field(default_factory=lambda: np.zeros(ARMS))
    reverse: np.ndarray = field(default_factory=lambda: np.zeros(ARMS))
    minima: np.ndarray = field(default_factory=lambda: np.zeros(ARMS))
    _exact: ExactWealth = field(init=False, repr=False)
    _confidence: dict | None = field(default=None, init=False, repr=False)

    def __post_init__(self):
        self._exact = ExactWealth.initial(
            self.common, self.excess, self.reverse, self.minima
        )

    def check(self):
        if not math.isfinite(self.common) or self.common < 0:
            raise ArithmeticError("Invalid common wealth")
        arrays = (self.excess, self.reverse, self.minima)
        if any(
            value.shape != (ARMS,) or not np.isfinite(value).all() for value in arrays
        ):
            raise ArithmeticError("Invalid evidence shape or value")
        if (
            np.any(self.excess < 0)
            or np.any(self.reverse < 0)
            or np.any(np.minimum(self.excess, self.reverse) != 0)
        ):
            raise ArithmeticError("Invalid excess wealth")
        if not math.isclose(
            self.common, 1 + math.fsum(self.minima), rel_tol=1e-10, abs_tol=1e-10
        ):
            raise ArithmeticError("Common wealth disagrees with minimum offsets")

    def candidate_wealth(self):
        return self.common + LABELS @ self.excess + (1 - LABELS) @ self.reverse

    def snapshot(self):
        return {
            "common": self.common,
            "excess": self.excess.tolist(),
            "reverse": self.reverse.tolist(),
            "minima": self.minima.tolist(),
        }

    def update(self, arm, grid_index, positives):
        self._exact.update(arm, grid_index, positives)
        self.common = float(self._exact.common)
        self.excess = np.array([float(value) for value in self._exact.excess])
        self.reverse = np.array([float(value) for value in self._exact.reverse])
        self.minima = np.array([float(value) for value in self._exact.minima])
        self._confidence = None


def confidence(wealth):
    if wealth._confidence is not None:
        return wealth._confidence
    exact_fallback = False
    try:
        retained = certified_mask(wealth_boxes(wealth._exact))
        distance = float(np.min(np.abs(wealth.candidate_wealth() - 10)))
    except PrecisionRequired:
        exact_fallback = True
        values = wealth._exact.values()
        retained = np.array([value < 10 for value in values])
        distance = float(min(abs(value - 10) for value in values))
    qualities = sorted(set(QUALITY[retained].tolist()))
    width = qualities[-1] - qualities[0] if qualities else 0.0
    wealth._confidence = {
        "retained_mask": sum(int(flag) << index for index, flag in enumerate(retained)),
        "qualities": qualities,
        "empty": not qualities,
        "width": width,
        "loss": width if qualities else 1.0,
        "boundary_distance": distance,
        "precision_fallback": exact_fallback,
    }
    return wealth._confidence


def predictive(positive, negative):
    return np.array([float(value) for value in probabilities(positive, negative)])


def candidate_objectives(wealth, arm, positive, negative):
    grid, losses, surrogate, current = bounded_forecasts(
        wealth._exact, arm, positive, negative
    )
    return grid, losses.midpoint(), surrogate.midpoint(), float(current.midpoint()), 0


@dataclass(frozen=True)
class Action:
    arm: int
    grid_index: int
    score: float
    expected_loss: float
    expected_surrogate: float
    near_boundary_candidates: int = 0
    count_outcomes_evaluated: int = 0
    precision_fallback: bool = False
    exact_count_outcomes_evaluated: int = 0
    entropy_log_evaluations: int = 0
    precise_tie_count: int = 0
    precise_tie_sha256: str | None = None


def first_best(scores):
    values = np.asarray(scores)
    if not np.isfinite(values).all():
        raise ArithmeticError("Nonfinite objective")
    return int(np.flatnonzero(values >= values.max() - TIE)[0])


def choose(policy, wealth, positives, negatives, costs, spent, remaining, cursor=0):
    if policy not in POLICIES:
        raise ValueError("Unknown policy")
    if type(remaining) is not int or remaining < 0:
        raise ValueError("Budget must be a nonnegative integer")
    wealth.check()
    affordable = [arm for arm in range(ARMS) if BLOCK * costs[arm] <= remaining]
    if not affordable:
        return None
    entropy_work = 0
    if policy == "cyclic":
        arms = [
            next(
                (cursor + offset) % ARMS
                for offset in range(ARMS)
                if (cursor + offset) % ARMS in affordable
            )
        ]
    elif policy == "least_spend":
        arms = [min(affordable, key=lambda arm: (spent[arm], arm))]
    elif policy == "entropy_per_cost":
        selected, entropy_work = entropy_arm(affordable, positives, negatives, costs)
        arms = [selected]
    else:
        arms = affordable
    loss = confidence(wealth)["loss"]
    candidates = []
    boxes = []
    ambiguous = 0
    force_exact = False
    grids = 1 if wealth._exact.common >= 10 else GRID + 1
    evaluated = len(arms) * grids * 5
    for arm in arms:
        try:
            grid, losses, surrogates, current = bounded_forecasts(
                wealth._exact, arm, int(positives[arm]), int(negatives[arm])
            )
        except PrecisionRequired as error:
            force_exact = True
            ambiguous += error.ambiguous
            continue
        scores = loss - losses if policy.startswith("exact") else current - surrogates
        if policy in ("exact_per_cost", "surrogate_per_cost"):
            scores = scores / (4 * costs[arm])
        for index, step in enumerate(grid):
            candidates.append(
                (arm, int(step), scores[index], losses[index], surrogates[index])
            )
            boxes.append(scores[index])
    selected_index = None if force_exact else certify_first(boxes)
    if selected_index is None:
        result, ties = precise_actions(
            wealth._exact, arms, positives, negatives, costs, policy
        )
        arm, grid, score, expected_loss, expected_surrogate = result
        return Action(
            arm,
            grid,
            float(score),
            float(expected_loss),
            float(expected_surrogate),
            ambiguous,
            2 * evaluated,
            True,
            evaluated,
            entropy_work,
            len(ties),
            hashlib.sha256(
                json.dumps(ties, separators=(",", ":")).encode()
            ).hexdigest(),
        )
    arm, grid, score, expected_loss, expected_surrogate = candidates[selected_index]
    return Action(
        arm,
        grid,
        float(score.midpoint()),
        float(expected_loss.midpoint()),
        float(expected_surrogate.midpoint()),
        ambiguous,
        evaluated,
        False,
        0,
        entropy_work,
    )
