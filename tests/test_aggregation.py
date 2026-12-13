"""Tests for Algorithms 1 and 2 (minimization/aggregation.py)."""

import unittest

from minimization.aggregation import AggregationMinimizer, minimise, right_hand_side
from minimization.formulas import FormulaFactory
from minimization import examples
from tests import oracle


class PaperExampleTests(unittest.TestCase):
    """Example 2 and Fig. 1 of the paper."""

    def test_formula_for_q0_q1_matches_the_paper(self):
        automaton = examples.paper_figure_1a()
        formula = right_hand_side(automaton, (0, 1), FormulaFactory())
        self.assertEqual(
            formula.render(),
            "((<0,0> \\/ <0,2>) /\\ (<1,0> \\/ <1,2>) "
            "/\\ (<0,0> \\/ <1,0>) /\\ (<0,2> \\/ <1,2>))")

    def test_formula_after_sigma0_matches_the_paper(self):
        automaton = examples.paper_figure_1a()
        minimizer = AggregationMinimizer(automaton)
        minimizer.initialise_sigma()
        formula = minimizer.factory.substitute(minimizer.w[(0, 1)], minimizer.sigma)
        self.assertEqual(formula.render(), "((<1,0> \\/ <1,2>) /\\ (<0,2> \\/ <1,2>))")

    def test_all_three_states_are_merged(self):
        automaton = examples.paper_figure_1a()
        minimizer = AggregationMinimizer(automaton)
        result = minimizer.minimize()
        self.assertEqual(len(result.states), 1)
        self.assertEqual(len(minimizer.merged_pairs()), 9)

    def test_result_has_the_same_language_as_figure_1b(self):
        minimizer = AggregationMinimizer(examples.paper_figure_1a())
        result = minimizer.minimize()
        minimal = examples.paper_figure_1b()
        self.assertIsNone(oracle.language_difference(result, minimal, length=6))


class RelationTests(unittest.TestCase):
    """The relation computed must be the coarsest bisimulation relation."""

    def test_matches_the_naive_fixed_point_on_random_nfas(self):
        for seed in range(8):
            automaton = examples.random_nfa(5, alphabet_size=2, seed=seed)
            minimizer = AggregationMinimizer(automaton)
            minimizer.minimize()
            expected = oracle.coarsest_bisimulation(automaton)
            actual = {pair for pair, merged in minimizer.relation.items() if merged}
            self.assertEqual(actual, expected, "seed %d" % seed)

    def test_matches_the_naive_fixed_point_on_random_dfas(self):
        for seed in range(8):
            automaton = examples.random_dfa(6, alphabet_size=2, seed=seed)
            minimizer = AggregationMinimizer(automaton)
            minimizer.minimize()
            expected = oracle.coarsest_bisimulation(automaton)
            actual = {pair for pair, merged in minimizer.relation.items() if merged}
            self.assertEqual(actual, expected, "seed %d" % seed)

    def test_relation_is_an_equivalence_relation(self):
        automaton = examples.random_nfa(5, seed=3)
        minimizer = AggregationMinimizer(automaton)
        minimizer.minimize()
        relation = {pair for pair, merged in minimizer.relation.items() if merged}

        for state in automaton.states:                      # reflexive
            self.assertIn((state, state), relation)
        for p, q in relation:                               # symmetric
            self.assertIn((q, p), relation)
        for (p, q) in relation:                             # transitive
            for (q2, r) in relation:
                if q == q2:
                    self.assertIn((p, r), relation)

    def test_symbol_heuristic_gives_the_same_answer(self):
        for seed in range(4):
            automaton = examples.random_nfa(5, seed=seed)
            plain = AggregationMinimizer(automaton)
            plain.minimize()
            fast = AggregationMinimizer(automaton, use_symbol_heuristic=True)
            fast.minimize()
            self.assertEqual(plain.relation, fast.relation, "seed %d" % seed)


class LanguageTests(unittest.TestCase):
    """Merging states must never change the language."""

    def test_language_is_preserved_on_random_nfas(self):
        for seed in range(10):
            automaton = examples.random_nfa(5, alphabet_size=2, seed=seed)
            result, _minimizer = minimise(automaton)
            self.assertIsNone(
                oracle.language_difference(automaton, result, length=5),
                "seed %d" % seed)

    def test_language_is_preserved_on_random_dfas(self):
        for seed in range(10):
            automaton = examples.random_dfa(6, alphabet_size=2, seed=seed)
            result, _minimizer = minimise(automaton)
            self.assertIsNone(
                oracle.language_difference(automaton, result, length=5),
                "seed %d" % seed)

    def test_minimising_a_dfa_gives_the_classical_minimal_dfa(self):
        for seed in range(10):
            automaton = examples.random_dfa(7, alphabet_size=2, seed=seed)
            # no pruning here: Moore's algorithm keeps useless states as well
            result, _minimizer = minimise(automaton, prune_useless=False)
            self.assertEqual(len(result.states), oracle.moore_state_count(automaton),
                             "seed %d" % seed)

    def test_minimising_twice_changes_nothing(self):
        automaton = examples.redundant_even_zeros()
        once, _ = minimise(automaton)
        twice, _ = minimise(once)
        self.assertEqual(len(once.states), len(twice.states))

    def test_result_is_never_bigger(self):
        for seed in range(10):
            automaton = examples.random_nfa(6, seed=seed)
            result, _minimizer = minimise(automaton)
            self.assertLessEqual(len(result.states), len(automaton.states))


class EdgeCaseTests(unittest.TestCase):

    def test_single_state(self):
        result, minimizer = minimise(examples.paper_figure_1b())
        self.assertEqual(len(result.states), 1)
        self.assertEqual(minimizer.statistics()["pairs"], 1)

    def test_no_final_states_merge_into_one(self):
        automaton = examples.random_nfa(4, seed=1)
        automaton = type(automaton)(
            states=automaton.states, alphabet=automaton.alphabet,
            transitions=automaton.transitions, initial=automaton.initial,
            final=[], name="empty language")
        result, _ = minimise(automaton)
        self.assertEqual(len(result.states), 1)
        self.assertEqual(sorted(result.final), [])

    def test_all_states_final_and_complete_merge_into_one(self):
        automaton = examples.paper_figure_1a()
        result, _ = minimise(automaton)
        self.assertEqual(len(result.states), 1)
        self.assertTrue(result.accepts("aaa"))

    def test_redundant_state_is_merged(self):
        # states 1 and 3 of this DFA do the same thing, so 4 states become 3
        automaton = examples.ends_with_ab()
        result, _ = minimise(automaton)
        self.assertEqual(len(result.states), 3)

    def test_pruning_can_only_help(self):
        automaton = examples.redundant_even_zeros()
        without_pruning, _ = minimise(automaton, prune_useless=False)
        with_pruning, _ = minimise(automaton, prune_useless=True)
        self.assertLessEqual(len(with_pruning.states), len(without_pruning.states))

    def test_statistics_are_reported(self):
        _result, minimizer = minimise(examples.redundant_even_zeros())
        stats = minimizer.statistics()
        self.assertEqual(stats["pairs"], 36)
        self.assertGreater(stats["equiv_calls"], 0)
        self.assertGreater(stats["formula_nodes"], 0)


if __name__ == "__main__":
    unittest.main()
