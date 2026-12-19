# U.S. tariffs in news headlines and Reddit discussions

Rutgers MSDS individual capstone · December 2026 review draft

**The archived comments received nonneutral VADER labels more often than the headlines, 75% versus 49%.** Both samples had a median compound score of zero. Missing historical dates and thread IDs limit this comparison. The approved same-event comparison remains open because there is no authorized new Reddit sample. The blind review has 0 of 20 labels completed.

[Read the 11-page report](report/analysis.pdf) · [Explore the executed notebook](analysis.ipynb) · [Data dictionary](DATA.md) · [Source register](results/sources.csv)

![Source-specific VADER shares, with separate denominators for the historical sources and the two unmatched pilots](figures/labels.png)

## Provenance and individual contribution

The Spring 2025 **Group 21** project in Rutgers Data Wrangling and Husbandry collected the historical Google News headlines and Reddit comments about “Trump tariffs.” The original group deserves credit for that collection, research question and exploratory work. Only saved outputs were inspected offline. No original notebook code, credentials or Git history are included here.

This individual extension reconstructs multiline records, tests the analysis against a frozen evidence pack, scores the same texts under two processing rules, measures length associations, checks duplicate sensitivity and quantifies uncertainty. It adds a dated headline pilot, a separate broadcast exercise, a validated blind review workflow, and reproducible charts and tables. The original group used NLTK. The current analysis uses vaderSentiment 3.3.2.

| Observations | n | Negative | Neutral | Positive | Mean | Labels changed after stripping |
|---|---:|---:|---:|---:|---:|---:|
| Archived news | 100 | 31 | 51 | 18 | −0.0526 | 1 |
| Archived Reddit | 100 | 36 | 25 | 39 | −0.0180 | 6 |
| February 20–23, 2026 headlines | 7 | 2 | 1 | 4 | +0.2226 | 0 |
| February 20, 2026 PBS speech | 5 | 3 | 0 | 2 | +0.0502 | 0 |

The historical nonneutral gap was 26 percentage points. An exploratory within-source row bootstrap gave a central 95% range of 13 to 39 points. The analogous mean difference was +0.0346, with a range from −0.0743 to +0.1428. Repeated stories and thread dependence may make these intervals too narrow. The results describe selected wording and do not establish policy stance, public opinion or a change over time.

## Signed scope and evidence

The signed approval of December 2, 2026 and the November proposal govern the research scope. The broadcast review draft and its evidence pack define the reproducible baseline.

| Requirement | Status and evidence |
|---|---|
| Newly collected news | **Partial.** Seven distinct URLs and dated headlines from four outlets, with scores reconciled to both supplied formats. [Pilot records](results/pilots.csv), report p. 8. The original retrieval date and exact query are missing. |
| Newly collected Reddit and comparable two-source analysis | **Unmet.** No approved new comment source permitting this analysis was available. The archive cannot substitute for event-matched collection. No YouTube comments were used. |
| Automated validation and reproducibility | [Extractor](tariff/extract.py), [checks](tests/test_analysis.py), [artifact tests](tests/test_artifacts.py), [audit](results/audit.csv) and [pinned environment](requirements.txt). The four local input tables have CSV and Parquet copies. |
| VADER classification | [Scoring](tariff/core.py), [distributions](results/distributions.csv) and report pp. 4–5. The draft uses inclusive ±0.05. The proposal uses strict inequalities. Both rules are tested. No observed score falls on an endpoint. |
| Comparative statistics and plots | Historical [bootstrap contrasts](results/contrast.csv), source-specific [figures](figures/) and report pp. 4–9. Thread-level uncertainty cannot be estimated. No cross-pilot inference. |
| Manual evaluation | **Pending.** Seed 597 reproduced all 20 IDs, sources and texts. The supplied worksheet was blank. [Validation and matrix code](tariff/evaluation.py) is tested with synthetic fixtures only. No human performance estimate is reported. |
| Preprocessing and length | [Paired changes](results/preprocessing.csv), [transition counts](results/transitions.csv), [word counts and correlations](results/length.csv), report pp. 6–7. Four Reddit records reversed polarity. |
| Revised visual comparisons | [Normalized term counts](results/terms.csv) replace word clouds. Topic clusters are omitted. Each chart identifies the sample and its denominator. |
| Written report | [Anonymous review copy](report/analysis.pdf) with Appendix A layout, abstract, contents, lists of tables and figures, methods, findings, limitations and references. The named version is local only. |

## Run from a clone

Use CPython 3.13 (tested with 3.13.1 on macOS) from the repository root. The lock includes the kernel, model lexicon package, numerical libraries, test runner and PDF tools. No API keys or live data access are needed after installation.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m tariff
python scripts/run_notebook.py
python scripts/report.py
python -m pytest -q
```

The default CLI replays the text-free measurements, registered pilot metadata and vocabulary counts. It regenerates all summaries and plots. It cannot reconstruct raw sentences or rescore them. The notebook runner clears every code output and starts a new kernel. Run the CLI before the notebook. The report renders the reviewed snapshot and its fixed interpretation. Review that narrative again before using different data. The archive integration test skips in a clone without private inputs.

## Private rerun

Keep all source material under the ignored `local/` directory. See [input contracts and source notes](DATA.md) for the approved archives and transcript boundaries. Never open the original notebook in an executing kernel. Never export original records, comments, blind IDs, signed forms or credentials to Git.

```bash
python -m tariff.extract
python -m tariff --local
CAPSTONE_LOCAL=1 python scripts/run_notebook.py
python -m pytest -q
python scripts/report.py --author "Your full name"
```

The extractor checks the two archive digests and reads only named data members and saved stdout. The CLI compares pilot results and historical summaries with the research capture. Local raw and scored records stay under `local/inputs/` and `local/derived/`. The named report and original-format blind worksheet go to `local/deliverables/`. The worksheet is never overwritten by the CLI.

### Complete the blind review

A human reviewer should edit only `human_label` in a copy of the supplied sheet, without consulting predictions. Use **positive**, **neutral** or **negative** for expressed tone. Use neutral if neither positive nor negative tone dominates. Do not infer approval of tariffs from a positive expression. Save as UTF-8 CSV and run the following command.

```bash
python -m tariff --local --labels local/deliverables/Human_Labeling.csv
```

The evaluator requires exactly the 20 sampled IDs with unchanged source and text. It rejects duplicates, substitutions, blanks and invalid classes. It writes agreement and a 3 × 3 confusion matrix for each source and the balanced review sample under `local/evaluation/` in both formats. Human classes are rows and predictions are columns. Review off-diagonal cells before updating the report. The balanced sample is too small to estimate general model accuracy.

## Sharing boundary

The repository contains numerical measurements without historical record IDs or text, aggregate terms, public source metadata, source code, plots, the executed notebook and an anonymous report. The original archives, personal report and administrative records stay private. The [PBS transcript](https://www.pbs.org/video/tariffs-struckdown-1771627683/) contains broadcast speech. There is no live collector, credential reuse or audience-comment dataset in this project.
