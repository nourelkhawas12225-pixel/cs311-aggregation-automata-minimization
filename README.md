# Aggregation-based minimization of finite state automata

A Python implementation of Algorithms 1 and 2 from the paper

> Johanna Björklund and Loek Cleophas,
> **"Aggregation-based minimization of finite state automata"**,
> *Acta Informatica* **58**, pages 177-194 (2021).
> Published online: 6 January 2020. Open access.
> DOI: [10.1007/s00236-019-00363-5](https://doi.org/10.1007/s00236-019-00363-5)

Course: CS311, individual final project.

The project has three parts:

1. the algorithm, written in Python, in the `minimization` package,
2. tests that check it against slower, obviously-correct reference versions,
3. experiments that measure what it does.

No third-party packages are needed. Python 3.8 or newer is enough.

---

## 1. What the paper does

A finite state automaton can have states that behave in exactly the same way.
Such states can be merged, and the automaton becomes smaller without changing
the language it accepts.

The usual way to find these states is **partition refinement**: start with one
big group of states and split it until every group is clean. Hopcroft's
algorithm does this very fast.

The paper goes the other way, **partition aggregation**: start with every state
in its own group, and merge groups until no more merging is possible. This is
slower, but it has a nice property: every intermediate result still accepts the
same language as the input. With partition refinement, the intermediate
automata are meaningless until the algorithm finishes.

The merging rule is **bisimulation**: two states may be merged when

* both are final or both are not final, and
* every move out of the first state can be matched by a move out of the second
  state, and the other way round, for every symbol.

The paper writes this rule as a Boolean formula and computes the largest
solution greedily. That is the whole trick.

## 2. Run it

```bash
# the paper's own example, step by step
python3 -m minimization.cli demo

# minimise an automaton from a file
python3 -m minimization.cli run examples/ends_with_ab.txt

# the built-in examples
python3 -m minimization.cli examples
```

From Python:

```python
from minimization import examples, minimise

automaton = examples.redundant_even_zeros()      # 6 states
result, minimizer = minimise(automaton)          # 2 states
print(result.describe())
print(minimizer.merged_pairs())
```

### Tests

```bash
python3 -m unittest discover -s tests -t .
```

48 tests, all passing. They check the formula code, the automata, the
algorithm, the command line, and the language equivalence on random automata.

### Experiments

```bash
python3 -m benchmarks.benchmark    # timing tables, saved to benchmarks/results.json
python3 -m benchmarks.verify       # correctness on 324 random automata
```

## 3. Sample input and output

Input (`examples/ends_with_ab.txt`) is a DFA for the words over `{a,b}` that end
with `ab`. States 1 and 3 do exactly the same thing.

```
states: 0 1 2 3
alphabet: a b
initial: 0
final: 2
transitions:
0 a 1
0 b 0
1 a 1
1 b 2
2 a 3
2 b 0
3 a 1
3 b 2
```

Output of `python3 -m minimization.cli run examples/ends_with_ab.txt`:

```
examples/ends_with_ab.txt: 4 state(s), alphabet ['a', 'b'], initial [0], final [2]
  0 --a--> [1]
  0 --b--> [0]
  1 --a--> [1]
  1 --b--> [2]
  2 --a--> [3]
  2 --b--> [0]
  3 --a--> [1]
  3 --b--> [2]

Result
minimised: 3 state(s), alphabet ['a', 'b'], initial [0], final [2]
  0 --a--> [1]
  0 --b--> [0]
  1 --a--> [1]
  1 --b--> [2]
  2 --a--> [1]
  2 --b--> [0]

  merged pairs : [(0, 0), (1, 1), (1, 3), (2, 2), (3, 1), (3, 3)]
  split pairs  : [(0, 1), (0, 2), (0, 3), (1, 0), (1, 2), (2, 0), (2, 1), (2, 3), (3, 0), (3, 2)]

  pairs of states        : 16
  calls to equiv         : 6
  nodes in the formula DAG: 19
  states before / after  : 4 / 3

  language check: identical on every word up to length 5
```

The automaton file format is the one shown above: `states:`, `alphabet:`,
`initial:`, `final:`, then `transitions:` followed by one `from symbol to` line
per transition. Lines starting with `#` are comments.

More sample outputs are in `examples/sample-output.txt`.

## 4. The two algorithms

### Algorithm 1: `minimize(M)`

```
sigma_0 := { <q,q> -> TRUE }  +  { <p,q> -> FALSE when p and q disagree on being final }
for x in all pairs of states that sigma_0 does not decide:
    equiv(x, {x})
return the automaton with the merged states
```

Code: `AggregationMinimizer.initialise_sigma` and
`AggregationMinimizer.minimize` in `minimization/aggregation.py`.
The merging at the end is `AggregationMinimizer.block_of` (union-find) plus
`NFA.aggregate`.

### Algorithm 2: `equiv(x, S)`

```
while w_x has a variable that is not in S and w_x is not yet TRUE or FALSE:
    equiv(that variable, S + {that variable})
sigma := sigma + { x -> (w_x with x replaced by TRUE) }
```

Code: `AggregationMinimizer.equiv`.

* `w_x` is the right-hand side formula for the pair `x = <p,q>`. It is built by
  `right_hand_side` and it says: every move of `p` can be answered by a move of
  `q`, and the other way round, for every symbol.
* `S` is the set of pairs that are already being worked on further up the call
  chain. It stops the recursion from going round in a circle.
* `sigma` is a dictionary from a pair of states to a formula. `TRUE` means "these
  two states may be merged", `FALSE` means "they may not".
* Replacing `x` by `TRUE` inside its own formula is what removes the cycle: we
  are guessing "yes" and recording that guess as a fact.

### Where the paper's pieces live in the code

| Paper | Code |
| --- | --- |
| Sect. 2.2, automaton `(Q, Sigma, delta, Q_I, Q_F)` | `minimization/automaton.py`, class `NFA` |
| Sect. 2.2, the merged automaton `M/E` | `NFA.aggregate` |
| Definition 2, the formula `w_x` | `right_hand_side` |
| Definition 3, maximal model | `AggregationMinimizer.minimize` (the `relation` dict) |
| Definition 5, the starting interpretation `v0` | `initialise_sigma` |
| Definition 6, DAG of formulas | `minimization/formulas.py`, class `FormulaFactory` |
| Algorithm 1 | `AggregationMinimizer.minimize` |
| Algorithm 2 | `AggregationMinimizer.equiv` |
| Sect. 4.3, optimisation for different symbol sets | `use_symbol_heuristic=True` |

## 5. Results

On the paper's own example (Fig. 1a, an NFA for `{a}*`), the code builds exactly
the formulas printed in Example 2 of the paper, and merges all three states into
one. `python3 -m minimization.cli demo` prints this walk-through.

Timings on the machine used for the experiments (Python 3.10, 3 repeats, best
run). `n` is the number of states, `r = 2` successors per state and symbol, two
symbols:

| n | pairs | calls to `equiv` | formula nodes | time |
| --- | --- | --- | --- | --- |
| 4 | 16 | 4 | 19 | 0.13 ms |
| 6 | 36 | 12 | 70 | 0.32 ms |
| 8 | 64 | 32 | 137 | 0.76 ms |
| 10 | 100 | 42 | 220 | 0.99 ms |
| 12 | 144 | 62 | 311 | 1.47 ms |
| 16 | 256 | 144 | 693 | 3.67 ms |
| 20 | 400 | 182 | 880 | 4.29 ms |
| 24 | 576 | 264 | 1313 | 6.25 ms |

Correctness, from `python3 -m benchmarks.verify`:

* 324 random automata checked, 0 failures.
* The relation found is identical to a naive fixed-point implementation.
* The minimised automaton accepts the same words up to length 6.
* For deterministic automata, the number of states is exactly the number of
  states of the classical minimal DFA.

The algorithm also recovers a small automaton from a bloated copy of it: a
4-state DFA copied 3 times (12 states) comes back as 4 states, and a 6-state DFA
copied 4 times (24 states) comes back as 5 states (that DFA was not minimal to
begin with, which is the point).

## 6. Simplifications and differences from the paper

The project follows the paper's algorithms, but a few things are simplified.
None of them changes the result; they change how fast the code runs.

1. **No in-place rewriting of the formula DAG.** Section 4.2 of the paper keeps
   one DAG and rewrites edges inside it. This implementation keeps the same
   semantics but rebuilds the substituted formula and shares equal nodes
   (hash-consing). The code is much shorter and easier to follow. The cost is a
   larger constant factor: measured on this machine, a plain fixed-point
   implementation is faster in wall-clock time at these sizes. The paper says
   the same thing about its own algorithm compared with Hopcroft's.
2. **Useless states are removed first.** The paper assumes its input automaton
   has no useless states (Sect. 2.2). `minimise()` prunes them by default, which
   follows that assumption. Pass `prune_useless=False` to run the algorithm on
   the automaton exactly as given.
3. **Formulas are simplified while they are built.** Nested `AND`s are flattened
   and repeated operands are dropped. This is logically equivalent and keeps the
   formulas small. The paper does the same kind of simplification while it
   rewrites the DAG.
4. **Only the right-hand sides are built.** `w_M` itself is never materialised,
   because the algorithm only ever looks at one `w_x` at a time. The paper's
   implementation section does the same.
5. **The order in which pairs are resolved** follows the paper's left-most-leaf
   rule, but the result does not depend on that order: Lemma 2 of the paper
   shows the maximal model is unique.
6. **Not implemented:** the lazy clause generation suggested in the conclusion,
   and the model-checking optimisations mentioned in the introduction.

It is also worth being clear about what the algorithm is *not*: it is a
bisimulation minimiser, which is a heuristic for NFAs. Exact NFA minimisation is
PSPACE-complete (Meyer and Stockmeyer), so no polynomial algorithm is expected.
For deterministic automata the two notions coincide, and the result really is
the minimal DFA.

## 7. Complexity

The paper proves `O(n^2 * r^2 * |Sigma|)` time, where `n` is the number of
states and `r` is the largest number of successors of one state on one symbol
(so `r = 1` for a DFA, which gives `O(n^2 * |Sigma|)`).

The reason is that the algorithm resolves `n^2` pairs, and each resolution walks
over the formula of that pair, which has `O(r^2 * |Sigma|)` nodes.

## 8. Files

```
minimization/
  automaton.py    the NFA class: transitions, reachability, merging, parsing
  formulas.py     propositional formulas as a shared DAG, substitution, evaluation
  aggregation.py  Algorithm 1 and Algorithm 2
  examples.py     the small automata used in the demo, the tests and the experiments
  cli.py          command line interface
tests/
  test_formulas.py    the formula code
  test_automaton.py   the automaton code
  test_aggregation.py the algorithm, including the paper's Example 2
  test_cli.py         the command line
  oracle.py           slow reference implementations used by the tests
examples/
  *.txt               sample automata
  sample-output.txt   what the tool prints for them
benchmarks/
  benchmark.py        timing tables
  verify.py           correctness on 324 random automata
  results.json        the numbers above, as JSON
QUESTIONS.md          likely questions in the discussion, with short answers
SUBMISSION.md         what to hand in, and how to put the code on GitHub
```

## 9. Reference

Johanna Björklund and Loek Cleophas. Aggregation-based minimization of finite
state automata. *Acta Informatica*, 58:177-194, 2021. Published online
6 January 2020. DOI: [10.1007/s00236-019-00363-5](https://doi.org/10.1007/s00236-019-00363-5).
Open access (CC BY 4.0).

The paper is included in the submission as
`Bjorklund-Cleophas-2020-Aggregation-based-minimization.pdf`.
