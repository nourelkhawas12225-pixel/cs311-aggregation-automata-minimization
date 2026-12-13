# What to hand in

Course: CS311, individual final project.
Paper: Björklund and Cleophas, *Aggregation-based minimization of finite state
automata*, Acta Informatica 58:177–194 (2021), DOI 10.1007/s00236-019-00363-5.

## 1. The five things to submit

1. The paper, as PDF: `Bjorklund-Cleophas-2020-Aggregation-based-minimization.pdf`
   (already in this folder).
2. The presentation: `CS311-Bjorklund-Cleophas-Aggregation-Minimization.pptx`,
   with **your own voice** on every slide.
3. The link to the GitHub repository.
4. The DOI: `10.1007/s00236-019-00363-5`.
5. The link to the release, `v1.0`.

## 2. Recording your voice (do this first, it takes the longest)

The slides already contain the narration script in the speaker notes. You only
have to read it out loud.

1. Open the `.pptx` in PowerPoint.
2. Go to **Slide Show → Record Slide Show → Start Recording from Beginning**.
   (In newer versions it is **Record** in the top right corner.)
3. Read the notes for each slide, then click to the next slide.
4. When you finish, choose **Export to Video** or just save: the recording is
   saved inside the file.
5. Check that every slide has a small speaker icon in the corner.

Rules from the brief: the voice must be yours. No text-to-speech, no AI voice.
Speak slowly. If you make a mistake, it is fine, just start that slide again.

Tip: read the notes for one slide, then record that slide, instead of learning
all thirteen at once. `QUESTIONS.md` has the short version of every slide if you
want to sound more natural than reading word for word.

## 3. Putting the code on GitHub

Repository name, exactly:

```
cs311-aggregation-automata-minimization
```

Steps:

1. Go to <https://github.com/new>.
2. Repository name: `cs311-aggregation-automata-minimization`
3. Choose **Public**.
4. Click **Create repository**.
5. On the new page click **uploading an existing file**.
6. Unzip the project folder, then drag **everything inside it** into the page.
   The `README.md` must be at the top level, not inside another folder.
7. Write a commit message such as `Implement Algorithms 1 and 2, tests, experiments`.
8. Click **Commit changes**.
9. Now the release: on the repository page, click **Releases** on the right,
   then **Create a new release** (or **Draft a new release**).
10. In the **Tag** box type `v1.0` and confirm **Create new tag: v1.0 on main**.
11. Title: `v1.0`.
12. Click **Publish release**.
13. Copy the repository link and the release link. These go in the submission.

If you want more than one commit, that is fine and it looks better: upload the
code first, commit, then upload the README and the tests in a second commit.

## 4. Before you submit, check these

- [ ] `python3 -m unittest discover -s tests -t .` says **48 tests, OK**.
- [ ] `python3 -m minimization.cli demo` prints the paper's example.
- [ ] The repository page shows `README.md`, `minimization/`, `tests/`,
      `examples/`, `benchmarks/`, `QUESTIONS.md`, `requirements.txt`.
- [ ] The release `v1.0` exists and is visible on the repository page.
- [ ] The presentation has your voice on all thirteen slides.
- [ ] You can explain the four steps of Algorithm 2 without reading.

## 5. The one-minute version, if you are asked to summarise

An automaton can have states that do exactly the same job. We want to merge them
so the automaton gets smaller, without changing the language.

Most algorithms split groups of states until every group is clean. This paper
does the opposite: it starts with every state alone and merges until nothing more
can be merged. It is slower, but every automaton in the middle of the computation
still accepts the same language.

The paper turns the question into a logic puzzle: one yes/no variable for every
pair of states, and one formula that says every move must be answerable. The
algorithm answers the pairs one at a time, and it answers TRUE when the formula
can still be satisfied.

I implemented both algorithms in Python, tested them on 48 unit tests and on 324
random automata, and they agree with slower reference versions every time.
