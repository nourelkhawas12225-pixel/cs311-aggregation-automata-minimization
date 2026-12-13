"""Tests for the command line interface (minimization/cli.py)."""

import io
import os
import unittest
from contextlib import redirect_stdout

from minimization import cli, examples


class CliTests(unittest.TestCase):

    def test_demo_runs_and_prints_the_paper_example(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            cli.main(["demo"])
        output = buffer.getvalue()
        self.assertIn("Example 2 of the paper", output)
        self.assertIn("w_<0,1>", output)
        self.assertIn("identical on every word up to length 5", output)

    def test_run_accepts_a_built_in_name(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            cli.main(["run", "even-zeros"])
        output = buffer.getvalue()
        self.assertIn("states before / after  : 6 / 2", output)

    def test_run_accepts_a_file(self):
        path = os.path.join("examples", "ends_with_ab.txt")
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            cli.main(["run", path])
        self.assertIn("states before / after  : 4 / 3", buffer.getvalue())

    def test_redundant_copy_doubles_the_states(self):
        base = examples.ends_with_ab()
        bloated = examples.redundant_copy(base, 3)
        self.assertEqual(len(bloated.states), 12)
        for word in ["ab", "aab", "", "ba"]:
            self.assertEqual(base.accepts(word), bloated.accepts(word))


if __name__ == "__main__":
    unittest.main()
