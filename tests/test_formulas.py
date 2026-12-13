"""Tests for the formula DAG (minimization/formulas.py)."""

import unittest

from minimization.formulas import FormulaFactory


class FormulaTests(unittest.TestCase):

    def setUp(self):
        self.factory = FormulaFactory()

    def test_constants(self):
        # both TRUE and FALSE are "resolved" in the paper's words
        self.assertTrue(self.factory.TRUE.is_constant)
        self.assertTrue(self.factory.FALSE.is_constant)
        self.assertTrue(self.factory.TRUE.value)
        self.assertFalse(self.factory.FALSE.value)
        self.assertFalse(self.factory.variable((0, 1)).is_constant)

    def test_variables_are_shared(self):
        first = self.factory.variable((1, 2))
        second = self.factory.variable((1, 2))
        self.assertIs(first, second)

    def test_and_with_false_is_false(self):
        node = self.factory.conjunction(
            [self.factory.variable((0, 1)), self.factory.FALSE])
        self.assertIs(node, self.factory.FALSE)

    def test_and_drops_true(self):
        variable = self.factory.variable((0, 1))
        node = self.factory.conjunction([variable, self.factory.TRUE])
        self.assertIs(node, variable)

    def test_or_with_true_is_true(self):
        node = self.factory.disjunction(
            [self.factory.variable((0, 1)), self.factory.TRUE])
        self.assertIs(node, self.factory.TRUE)

    def test_or_drops_false(self):
        variable = self.factory.variable((0, 1))
        node = self.factory.disjunction([variable, self.factory.FALSE])
        self.assertIs(node, variable)

    def test_empty_and_is_true_and_empty_or_is_false(self):
        self.assertIs(self.factory.conjunction([]), self.factory.TRUE)
        self.assertIs(self.factory.disjunction([]), self.factory.FALSE)

    def test_repeated_operands_collapse(self):
        variable = self.factory.variable((0, 1))
        node = self.factory.conjunction([variable, variable])
        self.assertIs(node, variable)

    def test_equal_formulas_are_the_same_node(self):
        a = self.factory.conjunction(
            [self.factory.variable((0, 1)), self.factory.variable((1, 0))])
        b = self.factory.conjunction(
            [self.factory.variable((0, 1)), self.factory.variable((1, 0))])
        self.assertIs(a, b)

    def test_variables_are_collected(self):
        node = self.factory.conjunction([
            self.factory.disjunction([self.factory.variable((0, 1)),
                                      self.factory.variable((2, 3))]),
            self.factory.variable((4, 5)),
        ])
        self.assertEqual(self.factory.variables(node),
                         frozenset({(0, 1), (2, 3), (4, 5)}))

    def test_substitution_replaces_known_variables(self):
        node = self.factory.conjunction([
            self.factory.variable((0, 1)), self.factory.variable((2, 3))])
        result = self.factory.substitute(node, {(0, 1): self.factory.TRUE})
        self.assertIs(result, self.factory.variable((2, 3)))

    def test_substitution_resolves_to_constant(self):
        node = self.factory.conjunction([
            self.factory.variable((0, 1)), self.factory.variable((2, 3))])
        sigma = {(0, 1): self.factory.TRUE, (2, 3): self.factory.FALSE}
        self.assertIs(self.factory.substitute(node, sigma), self.factory.FALSE)

    def test_leftmost_unresolved_variable_skips_blocked(self):
        node = self.factory.conjunction([
            self.factory.variable((0, 1)), self.factory.variable((2, 3))])
        self.assertEqual(
            self.factory.leftmost_unresolved_variable(node, {(0, 1)}), (2, 3))
        self.assertIsNone(
            self.factory.leftmost_unresolved_variable(node, {(0, 1), (2, 3)}))

    def test_evaluate(self):
        node = self.factory.disjunction([
            self.factory.variable((0, 1)), self.factory.variable((2, 3))])
        sigma = {(0, 1): self.factory.FALSE, (2, 3): self.factory.TRUE}
        self.assertTrue(self.factory.evaluate(node, sigma))

    def test_evaluate_rejects_unresolved_variable(self):
        with self.assertRaises(ValueError):
            self.factory.evaluate(self.factory.variable((0, 1)), {})


if __name__ == "__main__":
    unittest.main()
