# Improvement report: AI and productivity in Sub-Saharan Africa (IMF, 2026)

| | |
|---|---|
| Study | Unlocking the Potential: AI in Sub-Saharan Africa |
| Authors | Martin Schindler, Andrew J. Tiffin, Andrea Richter Hume, Kamil Dybczak, Marwa Ibrahim, Youssouf Kiendrebeogo, Jacinta Bernadette Shirakawa, Nikola Spatafora and Solo Zerbo, 2026 |
| Version used | IMF Departmental Paper 2026/013, July 2026, https://doi.org/10.5089/9798229047821.087.a001 |
| Census score before | 3 of 7: method described in detail (the formula of the task model, the exposure classes and the data sources are printed, and the scenarios are stated changes of its inputs); no code or data published |
| Census score after | 4 of 7: the task model and its scenarios as code, every unprinted value an input file; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus, under the census project's improvement protocol |
| Cost | 5.76 dollars at API list prices: 2.82 for the searches, the code and its checks and 2.94 for the second check and this repository |

## 1. Summary
The paper prints the formula of its task-based model, the way occupations are sorted into exposure classes, and the three channels of its high-adoption scenario, but no code and none of the values by sector, by country or by scenario. This repository adds the model and the scenarios as code, with every unprinted value read from an input file of named columns and every open choice a named switch. The code runs and is tested on a hand case and on made-up files; it was never run on the authors' data, so it does not reproduce any number of the paper.

## 2. What the authors published
The paper only. Searched on 29 December 2026 (10 requests): GitHub repositories and code (three searches, nothing); DataCite (no candidate); Zenodo (three commentaries on the paper by another person, no data or code); openICPSR (the search returned a server error); the IMF publication page and its file list (the paper as PDF, markdown and JSON, and versions of the page; no data or code). At the score, the IMF page and the page of one author were opened in a browser and offered nothing.

## 3. What was improved
`code/model.py` holds the model as the paper states it. Occupations are split into low and high AI exposure at the median of the AIOE index (Felten, Raj and Seamans), and high-exposure occupations into high and low complementarity at the median of the C-AIOE index (Pizzinelli and others), as in Box 1 (p. 8). A sector's exposure is the share of its employment in exposed occupations. The ten-year productivity effect of a country is the sum over sectors of the Domar weight (gross output over GDP) times exposure times adoption rate times the task-level saving (Box 2, p. 12). The GDP effect divides it by one minus the capital income share (Box 2, p. 13); the difference is the capital accumulation bar of Box Figure 3.1. Current conditions allow no adoption in low-exposure sectors (p. 21).

The high-adoption scenario (section 5, p. 21 to 26) is three channels, each a list of changes to the inputs read from `scenarios.csv`: broader AI exposure (AI reaches low-exposure sectors other than agriculture), faster adoption (adoption lifted to a target level), and agricultural productivity (adoption extended to agriculture with a larger saving there). Each change is applied once to a copy of the current-conditions inputs. The region figure is one statistic over the Sub-Saharan countries, and the channel bars of Figure 18 and Box Figure 3.1 come from adding the channels in turn.

`code/settings.py` lists every open choice as a named switch with its place in the paper. `code/run_all.py` runs everything from one folder of input files and writes the results by country, the region figures, the channel bars and the choices used.

## 4. How it was checked
The checks below were run by the agent that wrote the code and repeated by a second agent that did not write it (last item).
- A hand case of three Sub-Saharan countries, three sectors and four occupations, with every expected number worked out by hand in the test file: 25 checks, all passed (current conditions by country, which rest on the exposure classes; each channel bar; consolidated productivity and GDP; the median switch; the one-at-a-time switch; the count of blank employment cells; the low-exposure class kept fixed when a channel raises exposure; the side of the median an occupation exactly at the median falls on).
- A check of the arithmetic of the formula, not of this paper: with one sector, the Box 2 formula is the one Acemoglu (2024) uses, whose method and parametrization the paper says it follows (footnote 4, p. 11). The inputs of that paper (20 percent of tasks exposed, 23 percent of them adopted, a 14.4 percent overall cost saving, a capital share of 0.43) give 0.6624 percent TFP and 1.1621 percent GDP in our code, against the 0.66 and 1.16 printed there (PDF pages 31 and 36 of NBER Working Paper 32487). This says the code computes the formula as that paper does; it says nothing about the numbers for Sub-Saharan Africa.
- Made-up files that look like the real ones (45 Sub-Saharan and 50 other countries with made-up codes, the 21 ISIC sections, the 43 ISCO-08 sub-major groups, about 5 percent blank employment cells, missing small sections, one country without output data): a second, loop-based version written in the test file gives the same productivity effect for every country to 1e-9; the bars add up to the consolidated value; GDP times one minus the capital share equals productivity; the country without output data is left out.
- Sixteen planted errors, each applied to a copy of the code by `test/planted.py`. Six by the agent that wrote the code: savings applied to unexposed tasks, the capital share left out, the median and the weighted average swapped, the scenario changes applied twice, adoption joined on the sector alone instead of country and sector, and a value-added share in place of the Domar weight. Ten by the second agent: GDP as productivity times one minus the capital share, the no-adoption rule applied to every sector, channel bars computed one at a time while the code says in turn, country weights that do not sum to one, the occupation at the median counted as high exposure, a sector at exactly one half counted as low exposure, the country-wide adoption rate overriding the sector rate, the Domar weight over the GDP weight column, broader exposure reaching agriculture, and the low-exposure class redone after a channel raises exposure. Each made the tests fail. The last one first passed: two tests were added for it and for the median.
- A run from a clean copy gave the same output files, byte for byte.
- Second check: a second agent wrote its own short program of Box 2 and the three channels from the paper and the note frozen before the code, before reading our code, and ran it on the same made-up files. The two agree for every one of the 44 Sub-Saharan countries with output data, and for the other 50, to within 0.0000005 percentage points (the rounding of the output files); both leave out the country that has no output data. It found one choice that was made in the code but not listed (the side of the median an occupation exactly at the median falls on; it moves the made-up result by about 7 percent): it is now the switch `at_median`, with the same default, and no number changed.

## 5. What it does not do
It does not reproduce the 0.2 percent under current conditions or the 2.1 percent under the high-adoption scenario (Figure 18), nor the GDP figures of 0.4 and 4.0 percent. The values by sector for adoption, savings, output weights and the capital share, the settings of the high-adoption scenario, the GDP weights, the list of countries and the ILO release are not printed, and no value was guessed to aim at the printed numbers. The numbers produced from the made-up files mean nothing about Sub-Saharan Africa. The paper's other channels (human capital, new tasks, the general equilibrium channels of the annex) are described in words only and are not coded.

## 6. Choices the paper does not state
Each is a switch in `code/settings.py`, listed with its place in the paper in `out/choices.tsv`.
- Region statistic: GDP-weighted mean by default, median as the alternative. The text on p. 26 calls the 2.1 a median; Figures 10 and 11 and Box Figure 3.1, which shows the same bars, call the figures GDP-weighted averages, and the bars add up as weighted means of sequential steps do. The code offers both. This report does not say that either word is wrong.
- Which GDP weights the countries (a column of the countries file).
- Decomposition: channels added in turn in the order of Figure 18 (default), or each alone with an interaction remainder.
- The AIOE median taken over occupation codes (default) or weighted by employment; the C-AIOE median taken among high-exposure occupations (default) or over all.
- An occupation exactly at the median: low exposure (our choice; switch `at_median`). With an odd number of occupation codes, one code sits at the median.
- Which classes count as exposed (both high-exposure classes by default).
- A sector is low exposure when less than half of its employment is in exposed occupations (the threshold of one half is our choice; the paper says only "predominantly low-exposure"), classed by country (default) or pooled over the region. The class is set under current conditions and kept when a channel raises exposure.
- What "broader AI exposure" changes is our reading, set in the scenario file, not in the code: p. 26 speaks of extending adoption to sectors other than agriculture, and the label of the bar speaks of exposure. The code accepts either change or both (allow adoption in low-exposure sectors other than agriculture, raise their exposure); the made-up scenario file uses both. "Faster adoption" as a floor on adoption rates and the agricultural channel as adoption allowed in agriculture with a larger saving are also our readings of p. 25 and 26.
- No adoption in low-exposure sectors under current conditions (stated on p. 21; a switch for tests).
- The saving taken as the task-level cost saving of Box 2 (default), or as a labor cost saving multiplied by the sector labor share, as Acemoglu (2024) does.
- Blank employment cells dropped (default) or set to zero.

## 7. How to get the data
None of the inputs is in this repository. The exposure indices are public from their authors (Felten, Raj and Seamans; Pizzinelli and others 2023), and employment by occupation and sector is public from ILOSTAT, but the paper does not say which release, which crosswalk or which countries. The adoption values (based on Microsoft's AI diffusion data, footnote 5, p. 14), the savings by sector, the gross output by sector, the capital share, the GDP weights and the scenario settings are held by the authors and are not printed. The file list with the expected columns is in `inputs/SOURCES.tsv`.

## 8. How to run it
Python 3.11 with pandas 2.2 and numpy 1.26. From the folder `improved/`:
- `python3 code/run_all.py <inputs folder>` runs the model (it stops with a clear message when a file is missing).
- `python3 code/run_all.py <inputs folder> --set region_statistic=median` changes a switch.
- `python3 test/make_fake.py test/fake_inputs --seed 1` writes the made-up files.
- `python3 test/run_tests.py` runs the tests; `python3 test/planted.py` checks that each planted error fails them.

## 9. Files
- `code/`: `model.py` (the model), `settings.py` (the switches), `run_all.py` (one command).
- `test/`: `run_tests.py`, `planted.py`, `make_fake.py`. The made-up files are not kept: `make_fake.py` writes them (seed 1 gives the files behind `out/`).
- `inputs/SOURCES.tsv`: each input, its columns, who holds it, and its state.
- `out/`: results on the made-up files (`country_results.csv`, `region_results.csv`, `channel_bars.csv`), `choices.tsv`, `run_checks.txt` and `checks.txt` (the test and planted-error output).
- `log/frozen.txt`: the note written before any code ran.
