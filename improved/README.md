# Code for the task model and Figure 18 of "Unlocking the Potential: AI in Sub-Saharan Africa", written from the paper

The report is [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/settings.py`: every choice the paper leaves open, as a named switch with its page.
- `code/model.py`: Box 1 and Box 2 of the paper and the three channels of section 5, read from seven input files.
- `code/run_all.py`: one command for the whole chain; stops when an input file or a column is missing.
- `test/make_fake.py`, `test/run_tests.py`, `test/planted.py`: made-up files, a hand case, and planted errors that must fail.
- `out/checks.txt`: the result of the tests. `out/choices.tsv`: every choice with its place in the paper. The other files of `out/` are results
  on made-up files and mean nothing about Sub-Saharan Africa.
- `log/frozen.txt`: the note written before the code, with its clock. `inputs/SOURCES.tsv`: who holds each input.
