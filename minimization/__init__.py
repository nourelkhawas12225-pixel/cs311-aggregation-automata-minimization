"""Aggregation-based minimisation of finite state automata.

A Python implementation of Algorithms 1 and 2 from

    Johanna Bjorklund and Loek Cleophas,
    "Aggregation-based minimization of finite state automata",
    Acta Informatica 58:177-194 (2021),
    published online 6 January 2020,
    DOI 10.1007/s00236-019-00363-5.

The two entry points are:

    from minimization import minimise
    result, minimizer = minimise(automaton)

    from minimization.aggregation import AggregationMinimizer
    minimizer = AggregationMinimizer(automaton)
    result = minimizer.minimize()
"""

from .automaton import NFA, nfa_from_edges, dfa_from_table
from .aggregation import AggregationMinimizer, minimise, right_hand_side

__all__ = [
    "NFA",
    "nfa_from_edges",
    "dfa_from_table",
    "AggregationMinimizer",
    "minimise",
    "right_hand_side",
]
