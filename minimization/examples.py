"""Small automata used by the demo, the tests and the experiments."""

import random

from .automaton import NFA, nfa_from_edges


def paper_figure_1a():
    """The non-minimal NFA from Fig. 1a of the paper (Example 2).

    Language {a}*.  Every state is final, and the three states behave in
    exactly the same way, so all of them can be merged into one.
    """
    return nfa_from_edges(
        states=[0, 1, 2],
        alphabet=["a"],
        edges=[
            (0, "a", 0), (0, "a", 1),
            (1, "a", 0), (1, "a", 2),
            (2, "a", 1),
        ],
        initial=[0],
        final=[0, 1, 2],
        name="Figure 1a",
    )


def paper_figure_1b():
    """The minimal NFA for {a}* from Fig. 1b of the paper."""
    return nfa_from_edges(
        states=[0],
        alphabet=["a"],
        edges=[(0, "a", 0)],
        initial=[0],
        final=[0],
        name="Figure 1b",
    )


def redundant_even_zeros():
    """A non-minimal DFA for "the number of 0s is even".

    The minimal automaton needs only 2 states (even / odd).  This one has 6,
    because every state is there three times, so the answer must be 2 states.
    """
    base = NFA(
        states=[0, 1],
        alphabet=["0", "1"],
        transitions={
            (0, "0"): {1}, (0, "1"): {0},
            (1, "0"): {0}, (1, "1"): {1},
        },
        initial=[0],
        final=[0],
        name="even zeros (2 states)",
    )
    return redundant_copy(base, 3)


def ends_with_ab():
    """A non-minimal DFA for "the word ends with ab" over {a,b}.

    States 1 and 3 behave in exactly the same way, so 4 states become 3.
    """
    return nfa_from_edges(
        states=[0, 1, 2, 3],
        alphabet=["a", "b"],
        edges=[
            (0, "a", 1), (0, "b", 0),
            (1, "a", 1), (1, "b", 2),
            (2, "a", 3), (2, "b", 0),
            (3, "a", 1), (3, "b", 2),
        ],
        initial=[0],
        final=[2],
        name="ends with ab",
    )


def random_dfa(n_states, alphabet_size=2, final_probability=0.4, seed=0):
    """A random complete DFA in which every state is reachable."""
    rng = random.Random(seed)
    alphabet = [chr(ord("a") + i) for i in range(alphabet_size)]
    transitions = {}

    # a random tree first, so that every state can be reached
    for state in range(1, n_states):
        parent = rng.randrange(state)
        symbol = rng.choice(alphabet)
        transitions[(parent, symbol)] = state

    # then fill in whatever is missing
    for state in range(n_states):
        for symbol in alphabet:
            if (state, symbol) not in transitions:
                transitions[(state, symbol)] = rng.randrange(n_states)

    final = [state for state in range(n_states)
             if rng.random() < final_probability]
    if not final:                      # an automaton for the empty language
        final = [n_states - 1]

    return NFA(
        states=range(n_states),
        alphabet=alphabet,
        transitions={key: {target} for key, target in transitions.items()},
        initial=[0],
        final=final,
        name="random DFA n=%d" % n_states,
    )


def random_nfa(n_states, alphabet_size=2, max_out_degree=2, final_probability=0.5,
               seed=0):
    """A random NFA with up to max_out_degree successors per state and symbol."""
    rng = random.Random(seed)
    alphabet = [chr(ord("a") + i) for i in range(alphabet_size)]
    transitions = {}
    for state in range(n_states):
        for symbol in alphabet:
            if rng.random() < 0.85:            # a few symbols have no move at all
                targets = set()
                for _ in range(rng.randint(1, max_out_degree)):
                    targets.add(rng.randrange(n_states))
                transitions[(state, symbol)] = targets

    final = [state for state in range(n_states)
             if rng.random() < final_probability]
    if not final:
        final = [n_states - 1]

    return NFA(
        states=range(n_states),
        alphabet=alphabet,
        transitions=transitions,
        initial=[0],
        final=final,
        name="random NFA n=%d" % n_states,
    )


def redundant_copy(automaton, copies):
    """A bigger automaton that does the same job, with `copies` copies of every state.

    Every state is copied `copies` times and the copies behave in exactly the
    same way, so a correct minimiser has to give the original automaton back.
    Handy for checking the algorithm and for timing it on bigger inputs.
    """
    size = len(automaton.states)
    transitions = {}
    for copy in range(copies):
        offset = copy * size
        for (state, symbol), targets in automaton.transitions.items():
            transitions[(offset + state, symbol)] = {
                offset + target for target in targets
            }
    initial = [copy * size + state
               for copy in range(copies) for state in automaton.initial]
    final = [copy * size + state
             for copy in range(copies) for state in automaton.final]

    return NFA(
        states=range(size * copies),
        alphabet=automaton.alphabet,
        transitions=transitions,
        initial=initial,
        final=final,
        name="%s x%d" % (automaton.name, copies),
    )
