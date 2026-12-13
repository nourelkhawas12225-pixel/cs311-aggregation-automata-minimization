"""Tests for the automata (minimization/automaton.py)."""

import unittest

from minimization.automaton import NFA, parse_automaton
from minimization import examples


class AutomatonTests(unittest.TestCase):

    def test_accepts_words(self):
        automaton = examples.ends_with_ab()
        self.assertTrue(automaton.accepts("ab"))
        self.assertTrue(automaton.accepts("aab"))
        self.assertFalse(automaton.accepts(""))
        self.assertFalse(automaton.accepts("ba"))
        self.assertFalse(automaton.accepts("abb"))

    def test_rejects_unknown_symbols_and_bad_states(self):
        with self.assertRaises(ValueError):
            NFA(states=[0], alphabet=[], transitions={}, initial=[0], final=[])
        with self.assertRaises(ValueError):
            NFA(states=[0], alphabet=["a"], transitions={(0, "b"): [0]},
                initial=[0], final=[])
        with self.assertRaises(ValueError):
            NFA(states=[0], alphabet=["a"], transitions={(0, "a"): [5]},
                initial=[0], final=[])

    def test_is_deterministic(self):
        self.assertTrue(examples.ends_with_ab().is_deterministic())
        self.assertFalse(examples.paper_figure_1a().is_deterministic())

    def test_out_degree(self):
        self.assertEqual(examples.paper_figure_1a().out_degree(), 2)
        self.assertEqual(examples.ends_with_ab().out_degree(), 1)

    def test_useless_states(self):
        automaton = parse_automaton("""
            states: 0 1 2 3
            alphabet: a
            initial: 0
            final: 1
            transitions:
            0 a 1
            2 a 3
            3 a 3
        """)
        # 2 and 3 can never be reached from the initial state
        self.assertEqual(automaton.useless_states(), {2, 3})

        trimmed = automaton.without_useless_states()
        self.assertEqual(sorted(trimmed.states), [0, 1])

    def test_removing_useless_states_keeps_the_language(self):
        automaton = parse_automaton("""
            states: 0 1 2
            alphabet: a
            initial: 0
            final: 1
            transitions:
            0 a 1
            1 a 0
            1 a 2
            2 a 2
        """)
        trimmed = automaton.without_useless_states()
        for word in ["", "a", "aa", "aaa", "aaaa"]:
            self.assertEqual(automaton.accepts(word), trimmed.accepts(word))

    def test_aggregate_merges_states(self):
        automaton = examples.paper_figure_1a()
        merged = automaton.aggregate({0: 0, 1: 0, 2: 0}, name="one block")
        self.assertEqual(len(merged.states), 1)
        self.assertEqual(sorted(merged.final), [0])

    def test_parse_automaton(self):
        automaton = parse_automaton("""
            # a comment
            states: 0 1
            alphabet: a b
            initial: 0
            final: 1
            transitions:
            0 a 1
            1 b 1
        """)
        self.assertEqual(sorted(automaton.states), [0, 1])
        self.assertEqual(automaton.successors(0, "a"), frozenset({1}))
        self.assertEqual(automaton.successors(0, "b"), frozenset())

    def test_parse_automaton_rejects_broken_input(self):
        with self.assertRaises(ValueError):
            parse_automaton("alphabet: a\ninitial: 0\n")
        with self.assertRaises(ValueError):
            parse_automaton("states: 0\nalphabet: a\n")

    def test_to_dot_mentions_every_transition(self):
        automaton = examples.paper_figure_1a()
        dot = automaton.to_dot()
        self.assertIn("digraph", dot)
        self.assertIn('0 -> 1 [label="a"]', dot)


if __name__ == "__main__":
    unittest.main()
