"""Command line interface.

    python -m minimization.cli examples
    python -m minimization.cli demo
    python -m minimization.cli run examples/ends_with_ab.txt
    python -m minimization.cli run examples/ends_with_ab.txt --no-prune

Every command prints the input automaton, the result and the statistics, so
the output can be used directly as a sample input / output pair.
"""

import argparse
import itertools
import sys

from .aggregation import AggregationMinimizer, minimise
from .automaton import parse_automaton
from . import examples as built_in


BUILT_IN_EXAMPLES = {
    "figure-1a": built_in.paper_figure_1a,
    "figure-1b": built_in.paper_figure_1b,
    "even-zeros": built_in.redundant_even_zeros,
    "ends-with-ab": built_in.ends_with_ab,
}


def show_relation(minimizer):
    """Print the final relation: which pairs of states were merged."""
    merged = minimizer.merged_pairs()
    split = [pair for pair, value in sorted(minimizer.relation.items()) if not value]
    print("  merged pairs : %s" % (merged,))
    print("  split pairs  : %s" % (split,))


def words_up_to(alphabet, length):
    for size in range(length + 1):
        for word in itertools.product(alphabet, repeat=size):
            yield word


def check_language(before, after, length=5):
    """Compare the two automata on every word up to `length`."""
    for word in words_up_to(before.alphabet, length):
        if before.accepts(word) != after.accepts(word):
            return word
    return None


def print_statistics(minimizer, before, after):
    stats = minimizer.statistics()
    print("  pairs of states        : %d" % stats["pairs"])
    print("  calls to equiv         : %d" % stats["equiv_calls"])
    print("  nodes in the formula DAG: %d" % stats["formula_nodes"])
    print("  states before / after  : %d / %d"
          % (len(before.states), len(after.states)))


def run(automaton, prune=True):
    print(automaton.describe())
    print()

    result, minimizer = minimise(automaton, prune_useless=prune)

    print("Result")
    print(result.describe())
    print()
    show_relation(minimizer)
    print()
    print_statistics(minimizer, automaton, result)
    print()

    witness = check_language(automaton, result, length=5)
    if witness is None:
        print("  language check: identical on every word up to length 5")
    else:
        print("  language check: DIFFERENT on %s" % (witness,))
    return result, minimizer


def demo():
    """Walk through Example 2 of the paper, step by step."""
    automaton = built_in.paper_figure_1a()

    print("=" * 70)
    print("Example 2 of the paper: an NFA for the language {a}*")
    print("=" * 70)
    print()
    print(automaton.describe())
    print()

    minimizer = AggregationMinimizer(automaton)

    print("Step 1. The starting substitution sigma_0")
    minimizer.initialise_sigma()
    for (p, q), value in sorted(minimizer.sigma.items()):
        reason = "a state is like itself" if p == q else "one is final, the other is not"
        print("  <%d,%d> = %-1s   (%s)" % (p, q, value.render(), reason))
    print()

    print("Step 2. The formula w_<0,1>, before and after sigma_0 is filled in")
    print("  w_<0,1>        = %s" % minimizer.w[(0, 1)].render())
    print("  w_<0,1> sigma_0 = %s"
          % minimizer.factory.substitute(minimizer.w[(0, 1)], minimizer.sigma).render())
    print()

    print("Step 3. Run the algorithm")
    minimizer.minimize()
    for index, (pair, before, after) in enumerate(minimizer.trace[:12], start=1):
        print("  %2d. sigma[<%d,%d>] := %s" % (index, pair[0], pair[1], after.render()))
    if len(minimizer.trace) > 12:
        print("      ... %d more updates" % (len(minimizer.trace) - 12))
    print()

    print("Step 4. What we learned about the pairs")
    show_relation(minimizer)
    print()

    print("Step 5. Merge the blocks and compare with the minimal NFA")
    result = automaton.aggregate(minimizer.block_of(), name="minimised")
    print(result.describe())
    print()
    print_statistics(minimizer, automaton, result)
    print()
    witness = check_language(automaton, result, length=5)
    print("  language check: %s"
          % ("identical on every word up to length 5" if witness is None
             else "DIFFERENT on %s" % (witness,)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("demo", help="walk through Example 2 of the paper")
    sub.add_parser("examples", help="list the built-in automata")

    run_parser = sub.add_parser("run", help="minimise an automaton")
    run_parser.add_argument("file", help="automaton file, or a built-in name")
    run_parser.add_argument("--no-prune", action="store_true",
                            help="keep useless states instead of removing them")
    run_parser.add_argument("--symbol-heuristic", action="store_true",
                            help="use the optimisation from Sect. 4.3")

    args = parser.parse_args(argv)

    if args.command == "demo":
        demo()
        return 0

    if args.command == "examples":
        for name in sorted(BUILT_IN_EXAMPLES):
            print(name)
        return 0

    if args.file in BUILT_IN_EXAMPLES:
        automaton = BUILT_IN_EXAMPLES[args.file]()
    else:
        with open(args.file, "r", encoding="utf-8") as handle:
            automaton = parse_automaton(handle.read(), name=args.file)

    result, minimizer = run(automaton, prune=not args.no_prune)
    return 0 if result is not None else 1


if __name__ == "__main__":
    sys.exit(main())
