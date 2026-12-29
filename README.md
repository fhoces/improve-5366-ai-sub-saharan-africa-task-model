# Improvement of "Unlocking the Potential: AI in Sub-Saharan Africa" (Schindler, Tiffin, Hume and others)

IMF Departmental Paper 2026/013, July 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, of the task-based model of Boxes 1 and 2 (exposure classes, the productivity effect as a sum over sectors of Domar
weight times exposure times adoption times saving, and the GDP effect through the capital share) and of the three channels of the
high-adoption scenario of section 5 (Figure 18), with tests on made-up files. Every value the paper does not print is read from an input file
of named columns. It has never run on the authors' data. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.5089/9798229047821.087.a001. The authors published no code and no data for it. Section 2 of the report lists
  the places searched.
- **AI occupational exposure (AIOE)**: Felten, Raj and Seamans, public from its authors.
- **Complementarity-adjusted exposure (C-AIOE)**: built in Pizzinelli and others (2023), an IMF Working Paper.
- **Employment by occupation and sector**: ILOSTAT, https://ilostat.ilo.org/ (public; the paper does not say which release or table).
- **AI adoption**: based on Microsoft's AI diffusion data (2025), as footnote 5 of the paper says; the values by sector used by the authors are
  not printed.
- **Gross output by sector, task-level savings by sector, capital income shares, GDP weights, the country list and the scenario settings**:
  held by the authors, not printed.

The columns each input file must have are in `improved/inputs/SOURCES.tsv` and `improved/code/model.py`.

## Running

Python 3.11 with pandas and numpy. From `improved/`:

    python3 test/run_tests.py                          # hand case, formula check and made-up files, a few seconds
    python3 test/planted.py                            # sixteen planted errors, each must make the tests fail
    python3 test/make_fake.py test/fake_inputs --seed 1  # writes the made-up files behind out/
    python3 code/run_all.py test/fake_inputs           # runs the model; on real inputs, give their folder instead

Every open choice is a switch in `improved/code/settings.py`, changed with `--set name=value`.
