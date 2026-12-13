"""Finite state automata, as defined in Sect. 2.2 of the paper.

A nondeterministic finite state automaton (NFA) is a tuple

    M = (Q, Sigma, delta, Q_I, Q_F)

where Q is a finite set of states, Sigma is the alphabet, delta tells us where
a symbol takes us, Q_I are the initial states and Q_F the final states.

States are stored as integers 0..n-1.  That keeps the code short and makes the
pairs <p,q> cheap to hash.
"""


class NFA:
    """An NFA with states numbered 0, 1, 2, ...

    transitions: dict  (state, symbol) -> frozenset of successor states
    initial    : frozenset of initial states
    final      : frozenset of final (accepting) states
    """

    def __init__(self, states, alphabet, transitions, initial, final, name="M"):
        self.name = name
        self.states = tuple(states)
        self.alphabet = tuple(alphabet)
        self.transitions = {
            key: frozenset(targets)
            for key, targets in transitions.items()
            if targets
        }
        self.initial = frozenset(initial)
        self.final = frozenset(final)
        self._check()

    def _check(self):
        known = set(self.states)
        if not known:
            raise ValueError("an automaton needs at least one state")
        if not self.alphabet:
            raise ValueError("the alphabet must be a finite non-empty set")
        if not self.initial <= known:
            raise ValueError("initial states must be states of the automaton")
        if not self.final <= known:
            raise ValueError("final states must be states of the automaton")
        for (state, symbol), targets in self.transitions.items():
            if state not in known:
                raise ValueError("transition leaves unknown state %r" % (state,))
            if symbol not in self.alphabet:
                raise ValueError("symbol %r is not in the alphabet" % (symbol,))
            if not targets <= known:
                raise ValueError("transition enters an unknown state")

    # ------------------------------------------------------------------
    # basic queries
    # ------------------------------------------------------------------
    def successors(self, state, symbol):
        """delta_symbol(state): the set of states reachable in one step."""
        return self.transitions.get((state, symbol), frozenset())

    def accepts(self, word):
        """True if the automaton accepts `word` (a sequence of symbols)."""
        current = set(self.initial)
        for symbol in word:
            nxt = set()
            for state in current:
                nxt |= self.successors(state, symbol)
            current = nxt
            if not current:
                return False
        return bool(current & self.final)

    def is_deterministic(self):
        """At most one initial state and at most one successor per step."""
        if len(self.initial) > 1:
            return False
        return all(len(targets) <= 1 for targets in self.transitions.values())

    def out_degree(self):
        """r of the paper: the largest number of successors of one state on one symbol."""
        if not self.transitions:
            return 0
        return max(len(targets) for targets in self.transitions.values())

    # ------------------------------------------------------------------
    # reachability, used only to prune states before minimising
    # ------------------------------------------------------------------
    def reachable_states(self):
        """States we can actually reach from an initial state."""
        seen = set(self.initial)
        stack = list(self.initial)
        while stack:
            state = stack.pop()
            for symbol in self.alphabet:
                for target in self.successors(state, symbol):
                    if target not in seen:
                        seen.add(target)
                        stack.append(target)
        return seen

    def co_reachable_states(self):
        """States from which some final state can still be reached."""
        reverse = {state: set() for state in self.states}
        for (state, _symbol), targets in self.transitions.items():
            for target in targets:
                reverse[target].add(state)
        seen = set(self.final)
        stack = list(self.final)
        while stack:
            state = stack.pop()
            for previous in reverse[state]:
                if previous not in seen:
                    seen.add(previous)
                    stack.append(previous)
        return seen

    def useless_states(self):
        """States that are not both reachable and co-reachable (Sect. 2.2)."""
        return set(self.states) - (self.reachable_states() & self.co_reachable_states())

    def without_useless_states(self):
        """Copy of this automaton with the useless states deleted.

        The paper assumes its input has no useless states; pruning first keeps
        the result identical to the paper's and removes work nobody needs.
        """
        keep = sorted(self.reachable_states() & self.co_reachable_states())
        if len(keep) == len(self.states):
            return self
        if not keep:
            # The automaton accepts nothing, so every state is useless.  The
            # smallest automaton for the empty language is one non-final state.
            return NFA(states=[0], alphabet=self.alphabet, transitions={},
                       initial=[0], final=[], name=self.name)
        renumber = {old: new for new, old in enumerate(keep)}
        transitions = {}
        for (state, symbol), targets in self.transitions.items():
            if state in renumber:
                kept = frozenset(renumber[t] for t in targets if t in renumber)
                if kept:
                    transitions[(renumber[state], symbol)] = kept
        return NFA(
            states=range(len(keep)),
            alphabet=self.alphabet,
            transitions=transitions,
            initial=[renumber[s] for s in self.initial if s in renumber],
            final=[renumber[s] for s in self.final if s in renumber],
            name=self.name,
        )

    # ------------------------------------------------------------------
    # building the aggregated automaton M/E  (Sect. 2.2)
    # ------------------------------------------------------------------
    def aggregate(self, block_of, name=None):
        """Merge states that share a block.

        block_of: dict state -> block id.  The result is the automaton M/E from
        Sect. 2.2: the blocks become the states, and a transition between two
        blocks exists when some transition between their members exists.
        """
        blocks = sorted(set(block_of.values()))
        renumber = {block: i for i, block in enumerate(blocks)}

        transitions = {}
        for (state, symbol), targets in self.transitions.items():
            source = renumber[block_of[state]]
            for target in targets:
                transitions.setdefault((source, symbol), set()).add(
                    renumber[block_of[target]]
                )

        return NFA(
            states=range(len(blocks)),
            alphabet=self.alphabet,
            transitions=transitions,
            initial=sorted({renumber[block_of[s]] for s in self.initial}),
            final=sorted({renumber[block_of[s]] for s in self.final}),
            name=name or (self.name + "/~"),
        )

    # ------------------------------------------------------------------
    # helpers for printing
    # ------------------------------------------------------------------
    def describe(self):
        """A few lines of text that show the automaton."""
        lines = ["%s: %d state(s), alphabet %s, initial %s, final %s"
                 % (self.name, len(self.states), list(self.alphabet),
                    sorted(self.initial), sorted(self.final))]
        for (state, symbol), targets in sorted(self.transitions.items()):
            lines.append("  %d --%s--> %s" % (state, symbol, sorted(targets)))
        return "\n".join(lines)

    def to_dot(self, name=None):
        """Graphviz source, handy for drawing the automaton in the slides."""
        name = name or self.name
        lines = ["digraph %s {" % name.replace("-", "_"),
                 "  rankdir=LR;",
                 '  node [shape=circle, fontname="Helvetica"];']
        for state in self.states:
            shape = "doublecircle" if state in self.final else "circle"
            lines.append('  %d [shape=%s, label="%d"];' % (state, shape, state))
        for state in self.initial:
            lines.append("  start_%d [shape=point];" % state)
            lines.append("  start_%d -> %d;" % (state, state))
        for (state, symbol), targets in sorted(self.transitions.items()):
            for target in sorted(targets):
                lines.append('  %d -> %d [label="%s"];' % (state, target, symbol))
        lines.append("}")
        return "\n".join(lines)


def nfa_from_edges(states, alphabet, edges, initial, final, name="M"):
    """Small convenience builder: edges is a list of (from, symbol, to)."""
    transitions = {}
    for source, symbol, target in edges:
        transitions.setdefault((source, symbol), set()).add(target)
    return NFA(states, alphabet, transitions, initial, final, name=name)


def dfa_from_table(transitions, alphabet, final, name="M"):
    """Build a deterministic automaton.

    transitions: dict (state, symbol) -> state
    State 0 is the initial state.
    """
    states = sorted({state for (state, _symbol) in transitions}
                    | {target for target in transitions.values()}
                    | set(final))
    edges = [(state, symbol, target)
             for (state, symbol), target in transitions.items()]
    return nfa_from_edges(states, alphabet, edges, [0], final, name=name)


def parse_automaton(text, name="M"):
    """Read an automaton from a small text format.

    Example input:

        states: 0 1 2
        alphabet: a b
        initial: 0
        final: 2
        transitions:
        0 a 1
        0 b 0
        1 b 2

    Blank lines and lines starting with # are ignored.
    """
    states, alphabet, initial, final = None, None, [], []
    edges = []
    in_transitions = False

    for raw_line in text.splitlines():
        line = raw_line.split("#")[0].strip()
        if not line:
            continue
        lowered = line.lower()
        if lowered.startswith("states:"):
            states = [int(part) for part in line.split(":", 1)[1].split()]
        elif lowered.startswith("alphabet:"):
            alphabet = line.split(":", 1)[1].split()
        elif lowered.startswith("initial:"):
            initial = [int(part) for part in line.split(":", 1)[1].split()]
        elif lowered.startswith("final:"):
            final = [int(part) for part in line.split(":", 1)[1].split()]
        elif lowered.startswith("transitions:"):
            in_transitions = True
        elif in_transitions:
            source, symbol, target = line.split()
            edges.append((int(source), symbol, int(target)))
        else:
            raise ValueError("cannot read line: %r" % (raw_line,))

    if states is None or alphabet is None:
        raise ValueError("the file must give 'states:' and 'alphabet:'")
    if not initial:
        raise ValueError("the file must give at least one initial state")

    return nfa_from_edges(states, alphabet, edges, initial, final, name=name)
