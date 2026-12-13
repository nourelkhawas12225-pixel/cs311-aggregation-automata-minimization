"""Algorithms 1 and 2 of Bjorklund & Cleophas (2020).

Algorithm 1  minimize(M)          -- the main loop
Algorithm 2  equiv(x, S)          -- resolves one pair of states

The idea in one sentence: start with every state in its own block, then keep
merging two blocks whenever the states in them behave in exactly the same way,
until nothing more can be merged.

The paper writes this as a logic problem.  There is one Boolean variable <p,q>
for every pair of states.  The variable means "p and q can be merged".

    w_M  =  AND over all pairs x of ( x -> w_x )

where w_x says: every move out of p must be matched by a move out of q, and the
other way round.  The algorithm computes the maximal model of w_M, that is, the
assignment that makes as many variables TRUE as possible.  Those TRUE variables
are exactly the pairs of states that may be merged.

Two notes on the code:

* `self.sigma` is the paper's sigma_i: a dict from a pair to a formula.
  sigma[(p, q)] = TRUE means the pair is merged, FALSE means it is split.
* `self.w` holds the right-hand sides w_x.  We never build w_M itself, because
  the algorithm only ever looks at one w_x at a time.  The paper does the same
  in Sect. 4.2.
"""

from .formulas import FormulaFactory
from .automaton import NFA


def right_hand_side(automaton, pair, factory):
    """w_x for x = <p,q>, as in Definition 2 of the paper.

        w_x = AND over symbols f of
                ( AND over p' in delta_f(p) of OR over q' in delta_f(q) of <p',q'> )
              AND
                ( AND over q' in delta_f(q) of OR over p' in delta_f(p) of <p',q'> )
    """
    p, q = pair
    clauses = []
    for symbol in automaton.alphabet:
        from_p = sorted(automaton.successors(p, symbol))
        from_q = sorted(automaton.successors(q, symbol))

        # every move of p must be answerable by a move of q ...
        for p_next in from_p:
            clause = factory.disjunction(
                [factory.variable((p_next, q_next)) for q_next in from_q]
            )
            clauses.append(clause)

        # ... and every move of q must be answerable by a move of p
        for q_next in from_q:
            clause = factory.disjunction(
                [factory.variable((p_next, q_next)) for p_next in from_p]
            )
            clauses.append(clause)

    return factory.conjunction(clauses)


class AggregationMinimizer:
    """Computes the coarsest bisimulation relation on an automaton."""

    def __init__(self, automaton, use_symbol_heuristic=False):
        self.automaton = automaton
        self.factory = FormulaFactory()
        self.sigma = {}
        self.pairs = [(p, q) for p in automaton.states for q in automaton.states]
        self.w = {pair: right_hand_side(automaton, pair, self.factory)
                  for pair in self.pairs}
        self.use_symbol_heuristic = use_symbol_heuristic
        self.equiv_calls = 0     # statistics, used by the experiments
        self.trace = []          # readable log, used by the demo

    # ------------------------------------------------------------------
    # Algorithm 1, line 2: the starting substitution sigma_0
    # ------------------------------------------------------------------
    def initialise_sigma(self):
        """sigma_0 as in Definition 5.

        <q,q>  -> TRUE   for every state q          (a state is like itself)
        <p,q>  -> FALSE  when p and q disagree on being final
        everything else is left undefined
        """
        final = self.automaton.final
        for q in self.automaton.states:
            self.sigma[(q, q)] = self.factory.TRUE
        for p in self.automaton.states:
            for q in self.automaton.states:
                if (p in final) != (q in final):
                    self.sigma[(p, q)] = self.factory.FALSE

        if self.use_symbol_heuristic:
            # Sect. 4.3: two states that do not even leave on the same symbols
            # can never be merged, so we may mark those pairs FALSE right away.
            for p in self.automaton.states:
                for q in self.automaton.states:
                    if (p, q) in self.sigma:
                        continue
                    labels_p = {s for s in self.automaton.alphabet
                                if self.automaton.successors(p, s)}
                    labels_q = {s for s in self.automaton.alphabet
                                if self.automaton.successors(q, s)}
                    if labels_p != labels_q:
                        self.sigma[(p, q)] = self.factory.FALSE

    # ------------------------------------------------------------------
    # Algorithm 2
    # ------------------------------------------------------------------
    def equiv(self, x, stack):
        """Resolve the pair x.

        `stack` is the set S of pairs we are already working on further up the
        call chain.  We look at w_x with everything we know filled in.  If it
        still mentions pairs we know nothing about, we resolve those first.
        Finally we record x, with x itself replaced by TRUE inside the formula.
        That replacement is what removes cycles.
        """
        self.equiv_calls += 1

        while True:
            formula = self.factory.substitute(self.w[x], self.sigma)
            if formula.is_constant:
                break
            nxt = self.factory.leftmost_unresolved_variable(formula, stack)
            if nxt is None:
                break
            self.equiv(nxt, stack | {nxt})

        formula = self.factory.substitute(self.w[x], self.sigma)
        # w_x sigma { x <- TRUE } : inside its own formula, x counts as TRUE.
        rhs = self.factory.substitute(formula, {x: self.factory.TRUE})
        self.sigma[x] = rhs
        self.trace.append((x, formula, rhs))

    # ------------------------------------------------------------------
    # Algorithm 1
    # ------------------------------------------------------------------
    def minimize(self):
        """Run the algorithm and return the merged automaton M/~."""
        self.initialise_sigma()

        for x in self.pairs:
            if x not in self.sigma:
                self.equiv(x, {x})

        self.relation = {x: self.factory.evaluate(self.sigma[x], self.sigma)
                         for x in self.pairs}
        return self.automaton.aggregate(self.block_of(), name="minimised")

    def block_of(self):
        """Group the states by the merged pairs, using union-find."""
        parent = {state: state for state in self.automaton.states}

        def find(state):
            while parent[state] != state:
                parent[state] = parent[parent[state]]
                state = parent[state]
            return state

        for (p, q), merged in self.relation.items():
            if merged:
                root_p, root_q = find(p), find(q)
                if root_p != root_q:
                    parent[root_p] = root_q

        roots = {}
        block_of = {}
        for state in self.automaton.states:
            root = find(state)
            block_of[state] = roots.setdefault(root, len(roots))
        return block_of

    # ------------------------------------------------------------------
    # small helpers for reporting
    # ------------------------------------------------------------------
    def merged_pairs(self):
        return sorted(pair for pair, merged in self.relation.items() if merged)

    def statistics(self):
        return {
            "states": len(self.automaton.states),
            "pairs": len(self.pairs),
            "equiv_calls": self.equiv_calls,
            "formula_nodes": self.factory.node_count,
        }


def minimise(automaton, prune_useless=True, use_symbol_heuristic=False):
    """Convenience wrapper: minimise an automaton in one call."""
    if prune_useless:
        automaton = automaton.without_useless_states()
    minimizer = AggregationMinimizer(automaton,
                                     use_symbol_heuristic=use_symbol_heuristic)
    result = minimizer.minimize()
    return result, minimizer
