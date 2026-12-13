"""Independent reference implementations, used only by the tests.

These are slow but obviously correct versions of the same job, so that the
tests can check the fast implementation against something written in a
completely different way.
"""

import itertools


def coarsest_bisimulation(automaton):
    """The coarsest bisimulation relation, by plain greatest fixed point.

    Start with every pair of states that agrees on being final, then throw away
    pairs that break Definition 1 until nothing changes.  This is the naive
    version of the same relation the paper computes; it is far too slow for big
    automata, which is exactly why the paper needs an algorithm.
    """
    states = list(automaton.states)
    final = automaton.final
    relation = {(p, q) for p in states for q in states
                if (p in final) == (q in final)}

    changed = True
    while changed:
        changed = False
        for pair in list(relation):
            p, q = pair
            for symbol in automaton.alphabet:
                from_p = automaton.successors(p, symbol)
                from_q = automaton.successors(q, symbol)
                p_can_answer = all(any((p2, q2) in relation for q2 in from_q)
                                   for p2 in from_p)
                q_can_answer = all(any((p2, q2) in relation for p2 in from_p)
                                   for q2 in from_q)
                if not (p_can_answer and q_can_answer):
                    relation.discard(pair)
                    changed = True
                    break
    return relation


def moore_state_count(automaton):
    """Number of states of the classical minimal DFA (Moore's algorithm).

    Only valid for complete deterministic automata.  For those, bisimulation
    minimisation and classical minimisation must agree, which is what the test
    checks.
    """
    if not automaton.is_deterministic():
        raise ValueError("moore_state_count needs a deterministic automaton")
    for state in automaton.states:
        for symbol in automaton.alphabet:
            if not automaton.successors(state, symbol):
                raise ValueError("moore_state_count needs a complete automaton")

    def successor(state, symbol):
        return next(iter(automaton.successors(state, symbol)))

    block = {state: (0 if state in automaton.final else 1)
             for state in automaton.states}

    while True:
        signature = {}
        for state in automaton.states:
            key = (block[state],
                   tuple(block[successor(state, symbol)]
                         for symbol in automaton.alphabet))
            signature[state] = key
        order = {key: index for index, key in enumerate(sorted(set(signature.values())))}
        new_block = {state: order[signature[state]] for state in automaton.states}
        if len(set(new_block.values())) == len(set(block.values())):
            return len(set(new_block.values()))
        block = new_block


def words_up_to(alphabet, length):
    """Every word over the alphabet whose length is at most `length`."""
    for size in range(length + 1):
        for word in itertools.product(alphabet, repeat=size):
            yield word


def language_difference(first, second, length=6):
    """A word on which the two automata disagree, or None if there is none."""
    for word in words_up_to(first.alphabet, length):
        if first.accepts(word) != second.accepts(word):
            return word
    return None
