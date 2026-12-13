"""Propositional formulas over state-pair variables.

The paper (Sect. 4.2, Definition 6) stores the formulas in a directed acyclic
graph (DAG) so that equal sub-formulas are shared instead of copied.  This
module does the same: every formula is an immutable node, and the factory
returns the *same* node object whenever the same formula is built twice.

Only the fragment the paper needs is implemented:

    formula ::= TRUE | FALSE | <p,q> | AND(formula*) | OR(formula*)

Variables are pairs of states, written <p,q>.  They are stored as tuples of
state indices, so the variable <3,7> is the tuple (3, 7).
"""

TRUE_KIND = "true"
FALSE_KIND = "false"
AND_KIND = "and"
OR_KIND = "or"
VAR_KIND = "var"


class Formula:
    """One node of the formula DAG.

    kind     : one of the five constants above
    children : tuple of Formula, the operands of AND / OR (empty otherwise)
    var      : the state pair (p, q) for a variable node, else None
    uid      : a unique integer, used for hashing, caching and printing
    """

    __slots__ = ("kind", "children", "var", "uid")

    def __init__(self, kind, children, var, uid):
        self.kind = kind
        self.children = children
        self.var = var
        self.uid = uid

    @property
    def is_constant(self):
        """True when the node is already TRUE or FALSE (the paper: "resolved")."""
        return self.kind in (TRUE_KIND, FALSE_KIND)

    @property
    def value(self):
        """The Boolean value of a constant node, else None."""
        if self.kind == TRUE_KIND:
            return True
        if self.kind == FALSE_KIND:
            return False
        return None

    def __repr__(self):
        return self.render()

    def render(self, max_depth=8):
        """Readable text form, cut off at max_depth to avoid huge prints."""
        if max_depth <= 0:
            return "..."
        if self.kind == VAR_KIND:
            return "<%d,%d>" % self.var
        if self.kind == TRUE_KIND:
            return "T"
        if self.kind == FALSE_KIND:
            return "F"
        joiner = " /\\ " if self.kind == AND_KIND else " \\/ "
        inner = joiner.join(c.render(max_depth - 1) for c in self.children)
        return "(" + inner + ")"


class FormulaFactory:
    """Builds and caches formula nodes, and applies substitutions to them.

    A substitution is a dict mapping a state pair (p, q) to a Formula.  This is
    the paper's sigma: it records what we already know about the pair.
    """

    def __init__(self):
        self._table = {}
        self._var_nodes = {}
        self._vars_cache = {}
        self._next_uid = 0
        self.TRUE = self._new(TRUE_KIND, (), None)
        self.FALSE = self._new(FALSE_KIND, (), None)
        self._table[(TRUE_KIND, ())] = self.TRUE
        self._table[(FALSE_KIND, ())] = self.FALSE

    # ------------------------------------------------------------------
    # building nodes
    # ------------------------------------------------------------------
    def _new(self, kind, children, var):
        node = Formula(kind, children, var, self._next_uid)
        self._next_uid += 1
        return node

    def variable(self, pair):
        """Return the shared leaf node for the variable <p,q>."""
        node = self._var_nodes.get(pair)
        if node is None:
            node = self._new(VAR_KIND, (), pair)
            self._var_nodes[pair] = node
        return node

    def conjunction(self, children):
        """AND of the given formulas, simplified and cached."""
        return self._combine(AND_KIND, children)

    def disjunction(self, children):
        """OR of the given formulas, simplified and cached."""
        return self._combine(OR_KIND, children)

    def _combine(self, kind, children):
        # An AND with a FALSE child is FALSE; an AND with a TRUE child can drop
        # that child.  For OR it is the other way round.  These are the
        # simplifications the paper applies while it rewrites the DAG.
        absorbing = self.FALSE if kind == AND_KIND else self.TRUE
        neutral = self.TRUE if kind == AND_KIND else self.FALSE

        flat = []
        for child in children:
            if child is absorbing:
                return absorbing
            if child is neutral:
                continue
            if child.kind == kind:            # flatten  (a /\ b) /\ c  ->  a /\ b /\ c
                flat.extend(child.children)
            else:
                flat.append(child)

        unique, seen = [], set()
        for child in flat:                    # drop repeated operands  (a /\ a -> a)
            if child.uid not in seen:
                seen.add(child.uid)
                unique.append(child)

        if not unique:
            return neutral                    # empty AND is TRUE, empty OR is FALSE
        if len(unique) == 1:
            return unique[0]

        key = (kind, tuple(c.uid for c in unique))
        node = self._table.get(key)
        if node is None:
            node = self._new(kind, tuple(unique), None)
            self._table[key] = node
        return node

    # ------------------------------------------------------------------
    # reading nodes
    # ------------------------------------------------------------------
    def variables(self, node):
        """The set of state pairs that occur in the formula."""
        cached = self._vars_cache.get(node.uid)
        if cached is not None:
            return cached
        found = set()
        stack = [node]
        while stack:
            current = stack.pop()
            if current.kind == VAR_KIND:
                found.add(current.var)
            elif not current.is_constant:
                stack.extend(current.children)
        result = frozenset(found)
        self._vars_cache[node.uid] = result
        return result

    def leftmost_unresolved_variable(self, node, blocked):
        """First variable of the formula that is not in `blocked`.

        The paper picks the left-most leaf of the DAG that is neither resolved
        nor already on the call stack.  Any choice gives the same final result
        (Lemma 2: the maximal model is unique); the order only affects speed.
        """
        stack = [node]
        while stack:
            current = stack.pop()
            if current.kind == VAR_KIND:
                if current.var not in blocked:
                    return current.var
            elif not current.is_constant:
                stack.extend(reversed(current.children))   # keep left-to-right order
        return None

    # ------------------------------------------------------------------
    # substitution
    # ------------------------------------------------------------------
    def substitute(self, node, sigma):
        """Return node * sigma: replace every variable that sigma knows about."""
        return self._substitute(node, sigma, {}, set())

    def _substitute(self, node, sigma, memo, in_progress):
        if node.uid in memo:
            return memo[node.uid]

        if node.is_constant:
            result = node
        elif node.kind == VAR_KIND:
            replacement = sigma.get(node.var)
            if replacement is None:
                result = node
            else:
                if node.uid in in_progress:
                    raise RuntimeError(
                        "cyclic substitution at variable %r: the algorithm's "
                        "invariant (Lemma 5) should make this impossible" % (node.var,)
                    )
                in_progress.add(node.uid)
                result = self._substitute(replacement, sigma, memo, in_progress)
                in_progress.discard(node.uid)
        else:
            children = [self._substitute(c, sigma, memo, in_progress)
                        for c in node.children]
            result = self._combine(node.kind, children)

        memo[node.uid] = result
        return result

    # ------------------------------------------------------------------
    # evaluation
    # ------------------------------------------------------------------
    def evaluate(self, node, sigma):
        """Truth value of a formula under a total substitution."""
        return self._evaluate(node, sigma, {}, set())

    def _evaluate(self, node, sigma, memo, in_progress):
        if node.is_constant:
            return node.value
        if node.uid in memo:
            return memo[node.uid]
        if node.uid in in_progress:
            raise RuntimeError("cycle while evaluating %r" % (node,))

        in_progress.add(node.uid)
        if node.kind == VAR_KIND:
            if node.var not in sigma:
                raise ValueError("variable %r is not resolved" % (node.var,))
            value = self._evaluate(sigma[node.var], sigma, memo, in_progress)
        elif node.kind == AND_KIND:
            value = all(self._evaluate(c, sigma, memo, in_progress)
                        for c in node.children)
        else:
            value = any(self._evaluate(c, sigma, memo, in_progress)
                        for c in node.children)
        in_progress.discard(node.uid)

        memo[node.uid] = value
        return value

    @property
    def node_count(self):
        """How many distinct nodes the DAG holds (useful for the experiments)."""
        return self._next_uid
