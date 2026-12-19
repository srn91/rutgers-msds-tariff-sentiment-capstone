# U.S. tariffs in news headlines and Reddit discussions

Rutgers MSDS individual capstone · December 2026 review draft

**The archived comments received nonneutral VADER labels more often than the headlines, 75% versus 49%.** Both samples had a median compound score of zero. Missing historical dates and thread IDs limit this comparison. The approved same-event comparison remains open because there is no authorized new Reddit sample. In the completed blind review, VADER agreed with the reviewer on **6 of 20 records (30%)**. The label gap describes model behavior. Evidence for a difference in expressed tone is weak.

[Read the 14-page report](report/analysis.pdf) · [Signed scope and feedback](REQUIREMENTS.md) · [Explore the executed notebook](analysis.ipynb) · [Data dictionary](DATA.md) · [Source register](results/sources.csv)

![Source-specific VADER shares, with separate denominators for the historical sources and the two unmatched pilots](figures/labels.png)

## Provenance and individual contribution

The Spring 2025 **Group 21** project in Rutgers Data Wrangling and Husbandry collected the historical Google News headlines and Reddit comments about “Trump tariffs.” The original group deserves credit for that collection, research question and exploratory work. Only saved outputs were inspected offline. No original notebook code, credentials or Git history are included here.

This individual extension reconstructs multiline records, tests the analysis against a frozen evidence pack, scores the same texts under two processing rules, measures length associations, checks duplicate sensitivity and quantifies uncertainty. It adds two late-year news samples, a metadata audit, a dated headline pilot, a separate broadcast exercise, a validated blind review workflow, and reproducible charts and tables. The original group used NLTK. The current analysis uses vaderSentiment 3.3.2.

| Observations | n | Negative | Neutral | Positive | Mean | Labels changed after stripping |
|---|---:|---:|---:|---:|---:|---:|
| Archived news | 100 | 31 | 51 | 18 | −0.0526 | 1 |
| Archived Reddit | 100 | 36 | 25 | 39 | −0.0180 | 6 |
| February 20–23, 2026 headlines | 7 | 2 | 1 | 4 | +0.2226 | 0 |
| February 20, 2026 PBS speech | 5 | 3 | 0 | 2 | +0.0502 | 0 |

The historical nonneutral gap was 26 percentage points. An exploratory within-source row bootstrap gave a central 95% range of 13 to 39 points. The analogous mean difference was +0.0346, with a range from −0.0743 to +0.1428. Repeated stories and thread dependence may make these intervals too narrow. The results describe selected wording and do not establish policy stance, public opinion or a change over time.

### Compare archived records at the same lengths

The historical labels were nonneutral for 75% of comments and 49% of headlines. Fourteen exact word counts occur in both sources, covering 36 comments and 83 headlines. Weighting each shared length equally across sources gives 71.60% and 50.65%, respectively, a **20.95 percentage point gap**. The [length sensitivity table](results/length_balance.csv) also shows the filtered gap of 20.61 points. Because the sample changes, this comparison cannot isolate a causal effect of length.

## Blind review

One reviewer labeled a shuffled sample of ten historical headlines and ten historical comments without seeing model predictions. Agreement was **3/10 for each source**. Rows show human judgments and columns show VADER classes under minimal preprocessing.

| Human label | VADER negative | VADER neutral | VADER positive | Total |
|---|---:|---:|---:|---:|
| Negative | 2 | 5 | 1 | 8 |
| Neutral | 1 | 1 | 2 | 4 |
| Positive | 3 | 2 | 3 | 8 |
| Total | 6 | 8 | 6 | 20 |

Five of the 14 disagreements were human-negative headlines that VADER labeled neutral. Four disagreements crossed directly between positive and negative. Expected agreement from the marginal class proportions was 32%, giving Cohen’s κ of −0.029. With one reviewer and 20 records, this is a limited agreement check. It cannot establish the model’s general accuracy.

[Agreement by source](results/agreement.csv) · [All three confusion matrices](results/confusion.csv) · [Evaluation code](tariff/evaluation.py)

## New headlines and event verification

A Google News search for “US tariffs” returned 100 records. The two retrospective [date and title screens](DATA.md#late-year-capture) selected 43 records. Removing one repeated title left 42 unique headlines. Their scores describe wording in two distinct events. Neither cohort is pooled with the February pilot or the archive.

| News event in 2026 | Unique headlines | Negative | Neutral | Positive | Mean compound | Label flips |
|---|---:|---:|---:|---:|---:|---:|
| November 25–26, multi-partner tariff proposal | 34 | 10 | 22 | 2 | −0.1149 | 1 |
| December 14–15, U.S.–Vietnam deal | 8 | 2 | 3 | 3 | +0.0929 | 0 |

![VADER counts and compound score frequencies for the two distinct late-year news events](figures/events.png)

Both medians were zero. Reintroducing the repeated November title increased the negative share from 29.4% to 31.4%. Stripping surface cues moved one November headline from neutral to negative. The December sample is small enough that one headline changes a share by 12.5 percentage points.

**What matched?** The [metadata check](results/link_audit.csv) found 11 submissions matching seven headlines after title normalization. Three submissions agreed on outlet and timing. Four timely links pointed to AP stories carried by other publishers, one had uncertain feed timing and three were late. A title match cannot show that an individual reply addresses the story.

### Local scoring run

All four CSV and Parquet pairs reconciled. The [audit](tariff/run_audit.py) independently checked both label passes, score ranges, preprocessing changes, flip flags, date windows and all 15 summary rows against the score records. The [screening table](results/run_screen.csv) contains counts only.

| 2026 news event and link type | Stories | Threads | Received | Scored | In window | Later |
|---|---:|---:|---:|---:|---:|---:|
| November, direct | 2 | 3 | 45 | 43 | 37 | 6 |
| November, syndicated | 1 | 1 | 20 | 17 | 17 | 0 |
| December, syndicated | 1 | 3 | 60 | 58 | 55 | 3 |
| Total | 4 | 7 | 125 | 118 | 109 | 9 |

Five removal or deletion markers and two automated-message markers were excluded. All 55 in-window December replies trace to **one story**. Three threads cannot provide between-story replication. Dates apply to each reply separately from the parent post.

**What remains blocked?** The local scoring step ran, but the developer API export does not meet the [research access requirement](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy). New Reddit outcomes stay outside the research findings. The matched comparison and grouped uncertainty remain open. See the [requirements matrix](REQUIREMENTS.md) for each signed item and response to course feedback.

[Screening counts](results/event_screen.csv) · [Scores and length analysis](results/event_summary.csv) · [Paired changes](results/event_transitions.csv) · [New analysis code](tariff/events.py)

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

The default CLI replays the text-free measurements, registered pilot metadata, vocabulary counts and aggregate confusion matrices. It recomputes agreement from the matrix cells. It checks the saved screening totals and regenerates the research summaries and plots. Only a private run can verify individual scores against the supplied local summaries. It cannot reconstruct raw sentences or rescore them. The notebook runner clears every code output and starts a new kernel. Run the CLI before the notebook. The report renders the reviewed snapshot and its fixed interpretation. Review that narrative again before using different data. Tests requiring the archives, private labels or original capture skip when those inputs are unavailable.

## Private rerun

Keep all source material under the ignored `local/` directory. See [input contracts and source notes](DATA.md) for the approved archives and transcript boundaries. Never open the original notebook in an executing kernel. Never export original records, comments, blind IDs, signed forms or credentials to Git.

```bash
python -m tariff.extract
python -m tariff --local --labels local/deliverables/Human_Labeling.csv
CAPSTONE_LOCAL=1 python scripts/run_notebook.py
python -m pytest -q
python scripts/report.py --author "Your full name"
```

The extractor checks the two archive digests and reads only named data members and saved stdout. The CLI compares pilot results and historical summaries with the research capture. Local raw and scored records stay under `local/inputs/` and `local/derived/`. The named report and original-format blind worksheet go to `local/deliverables/`. The worksheet is never overwritten by the CLI.

### Verify the late-year capture

With the paired original files described in the [data dictionary](DATA.md#late-year-capture), point the following variable to the directory containing `raw/` and `metadata/`. The command uses the existing snapshots. It makes no network requests. Use `--capture` without `--local` to replay the baseline while re-scoring the news. Set both to rerun everything supported by the local evidence.

```bash
export CAPSTONE_CAPTURE="$HOME/capstone-tariff-sentiment/data"
python -m tariff --local --capture "$CAPSTONE_CAPTURE"
CAPSTONE_LOCAL=1 python scripts/run_notebook.py
python scripts/report.py
python -m pytest -q
```

The news and thread metadata digests guard the reviewed inputs. The detailed linkage check stays in `local/derived/`. The notebook reads the same capture variable and rechecks the exported tables. Unset `CAPSTONE_CAPTURE` for a text-free replay.

### Audit a supplied local score export

The optional audit expects one complete four-pair export under the ignored `local/matched_vader/` directory. Use the exact folder containing the scores and three summaries. This step checks an existing run offline. It never collects or scores new Reddit text. Only screening counts pass to the shared tables.

```bash
export CAPSTONE_CAPTURE="$HOME/capstone-tariff-sentiment/data"
export CAPSTONE_MATCHED_RUN="$PWD/local/matched_vader/run_20261219T031229868868Z"
python -m tariff --local --capture "$CAPSTONE_CAPTURE" --matched-run "$CAPSTONE_MATCHED_RUN"
CAPSTONE_LOCAL=1 python scripts/run_notebook.py
python scripts/report.py
python -m pytest -q
unset CAPSTONE_MATCHED_RUN CAPSTONE_CAPTURE
```

The notebook checks the same local artifacts when both paths are set. A clone with neither path set can replay the shared aggregate evidence. See [screening checks and limits](DATA.md#local-scoring-export).

### Reproduce the completed review

The original blank worksheet stays in `local/inputs/`. The completed copy is `local/deliverables/Human_Labeling.csv`, the default for `--local`. Only the human label column changed. The reviewer saw one record at a time and chose positive, neutral or negative for expressed tone. The evaluator regenerates the seeded sample and rejects missing or duplicate IDs, source or text changes and missing or invalid labels. It never fills in a judgment.

Private re-scoring checks all 20 pairs and writes aggregate results under `local/evaluation/` and `results/`. Only cohort-level counts and agreement statistics are shared. Replaying a clone uses the frozen aggregate counts and requires no individual labels.

## Sharing boundary

The repository contains numerical measurements without historical record IDs or text, aggregate terms, public source metadata, source code, plots, the executed notebook and an anonymous report. The original archives, personal report, four matched score export pairs and administrative records stay private. The [PBS transcript](https://www.pbs.org/video/tariffs-struckdown-1771627683/) contains broadcast speech. The repository contains no live collector, Reddit comment bodies, credentials or YouTube comments.
