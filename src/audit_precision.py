"""Independent original-equation objectives for ambiguous acquisition choices."""

from copy import deepcopy
from decimal import Decimal, localcontext, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as F
import math


def entropy_choice(arms, positive, negative):
    for attempt, digits in enumerate((80, 160, 320), 1):
        ranges = []
        for arm in arms:
            p = F(positive[arm] + 1, positive[arm] + negative[arm] + 2)
            low, high = F(0), F(0)
            for weight in (p, 1 - p):
                with localcontext() as context:
                    context.prec = digits
                    context.rounding = ROUND_FLOOR
                    a = Decimal(weight.numerator) / weight.denominator
                    context.rounding = ROUND_CEILING
                    b = Decimal(weight.numerator) / weight.denominator
                    lower_log, upper_log = F(a.ln().next_minus()), F(b.ln().next_plus())
                low -= weight * upper_log
                high -= weight * lower_log
            ranges.append((arm, low / (1, 2, 4, 8)[arm], high / (1, 2, 4, 8)[arm]))
        best_low = max(row[1] for row in ranges)
        best_high = max(row[2] for row in ranges)
        for arm, low, high in ranges:
            if high < best_low - F(1, 10**12):
                continue
            if low >= best_high - F(1, 10**12):
                return arm, 4 * len(arms) * attempt
            break
    raise AssertionError("Independent entropy tie remains unresolved")


def arms_for_method(method, positive, negative, spent, remaining, cursor):
    affordable = [arm for arm in range(4) if 4 * (1, 2, 4, 8)[arm] <= remaining]
    if not affordable:
        return [], 0
    if method == "cyclic":
        return [
            next(
                (cursor + offset) % 4
                for offset in range(4)
                if (cursor + offset) % 4 in affordable
            )
        ], 0
    if method == "least_spend":
        return [min(affordable, key=lambda arm: (spent[arm], arm))], 0
    if method == "entropy_per_cost":
        arm, work = entropy_choice(affordable, positive, negative)
        return [arm], work
    return affordable, 0


def precise_choice(method, exact, positive, negative, spent, remaining, cursor):
    arms, _ = arms_for_method(method, positive, negative, spent, remaining, cursor)
    qualities = exact.qualities()
    current_loss = qualities[-1] - qualities[0] if qualities else F(1)
    eta = F(1, 4) / (10 - exact.common) if exact.common < 10 else F(0)
    current_surrogate = (
        2 * eta * 9
        + sum(
            max(F(1, 4) - eta * (a + b), -2 * eta * a, -2 * eta * b)
            for a, b in zip(exact.left, exact.right)
        )
        if eta
        else F(0)
    )
    choices = []
    for arm in arms:
        denominator = math.prod(positive[arm] + negative[arm] + j for j in (2, 3, 4, 5))
        for grid in range(1 if exact.common >= 10 else 33):
            loss, surrogate = F(0), F(0)
            for count in range(5):
                probability = F(
                    math.comb(4, count)
                    * math.prod(positive[arm] + j for j in range(1, count + 1))
                    * math.prod(negative[arm] + j for j in range(1, 5 - count)),
                    denominator,
                )
                future = deepcopy(exact)
                future.apply(arm, grid, count)
                values = future.qualities()
                loss += probability * (values[-1] - values[0] if values else 1)
                if eta:
                    expression = 2 * eta * 9 + sum(
                        max(F(1, 4) - eta * (a + b), -2 * eta * a, -2 * eta * b)
                        for a, b in zip(future.left, future.right)
                    )
                    surrogate += probability * expression
            score = (
                current_loss - loss
                if method.startswith("exact")
                else current_surrogate - surrogate
            )
            if method in ("exact_per_cost", "surrogate_per_cost"):
                score /= 4 * (1, 2, 4, 8)[arm]
            choices.append((arm, grid, score, loss, surrogate))
    maximum = max(choice[2] for choice in choices)
    tied = [choice for choice in choices if choice[2] >= maximum - F(1, 10**12)]
    selected = tied[0]
    return (selected[0], selected[1], *[float(value) for value in selected[2:]]), [
        [choice[0], choice[1]] for choice in tied
    ]
