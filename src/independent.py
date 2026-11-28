"""Direct rational recurrences used by fixtures and the independent audit."""

from fractions import Fraction as F
from itertools import product


class RationalEvidence:
    def __init__(self, arms=4, alpha=F(1, 10)):
        self.arms = arms
        self.alpha = alpha
        self.left = [F(0) for _ in range(arms)]
        self.right = [F(0) for _ in range(arms)]

    @property
    def common(self):
        return 1 + sum(min(a, b) for a, b in zip(self.left, self.right))

    def apply(self, arm, grid_index, positives, block=4):
        if (
            arm not in range(self.arms)
            or grid_index not in range(33)
            or positives not in range(block + 1)
        ):
            raise ValueError("Illegal rational evidence action")
        transfer = self.common * F(grid_index, 32)
        if self.common < 0 or transfer < 0 or transfer > self.common:
            raise ValueError("Illegal shared-wealth transfer")
        weight = max(self.left[arm] - self.right[arm], 0) + transfer
        reverse_weight = max(self.right[arm] - self.left[arm], 0) + transfer
        e = F(1, 5) ** positives * F(9, 5) ** (block - positives)
        ebar = F(9, 5) ** positives * F(1, 5) ** (block - positives)
        self.left[arm] += weight * (e - 1)
        self.right[arm] += reverse_weight * (ebar - 1)

    def candidates(self):
        candidates = [((), 1 + sum(self.right))]
        for left, right in zip(self.left, self.right):
            candidates = [
                (bits + (bit,), value + (left - right if bit else 0))
                for bits, value in candidates
                for bit in (0, 1)
            ]
        return candidates

    def qualities(self):
        return sorted(
            {
                F(sum(bits), self.arms)
                for bits, value in self.candidates()
                if value < 1 / self.alpha
            }
        )


def example_three():
    atoms = (
        (F(1, 10), 10, 20, (1, 0)),
        (F(9, 200), 0, 20, (1, 1)),
        (F(171, 200), 0, 0, (1, 1)),
    )
    separate_failure = F(0)
    shared_failure = F(0)
    for mass, first, second, truth in atoms:
        separate = {
            (0, 0): F(1),
            (1, 0): F(first),
            (0, 1): F(second),
            (1, 1): F(first + second, 2),
        }
        shared = {
            bits: 1 + F(bits[0] * (first - 1) + bits[1] * (second - 1), 2)
            for bits in product((0, 1), repeat=2)
        }
        target = sum(truth)
        separate_set = {sum(bits) for bits, wealth in separate.items() if wealth < 10}
        shared_set = {sum(bits) for bits, wealth in shared.items() if wealth < 10}
        separate_failure += mass * (target not in separate_set)
        shared_failure += mass * (target not in shared_set)
    return separate_failure, shared_failure


def adaptive_tree():
    """Enumerate a short two-decision, one-draw tree at fixture alpha=1/2."""
    probabilities = (F(3, 5), F(2, 5))
    leaves = []

    def visit(path, mass):
        state = RationalEvidence(arms=2, alpha=F(1, 2))
        for arm, outcome in path:
            state.apply(arm, 16, outcome, block=1)
        qualities = state.qualities()
        stopped = qualities and qualities[-1] - qualities[0] <= F(1, 2)
        if len(path) == 4 or stopped:
            true_wealth = next(
                value for bits, value in state.candidates() if bits == (1, 0)
            )
            leaves.append(
                {
                    "mass": mass,
                    "covered": F(1, 2) in qualities,
                    "wealth": true_wealth,
                    "steps": len(path),
                }
            )
            return
        arm = 0 if not path or path[-1][1] == 0 else 1
        visit(path + [(arm, 0)], mass * (1 - probabilities[arm]))
        visit(path + [(arm, 1)], mass * probabilities[arm])

    visit([], F(1))
    return {
        "mass": sum(row["mass"] for row in leaves),
        "noncoverage": sum(row["mass"] for row in leaves if not row["covered"]),
        "expected_true_wealth": sum(row["mass"] * row["wealth"] for row in leaves),
        "leaves": len(leaves),
        "stopping_lengths": sorted({row["steps"] for row in leaves}),
    }


def storey_grid():
    checked = 0
    strict = 0
    for threshold in (F(1, 10), F(1, 2), F(9, 10)):
        for values in product((F(0), F(1, 5), F(1), F(9, 5), F(10), F(20)), repeat=4):
            bound = sum(
                max((1 - threshold * value) / (4 * (1 - threshold)), 0)
                for value in values
            )
            storey = sum(value <= 1 / threshold for value in values) / (
                4 * (1 - threshold)
            )
            if bound > storey:
                raise AssertionError("Storey domination failed")
            checked += 1
            strict += bound < storey
    return {"checked": checked, "strict": strict}


def exact_surrogate_forecast(state, arm, grid, positives, negatives):
    """Use Equation 112's first expression, with eta fixed before the draw."""
    from copy import deepcopy
    import math

    eta = F(1, state.arms) / (1 / state.alpha - state.common)
    denominator = math.prod(positives + negatives + 2 + j for j in range(4))
    result = F(0)
    for count in range(5):
        probability = F(math.comb(4, count), denominator)
        probability *= math.prod(positives + 1 + j for j in range(count))
        probability *= math.prod(negatives + 1 + j for j in range(4 - count))
        future = deepcopy(state)
        future.apply(arm, grid, count)
        value = 2 * eta * (1 / state.alpha - 1)
        value += sum(
            max(
                F(1, state.arms) - eta * (left + right),
                -2 * eta * left,
                -2 * eta * right,
            )
            for left, right in zip(future.left, future.right)
        )
        result += probability * value
    return result
