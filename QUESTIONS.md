# Questions and answers for the discussion

Short answers, in the order a teacher is likely to ask them.

---

## The 60 second version

My project is about making finite automata smaller. An automaton can have two
states that do exactly the same job. If every symbol takes them to states that
also do the same job, we can merge them, and the automaton gets smaller without
changing the language it accepts.

Most algorithms do this by splitting: they start with one big group and split it
until every group is clean. The paper I used does the opposite. It starts with
every state alone and merges groups until nothing more can be merged. That is
slower, but every automaton in the middle of the computation still accepts the
same language.

The paper turns the question into a logic puzzle. For every pair of states there
is one yes/no variable: can these two be merged? The algorithm answers the pairs
one by one, and it answers a pair TRUE when its formula can be satisfied.

I implemented both algorithms in Python. The two algorithms are about 150 lines. I tested them on 48
unit tests and on 324 random automata, comparing with a slow version that is easy
to trust. Everything agrees, and on deterministic automata the answer is exactly
the classical minimal DFA.

---

## Key words

| Word | What it means |
| --- | --- |
| state | one of the situations the automaton can be in |
| transition | a move from one state to another, labelled by a symbol |
| DFA | deterministic: at most one move per state and symbol |
| NFA | nondeterministic: a state can have several moves for one symbol |
| minimal | no smaller automaton accepts the same language |
| bisimulation | the rule for merging: same finality, and every move can be answered |
| partition | a way of putting the states into groups |
| refinement | splitting groups, starting from one big group |
| aggregation | merging groups, starting from single states |
| fixed point | a point where nothing changes any more |

---

## Questions about the problem

**1. What is the problem in one sentence?**
Find states that behave in exactly the same way, and merge them, so the automaton
becomes smaller but accepts the same language.

**2. Why do we want a smaller automaton?**
It needs less memory and it is faster to use. It is also easier to read and to
check.

**3. Is the smallest automaton unique?**
For deterministic automata, yes. For nondeterministic automata, no. There can be
several different smallest ones.

**4. Why is the nondeterministic case hard?**
Because the problem is PSPACE-complete. Meyer and Stockmeyer proved this. So we
do not expect a fast exact algorithm. That is why the paper computes bisimulation
instead, which is a heuristic.

**5. What does bisimulation mean, in simple words?**
Two states are bisimilar when they agree on being final, and when every move from
one of them can be answered by a move from the other one, and the other way
round. You can go on like this forever and never tell them apart.

---

## Questions about the algorithm

**6. What is the main difference from Hopcroft's algorithm?**
The direction. Hopcroft starts with one big group and splits. This algorithm
starts with single states and merges. Hopcroft is faster. This one has the
advantage that every intermediate result still accepts the same language.

**7. Why does that matter?**
Because you can stop in the middle and still have a correct automaton, just a
bigger one. With refinement, the automaton in the middle is meaningless.

**8. What is the formula w_x?**
It is the condition for one pair of states, x = <p,q>, to be mergeable. It is a
big AND of small ORs. Every move of p must be answered by a move of q, and every
move of q must be answered by a move of p.

**9. What does sigma mean in the algorithm?**
Sigma is what we already know. It is a dictionary from a pair of states to a
formula. TRUE means the pair may be merged. FALSE means it may not. If a pair is
not in sigma yet, we do not know.

**10. Why do we replace x by TRUE inside its own formula?**
Because the formula for a pair can mention that same pair, through a loop in the
automaton. Replacing x by TRUE is the guess "yes, these two can be merged", and
we keep the guess if the rest of the formula still works. It is also what removes
the loop, so the recursion ends.

**11. What is the set S for?**
S holds the pairs we are already working on, higher up in the recursion. We never
call the same pair twice in one chain, so the recursion cannot go round in a
circle.

**12. Why is the answer unique?**
Because the paper proves that the formulas have one maximal solution (Lemma 2).
The order in which we decide the pairs does not change the answer.

**13. What is the complexity?**
O(n^2 * r^2 * |Sigma|), where n is the number of states and r is the largest
number of successors of one state on one symbol. For a DFA r = 1, so it becomes
O(n^2 * |Sigma|).

**14. Why is the DAG in the paper?**
Because the formulas can grow very fast if you copy them. The paper keeps one
graph and shares the equal parts, so it stays small.

---

## Questions about my implementation

**15. What did you simplify?**
Two things. First, I do not rewrite the graph in place like the paper does. I
rebuild the formula after each substitution and share equal parts. The result is
the same and the code is much shorter, but it is slower. Second, I remove useless
states before minimising, because the paper assumes its input has none.

**16. How did you test it?**
Three ways. 48 unit tests on small automata. A comparison with a slow fixed-point
implementation on 324 random automata, where both must find the same pairs. And a
language check: for every word up to length 6, both automata must give the same
answer. All 324 automata pass.

**17. How do you know your code does what the paper says?**
Because it reproduces Example 2 of the paper exactly. My program builds the same
formula for the pair <q0,q1> that is printed in the paper, gets the same formula
after the first substitution, and merges the three states into one. You can see it
with `python3 -m minimization.cli demo`.

**18. Does it always give the smallest automaton?**
For deterministic automata, yes, it gives the classical minimal DFA. For
nondeterministic automata, no. It gives the best bisimulation result, and a
smaller bisimilar automaton can sometimes exist.

**19. What happens if the automaton has states you can never reach?**
The algorithm still works, but it wastes time. My wrapper removes them first.

**20. What would you do with more time?**
Build the clauses only when they are needed, as the paper suggests in the
conclusion. That should be faster in practice, with the same worst case.

---

## If you get stuck

Say what you are sure about, then say what you are not sure about. For example:

* "I know the rule: two states merge when every move can be answered."
* "I am not sure about the exact proof of the complexity, but I know the result:
  n squared times r squared times the size of the alphabet."

That is a good answer. It is honest and it shows you understand the idea.
