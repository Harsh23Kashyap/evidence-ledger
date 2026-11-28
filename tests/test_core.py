from fractions import Fraction as F
import math
import unittest

import numpy as np

from src.core import (
    Wealth,
    choose,
    confidence,
    predictive,
    candidate_objectives,
    POLICIES,
)
from src.data import Oracle, inventory
from src.independent import (
    RationalEvidence,
    adaptive_tree,
    example_three,
    storey_grid,
    exact_surrogate_forecast,
)
from src.experiment import schedule
from src.evaluate import primary_ceiling
from src.precision import (
    Box,
    certify_first,
    PrecisionRequired,
    bounded_forecasts,
    certified_mask,
    wealth_boxes,
)


class EvidenceTests(unittest.TestCase):
    def test_native_recurrence_matches_direct_rational_equations(self):
        observed = Wealth()
        exact = RationalEvidence()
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
        for arm, transfer, count in actions:
            observed.update(arm, transfer, count)
            exact.apply(arm, transfer, count)
            observed.check()
            self.assertAlmostEqual(observed.common, float(exact.common), places=12)
            for actual, (_, expected) in zip(
                observed.candidate_wealth(), exact.candidates()
            ):
                self.assertTrue(
                    math.isclose(actual, float(expected), rel_tol=1e-12, abs_tol=1e-12)
                )
            self.assertEqual(
                confidence(observed)["qualities"],
                [float(value) for value in exact.qualities()],
            )

    def test_strict_threshold_rejects_equality(self):
        state = Wealth(excess=np.array([9.0, 0, 0, 0]))
        result = confidence(state)
        self.assertEqual(result["qualities"], [0, 0.25, 0.5, 0.75])
        self.assertEqual(result["boundary_distance"], 0)

    def test_unsampled_declared_universe_still_contains_four_decisions(self):
        oracle = Oracle(np.array([0.6, 0.4, 0.6, 0.4]), np.empty((0, 4)), remaining=0)
        row = schedule(oracle, "cyclic")
        self.assertEqual(row["events"], [])
        self.assertEqual(len(row["declarations"]), 4)
        self.assertEqual(row["confidence"]["retained_mask"], 65535)
        self.assertEqual(row["confidence"]["qualities"], [0, 0.25, 0.5, 0.75, 1])
        self.assertEqual(sum(item["cost"] for item in row["declarations"]), 0)

    def test_empty_set_keeps_raw_width_zero_but_primary_loss_one(self):
        state = Wealth(common=11.0, minima=np.array([10.0, 0, 0, 0]))
        self.assertEqual(confidence(state)["width"], 0)
        self.assertEqual(confidence(state)["loss"], 1)
        for method in POLICIES:
            action = choose(method, state, [0] * 4, [0] * 4, (1, 2, 4, 8), [0] * 4, 256)
            self.assertEqual(action.grid_index, 0)

    def test_zero_improvement_tie_preserves_zero_transfer(self):
        state = Wealth(common=0.0, minima=np.array([-1.0, 0, 0, 0]))
        action = choose(
            "exact_per_cost", state, [0] * 4, [0] * 4, (1, 2, 4, 8), [0] * 4, 256
        )
        self.assertEqual((action.arm, action.grid_index), (0, 0))
        before = state.snapshot()
        state.update(action.arm, action.grid_index, 4)
        self.assertEqual(before, state.snapshot())

    def test_global_tie_rule_is_not_a_chain_of_pairwise_ties(self):
        boxes = [
            Box.exact(F(3, 4) - F(15, 10**13)),
            Box.exact(F(3, 4) - F(75, 10**14)),
            Box.exact(F(3, 4)),
        ]
        self.assertEqual(certify_first(boxes), 1)
        boundary = [Box.exact(F(3, 4) - F(1, 10**12)), Box.exact(F(3, 4))]
        self.assertIsNone(certify_first(boundary))

    def test_predictive_counts_equal_exact_beta_binomial(self):
        for positives, negatives in ((0, 0), (3, 5), (13, 2), (0, 60)):
            expected = []
            for k in range(5):
                value = F(math.comb(4, k))
                for offset in range(k):
                    value *= positives + 1 + offset
                for offset in range(4 - k):
                    value *= negatives + 1 + offset
                for offset in range(4):
                    value /= positives + negatives + 2 + offset
                expected.append(float(value))
            np.testing.assert_allclose(
                predictive(positives, negatives), expected, rtol=1e-14, atol=0
            )

    def test_outward_operations_enclose_exact_rational_values(self):
        for first in range(-9, 10):
            for second in range(-7, 8):
                a, b = F(first, 17), F(second, 13)
                x, y = Box.exact(a), Box.exact(b)
                cases = [(x + y, a + b), (x - y, a - b), (x * y, a * b)]
                if b:
                    cases.append((x / y, a / b))
                for box, exact in cases:
                    self.assertLessEqual(F(float(box.low)), exact)
                    self.assertGreaterEqual(F(float(box.high)), exact)

    def test_wealth_threshold_crossing_demands_exact_arithmetic(self):
        state = Wealth(excess=np.array([9.0, 0, 0, 0]))
        with self.assertRaises(PrecisionRequired):
            certified_mask(wealth_boxes(state._exact))
        self.assertTrue(confidence(state)["precision_fallback"])

    def test_bounded_surrogate_encloses_independent_exact_expression(self):
        state = Wealth()
        independent = RationalEvidence()
        grid, _, surrogate, _ = bounded_forecasts(state._exact, 0, 3, 5)
        for index in grid:
            exact = exact_surrogate_forecast(independent, 0, int(index), 3, 5)
            self.assertLessEqual(F(float(surrogate.low[index])), exact)
            self.assertGreaterEqual(F(float(surrogate.high[index])), exact)

    def test_candidate_integration_includes_every_count_and_transfer(self):
        state = Wealth()
        grid, losses, _, _, _ = candidate_objectives(state, 0, 0, 0)
        self.assertEqual(grid.tolist(), list(range(33)))
        for index in (0, 16, 32):
            expected = F(0)
            for count in range(5):
                exact = RationalEvidence()
                exact.apply(0, index, count)
                values = exact.qualities()
                loss = values[-1] - values[0] if values else F(1)
                expected += F(1, 5) * loss
            self.assertAlmostEqual(losses[index], float(expected), places=14)

    def test_surrogate_matches_first_equation_form_without_positive_part(self):
        state = Wealth()
        exact = RationalEvidence()
        state.update(0, 16, 0)
        exact.apply(0, 16, 0)
        for arm in (0, 1):
            grid, _, surrogates, _, _ = candidate_objectives(state, arm, 3, 5)
            for index in grid:
                expected = exact_surrogate_forecast(exact, arm, int(index), 3, 5)
                self.assertAlmostEqual(surrogates[index], float(expected), places=13)

    def test_budget_and_spend_rules_are_visible_and_exact(self):
        state = Wealth()
        args = (state, [0] * 4, [0] * 4, (1, 2, 4, 8))
        self.assertIsNone(choose("cyclic", *args, [0] * 4, 3))
        self.assertEqual(choose("cyclic", *args, [0] * 4, 4, cursor=3).arm, 0)
        self.assertEqual(choose("least_spend", *args, [8, 0, 0, 0], 8).arm, 1)
        with self.assertRaises(ValueError):
            choose("exact_blind", *args, [0] * 4, 4.5)

    def test_paper_random_label_counterexample(self):
        self.assertEqual(example_three(), (F(29, 200), F(9, 200)))

    def test_exact_finite_tree_has_complete_mass_and_optional_stopping(self):
        result = adaptive_tree()
        self.assertEqual(result["mass"], 1)
        self.assertLessEqual(result["noncoverage"], F(1, 2))
        self.assertLessEqual(result["expected_true_wealth"], 1)
        self.assertGreater(len(result["stopping_lengths"]), 1)

    def test_storey_domination_finite_grid(self):
        result = storey_grid()
        self.assertEqual(result["checked"], 3888)
        self.assertGreater(result["strict"], 0)

    def test_oracle_charges_only_requested_fresh_epochs(self):
        oracle = Oracle(
            np.array([0.6, 0.4, 0.6, 0.4]),
            np.array([[0.1, 0.7, 0.8, 0.2], [0.5, 0.1, 0.3, 0.9]]),
            remaining=12,
        )
        self.assertEqual(oracle.request(0), [1, 0, 0, 1])
        self.assertEqual(oracle.remaining, 8)
        self.assertEqual(oracle.request(1), [0, 1, 1, 0])
        self.assertEqual((oracle.remaining, oracle.epoch), (0, 2))
        with self.assertRaises(ValueError):
            oracle.request(0)

    def test_noninteger_cost_or_budget_and_nonfinite_oracle_are_rejected(self):
        args = (np.array([0.6, 0.4, 0.6, 0.4]), np.full((2, 4), 0.5))
        for options in (
            {"remaining": 2.5},
            {"costs": (1, 2, 4, 0)},
            {"costs": (1, 2, 4, 8.5)},
        ):
            with self.assertRaises(ValueError):
                Oracle(*args, **options)
        with self.assertRaises(ValueError):
            Oracle(np.array([math.nan, 0.4, 0.6, 0.4]), args[1])

    def test_seed_inventory_names_every_declared_id_once(self):
        rows = inventory()
        self.assertEqual(len(rows), 1024)
        self.assertEqual(len({(row["regime"], row["replicate"]) for row in rows}), 1024)
        self.assertEqual(len({tuple(row["seed"]) for row in rows}), 1024)

    def test_actual_scheduler_cannot_read_hidden_truth_or_future_draws(self):
        class RestrictedOracle:
            costs = (1, 2, 4, 8)
            remaining = 12

            @property
            def probabilities(self):
                raise AssertionError("Scheduler read hidden truth")

            @property
            def uniforms(self):
                raise AssertionError("Scheduler read future draws")

            def request(self, arm):
                self.remaining -= 4 * self.costs[arm]
                return [1, 0, 1, 0]

        for policy in POLICIES:
            row = schedule(RestrictedOracle(), policy)
            self.assertEqual(row["status"], "ok")
            self.assertEqual(sum(row["spent_per_arm"]), 12)

    def test_malformed_observation_keeps_the_actual_failed_receipt(self):
        class FailedOracle:
            costs = (1, 2, 4, 8)
            remaining = 4

            def request(self, arm):
                self.remaining = 0
                return [1, "not-an-observation"]

        row = schedule(FailedOracle(), "cyclic")
        self.assertEqual(row["status"], "error")
        self.assertEqual(row["events"][0]["observations"], [1, "not-an-observation"])
        self.assertEqual(row["events"][0]["budget_after"], 0)
        self.assertIsNone(row["confidence"])

    def test_unexpected_oracle_error_keeps_the_pending_request(self):
        class FailedOracle:
            costs = (1, 2, 4, 8)
            remaining = 4

            def request(self, arm):
                raise RuntimeError("Authored oracle failure")

        row = schedule(FailedOracle(), "cyclic")
        self.assertEqual(row["status"], "error")
        self.assertEqual(row["events"][0]["error"]["type"], "RuntimeError")
        self.assertIsNone(row["events"][0]["observations"])

    def test_primary_ceiling_includes_every_stronger_control(self):
        units = np.full((2, 3, 7), 4, dtype=int)
        units[:, :, 0] = 2
        self.assertEqual(primary_ceiling(units), 0.5)
        units[:, :, 6] = 1
        self.assertEqual(primary_ceiling(units), -0.25)
        with self.assertRaises(ValueError):
            primary_ceiling(units[:, :, :6])


if __name__ == "__main__":
    unittest.main()
