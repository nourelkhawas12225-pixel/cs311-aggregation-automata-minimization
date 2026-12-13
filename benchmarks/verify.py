"""Correctness check on many random automata.

    python -m benchmarks.verify

For every random automaton it checks three things:

1. the relation found is the same as the naive fixed point,
2. the minimised automaton accepts the same words up to length 6,
3. if the automaton is deterministic, the number of states matches the
   classical minimal DFA.

The numbers printed here are the ones quoted in the presentation.
"""

import sys

from minimization import examples
from minimization.aggregation import minimise
from tests import oracle


def main():
    checked = 0
    failures = []

    for seed in range(40):
        for size in (3, 4, 5, 6):
            automaton = examples.random_nfa(size, alphabet_size=2,
                                            max_out_degree=2, seed=seed * 10 + size)
            result, minimizer = minimise(automaton, prune_useless=False)
            expected = oracle.coarsest_bisimulation(automaton)
            actual = {pair for pair, merged in minimizer.relation.items() if merged}
            checked += 1
            if actual != expected:
                failures.append(("relation", seed, size))
            if oracle.language_difference(automaton, result, length=6) is not None:
                failures.append(("language", seed, size))

    for seed in range(40):
        for size in (3, 5, 7, 9):
            automaton = examples.random_dfa(size, alphabet_size=2, seed=seed * 10 + size)
            result, _minimizer = minimise(automaton, prune_useless=False)
            checked += 1
            if len(result.states) != oracle.moore_state_count(automaton):
                failures.append(("dfa size", seed, size))

    for base_size, copies in ((3, 2), (4, 3), (5, 4), (6, 4)):
        base = examples.random_dfa(base_size, seed=5)
        bloated = examples.redundant_copy(base, copies)
        result, _minimizer = minimise(bloated, prune_useless=False)
        checked += 1
        if len(result.states) != oracle.moore_state_count(base):
            failures.append(("redundant copy", base_size, copies))

    print("automata checked : %d" % checked)
    print("failures         : %d" % len(failures))
    for failure in failures[:10]:
        print("  ", failure)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
