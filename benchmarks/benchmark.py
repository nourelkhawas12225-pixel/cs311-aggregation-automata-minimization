"""Experiments for the project report.

Run from the project root:

    python -m benchmarks.benchmark

It prints three tables:

1. the built-in examples, before and after,
2. how the running time grows with the number of states,
3. the same problem solved by the naive fixed-point algorithm, for comparison.

The numbers in the presentation come from this script.
"""

import json
import platform
import sys
import time

from minimization import examples
from minimization.aggregation import AggregationMinimizer, minimise
from minimization.automaton import NFA
from tests import oracle


def time_it(function, repeats=3):
    """Shortest of `repeats` runs, to reduce noise from the machine."""
    best = None
    for _ in range(repeats):
        start = time.perf_counter()
        result = function()
        elapsed = time.perf_counter() - start
        if best is None or elapsed < best:
            best = elapsed
    return best, result


def example_table():
    """The small automata, with the number of states before and after."""
    rows = []
    cases = [
        ("Figure 1a (paper example)", examples.paper_figure_1a()),
        ("even number of zeros", examples.redundant_even_zeros()),
        ("words ending in ab", examples.ends_with_ab()),
    ]
    for name, automaton in cases:
        elapsed, (result, minimizer) = time_it(lambda a=automaton: minimise(a))
        rows.append({
            "automaton": name,
            "states_before": len(automaton.states),
            "states_after": len(result.states),
            "pairs": minimizer.statistics()["pairs"],
            "equiv_calls": minimizer.equiv_calls,
            "formula_nodes": minimizer.factory.node_count,
            "milliseconds": round(elapsed * 1000, 3),
        })
    return rows


def scaling_table(sizes=(4, 6, 8, 10, 12, 16, 20, 24), seed=7):
    """Running time of the paper's algorithm as the automaton grows."""
    rows = []
    for size in sizes:
        automaton = examples.random_nfa(size, alphabet_size=2, max_out_degree=2,
                                        seed=seed)
        # no pruning, so that the algorithm really runs on `size` states
        elapsed, (result, minimizer) = time_it(
            lambda a=automaton: minimise(a, prune_useless=False))
        rows.append({
            "states": size,
            "pairs": size * size,
            "states_after": len(result.states),
            "equiv_calls": minimizer.equiv_calls,
            "formula_nodes": minimizer.factory.node_count,
            "milliseconds": round(elapsed * 1000, 3),
        })
    return rows


def naive_comparison(sizes=(4, 5, 6, 7, 8, 9, 10), seed=7):
    """The paper's algorithm next to the naive fixed point, same automaton."""
    rows = []
    for size in sizes:
        automaton = examples.random_nfa(size, alphabet_size=2, max_out_degree=2,
                                        seed=seed)
        paper_time, (result, minimizer) = time_it(
            lambda a=automaton: minimise(a, prune_useless=False))
        naive_time, relation = time_it(
            lambda a=automaton: oracle.coarsest_bisimulation(a))
        agree = {pair for pair, merged in minimizer.relation.items() if merged} \
            == relation
        rows.append({
            "states": size,
            "paper_ms": round(paper_time * 1000, 3),
            "naive_ms": round(naive_time * 1000, 3),
            "same_relation": agree,
        })
    return rows


def redundancy_table():
    """How well the algorithm recovers a small automaton from a bloated copy."""
    rows = []
    for base_size, copies in ((4, 3), (5, 4), (6, 4), (8, 3)):
        base = examples.random_dfa(base_size, seed=11)
        bloated = examples.redundant_copy(base, copies)
        elapsed, (result, _minimizer) = time_it(
            lambda a=bloated: minimise(a, prune_useless=False))
        rows.append({
            "base_states": base_size,
            "copies": copies,
            "states_before": len(bloated.states),
            "states_after": len(result.states),
            "expected": oracle.moore_state_count(base),
            "milliseconds": round(elapsed * 1000, 3),
        })
    return rows


def print_table(title, rows):
    print()
    print(title)
    print("-" * len(title))
    if not rows:
        return
    headers = list(rows[0].keys())
    widths = [max(len(str(h)), *(len(str(row[h])) for row in rows))
              for h in headers]
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    for row in rows:
        print("  ".join(str(row[h]).ljust(w) for h, w in zip(headers, widths)))


def main():
    print("Python %s on %s" % (platform.python_version(), platform.platform()))
    tables = {
        "examples": example_table(),
        "scaling": scaling_table(),
        "naive": naive_comparison(),
        "redundancy": redundancy_table(),
    }
    print_table("Table 1. The built-in examples", tables["examples"])
    print_table("Table 2. Running time against the number of states", tables["scaling"])
    print_table("Table 3. Paper algorithm vs naive fixed point", tables["naive"])
    print_table("Table 4. Recovering a small automaton from a bloated copy",
                tables["redundancy"])

    with open("benchmarks/results.json", "w", encoding="utf-8") as handle:
        json.dump(tables, handle, indent=2)
    print("\nSaved to benchmarks/results.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
