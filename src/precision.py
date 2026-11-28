"""Outward arithmetic certifies choices; ambiguous cases use exact past evidence."""

from dataclasses import dataclass
from decimal import Decimal, localcontext, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
import math

import numpy as np

BITS = tuple(product((0, 1), repeat=4))
TIE = F(1, 10**12)


class PrecisionRequired(ArithmeticError):
    def __init__(self, message, ambiguous=0):
        super().__init__(message)
        self.ambiguous = ambiguous


def down(value):
    return np.nextafter(value, -np.inf)


def up(value):
    return np.nextafter(value, np.inf)


@dataclass(frozen=True)
class Box:
    low: np.ndarray
    high: np.ndarray

    @classmethod
    def point(cls, value):
        array = np.asarray(value, dtype=float)
        return cls(array, array)

    @classmethod
    def exact(cls, value):
        source = np.asarray(value, dtype=object)
        low = np.empty(source.shape)
        high = np.empty(source.shape)
        for index in np.ndindex(source.shape):
            rational = F(source[index])
            rounded = float(rational)
            converted = F.from_float(rounded)
            low[index] = (
                math.nextafter(rounded, -math.inf) if converted > rational else rounded
            )
            high[index] = (
                math.nextafter(rounded, math.inf) if converted < rational else rounded
            )
        return cls(low, high)

    def __getitem__(self, key):
        return Box(self.low[key], self.high[key])

    def __add__(self, other):
        other = other if isinstance(other, Box) else Box.point(other)
        return Box(down(self.low + other.low), up(self.high + other.high))

    __radd__ = __add__

    def __sub__(self, other):
        other = other if isinstance(other, Box) else Box.point(other)
        return Box(down(self.low - other.high), up(self.high - other.low))

    def __rsub__(self, other):
        return Box.point(other) - self

    def __mul__(self, other):
        other = other if isinstance(other, Box) else Box.point(other)
        products = (
            self.low * other.low,
            self.low * other.high,
            self.high * other.low,
            self.high * other.high,
        )
        return Box(down(np.minimum.reduce(products)), up(np.maximum.reduce(products)))

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = other if isinstance(other, Box) else Box.point(other)
        if np.any((other.low <= 0) & (other.high >= 0)):
            raise PrecisionRequired("A denominator enclosure includes zero")
        reciprocal = Box(down(1 / other.high), up(1 / other.low))
        return self * reciprocal

    def maximum(self, other):
        other = other if isinstance(other, Box) else Box.point(other)
        return Box(np.maximum(self.low, other.low), np.maximum(self.high, other.high))

    def minimum(self, other):
        return Box(np.minimum(self.low, other.low), np.minimum(self.high, other.high))

    def sum_last(self):
        total = Box.point(np.zeros(self.low.shape[:-1]))
        for index in range(self.low.shape[-1]):
            total = total + self[..., index]
        return total

    def midpoint(self):
        return self.low + (self.high - self.low) / 2


@dataclass
class ExactWealth:
    common: F
    excess: list
    reverse: list
    minima: list

    @classmethod
    def initial(cls, common, excess, reverse, minima):
        return cls(
            F(float(common)),
            [F(float(value)) for value in excess],
            [F(float(value)) for value in reverse],
            [F(float(value)) for value in minima],
        )

    def update(self, arm, grid, positive):
        transfer = self.common * F(grid, 32)
        first = (
            (self.excess[arm] + transfer)
            * F(1, 5) ** positive
            * F(9, 5) ** (4 - positive)
        )
        second = (
            (self.reverse[arm] + transfer)
            * F(9, 5) ** positive
            * F(1, 5) ** (4 - positive)
        )
        recovered = min(first, second)
        self.common = self.common - transfer + recovered
        self.minima[arm] += recovered - transfer
        self.excess[arm] = first - recovered
        self.reverse[arm] = second - recovered

    def values(self):
        return [
            self.common
            + sum(
                self.excess[index] if bit else self.reverse[index]
                for index, bit in enumerate(bits)
            )
            for bits in BITS
        ]


@lru_cache(maxsize=None)
def probabilities(positive, negative):
    denominator = math.prod(positive + negative + j for j in (2, 3, 4, 5))
    return tuple(
        F(
            math.comb(4, k)
            * math.prod(positive + j for j in range(1, k + 1))
            * math.prod(negative + j for j in range(1, 5 - k)),
            denominator,
        )
        for k in range(5)
    )


def certified_mask(values):
    yes = values.high < 10
    no = values.low >= 10
    if not np.all(yes | no):
        raise PrecisionRequired(
            "Candidate wealth crosses the strict threshold",
            int(np.count_nonzero(~(yes | no))),
        )
    return yes


def wealth_boxes(state):
    common = Box.exact(state.common)
    left = Box.exact(state.excess)
    right = Box.exact(state.reverse)
    values = common
    vectors = np.array(BITS)
    for arm in range(4):
        values = (
            values + left[arm] * vectors[:, arm] + right[arm] * (1 - vectors[:, arm])
        )
    return values


def bounded_forecasts(state, arm, positive, negative):
    indices = np.arange(1 if state.common >= 10 else 33)
    common = Box.exact(state.common)
    left = Box.exact(state.excess)
    right = Box.exact(state.reverse)
    fraction = Box.exact([F(int(index), 32) for index in indices])
    transfer = common * fraction
    growth = Box.exact([F(1, 5) ** k * F(9, 5) ** (4 - k) for k in range(5)])
    opposite = growth[::-1]
    first = (left[arm] + transfer[:, None]) * growth
    second = (right[arm] + transfer[:, None]) * opposite
    recovered = first.minimum(second)
    next_common = common * (1 - fraction[:, None]) + recovered
    next_left = (first - recovered).maximum(0)
    next_right = (second - recovered).maximum(0)
    vectors = np.array(BITS)
    values = next_common[:, :, None]
    for index in range(4):
        a = next_left[:, :, None] if index == arm else left[index]
        b = next_right[:, :, None] if index == arm else right[index]
        values = values + a * vectors[:, index] + b * (1 - vectors[:, index])
    keep = certified_mask(values)
    counts = vectors.sum(axis=1) / 4
    smallest = np.where(keep, counts, 2).min(axis=2)
    largest = np.where(keep, counts, -1).max(axis=2)
    losses = np.where(largest < 0, 1.0, largest - smallest)
    probability = Box.exact(probabilities(positive, negative))
    expected_loss = (Box.point(losses) * probability).sum_last()
    if state.common >= 10:
        return indices, expected_loss, Box.point(np.zeros(len(indices))), Box.point(0)
    eta = Box.point(0.25) / (10 - common)
    all_terms = (0.25 - eta * (left + right)).maximum(0)
    other = Box.point(0)
    for index in range(4):
        if index != arm:
            other = other + all_terms[index]
    surrogate = (
        2 * eta * (10 - next_common)
        + other
        + (0.25 - eta * (next_left + next_right)).maximum(0)
    )
    expected_surrogate = (surrogate * probability).sum_last()
    current_surrogate = 0.5 + all_terms.sum_last()
    return indices, expected_loss, expected_surrogate, current_surrogate


def certify_first(bounds):
    lower = np.array([float(box.low) for box in bounds])
    upper = np.array([float(box.high) for box in bounds])
    if not np.isfinite(lower).all() or not np.isfinite(upper).all():
        return None
    threshold = Box.exact(TIE)
    definitely_outside = float((Box.point(lower.max()) - threshold).low)
    definitely_inside = float((Box.point(upper.max()) - threshold).high)
    for index in range(len(bounds)):
        if upper[index] < definitely_outside:
            continue
        if lower[index] >= definitely_inside:
            return index
        return None
    return None


def precise_actions(state, arms, positive, negative, costs, method):
    current_values = state.values()
    current_set = [
        F(sum(bits), 4) for bits, value in zip(BITS, current_values) if value < 10
    ]
    current_loss = max(current_set) - min(current_set) if current_set else F(1)
    eta = F(1, 4) / (10 - state.common) if state.common < 10 else F(0)
    all_terms = [
        max(F(1, 4) - eta * (a + b), 0) for a, b in zip(state.excess, state.reverse)
    ]
    current_surrogate = F(1, 2) + sum(all_terms) if eta else F(0)
    actions = []
    for arm in arms:
        for grid in range(1 if state.common >= 10 else 33):
            transfer = state.common * F(grid, 32)
            loss = F(0)
            surrogate = F(0)
            for count, probability in enumerate(
                probabilities(positive[arm], negative[arm])
            ):
                a = (
                    (state.excess[arm] + transfer)
                    * F(1, 5) ** count
                    * F(9, 5) ** (4 - count)
                )
                b = (
                    (state.reverse[arm] + transfer)
                    * F(9, 5) ** count
                    * F(1, 5) ** (4 - count)
                )
                recovered = min(a, b)
                future_common = state.common - transfer + recovered
                future_left, future_right = a - recovered, b - recovered
                qualities = []
                for bits in BITS:
                    value = future_common
                    for index in range(4):
                        value += (
                            (future_left if bits[index] else future_right)
                            if index == arm
                            else (
                                state.excess[index]
                                if bits[index]
                                else state.reverse[index]
                            )
                        )
                    if value < 10:
                        qualities.append(F(sum(bits), 4))
                loss += probability * (
                    max(qualities) - min(qualities) if qualities else 1
                )
                if eta:
                    expression = 2 * eta * (10 - future_common) + sum(
                        term for index, term in enumerate(all_terms) if index != arm
                    )
                    expression += max(F(1, 4) - eta * (future_left + future_right), 0)
                    surrogate += probability * expression
            score = (
                current_loss - loss
                if method.startswith("exact")
                else current_surrogate - surrogate
            )
            if method in ("exact_per_cost", "surrogate_per_cost"):
                score /= 4 * costs[arm]
            actions.append((arm, grid, score, loss, surrogate))
    maximum = max(row[2] for row in actions)
    tied = [row for row in actions if row[2] >= maximum - TIE]
    return tied[0], [[row[0], row[1]] for row in tied]


def entropy_arm(arms, positive, negative, costs):
    for digits in (80, 160, 320):
        bounds = []
        with localcontext() as context:
            context.prec = digits
            for arm in arms:
                p = F(positive[arm] + 1, positive[arm] + negative[arm] + 2)
                logs = []
                for value in (p, 1 - p):
                    context.rounding = ROUND_FLOOR
                    lower = Decimal(value.numerator) / Decimal(value.denominator)
                    context.rounding = ROUND_CEILING
                    upper = Decimal(value.numerator) / Decimal(value.denominator)
                    logs.append((F(lower.ln().next_minus()), F(upper.ln().next_plus())))
                low = (-p * logs[0][1] - (1 - p) * logs[1][1]) / costs[arm]
                high = (-p * logs[0][0] - (1 - p) * logs[1][0]) / costs[arm]
                bounds.append((low, high))
        maximum_low = max(pair[0] for pair in bounds)
        maximum_high = max(pair[1] for pair in bounds)
        for arm, (lower, upper) in zip(arms, bounds):
            if upper < maximum_low - TIE:
                continue
            if lower >= maximum_high - TIE:
                return arm, 4 * len(arms) * ((80, 160, 320).index(digits) + 1)
            break
    raise PrecisionRequired("Entropy tie could not be certified at 320 decimal places")
