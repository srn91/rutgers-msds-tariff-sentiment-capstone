# Data dictionary and reproduction notes

## Observation units

| Cohort | Unit and sampling rule | Dates and limitations |
|---|---|---|
| `history_news` | One numbered Google News item from Group 21's saved output, including the displayed publisher suffix. All 100 retained. | Spring 2025 course archive. Retrieval and publication dates unknown. |
| `history_reddit` | One numbered comment from that archive. Multiline text and internal lists stay with the parent item. All 100 retained for the baseline. | Dates, submission IDs, threads and inclusion probabilities unknown. Three deleted or removed markers. |
| `pilot_news` | One distinct publisher headline concerning the Supreme Court tariff ruling or immediate policy response. Four outlets, seven records. | Publication dates February 20–23, 2026. The pack omits original query wording and collection date. The event description is a selection rule. |
| `pilot_pbs` | Five consecutive speaker turns in one [PBS News Hour segment](https://www.pbs.org/video/tariffs-struckdown-1771627683/). | Broadcast February 20, 2026. Transcript rechecked December 18, 2026. Dependent turns from one conversation. |

No record is joined across sources for sentiment comparison. The historical search topic was “Trump tariffs.” The two new pilots have no Reddit counterpart. Their dates describe an event window, with no claim that all eligible stories were captured.

## Local input contract

Keep these files in `local/inputs/` on the authorized machine. They are excluded by design.

- `group21.zip` is the private copy of the original Group 21 archive. The extractor reads only saved streams from zero-based cells 4 and 5. It accepts the next expected numbered prefix, preserving a nested list inside Reddit item 25. The original summary in saved cell 10 is credited separately in the report.
- `Rutgers_Capstone_Evidence_With_Broadcast.zip` supplies `news.csv`, the two scored headline tables, video metadata, scoring rules and aggregate reference results. The code never runs programs from either archive. SHA-256 values in the extractor bind the workflow to reviewed versions.
- `pbs_turns.json` is a private ordered list of five strings. In the linked PBS transcript, start at the analyst's first answer about legal authority and end after her answer about refunds. Use the capture blocks 189–198, 199–200, 201–207, 208–213 and 214–221. Strip speaker prefixes, replace caption hash runs with spaces and collapse whitespace. Treat source line numbers as capture locators, which may move on the live page. Preserve the shortened word in the fourth turn. Expected whitespace counts are 110, 41, 59, 31 and 112.
- `Human_Labeling.csv` contains `id`, `source`, `text` and `human_label`. The original template remains blank. The completed private copy in `local/deliverables/` holds the 20 reviewer judgments. Python's seeded random sampler (597) draws ten per historical source in archive order and shuffles the twenty together. The evaluator matches by ID even if the file is reordered. It verifies formula-protected display text and source.
- Extracted CSV and Parquet files are named by cohort. Each has a local `record_id`, `cohort`, `text` and `date`. Pilots add `outlet`, `url` and `retrieved`. PBS also includes source line bounds, speaker role and topic. Private files may contain quoted text or spreadsheet-active characters. Read them as data with Python.

## Shared outputs

For every stem below, `results/` contains CSV and Parquet versions. CSV floats use 12 significant digits and Parquet preserves the underlying numerical precision. The tests compare the formats with numerical tolerance.

| Stem | Columns and interpretation |
|---|---|
| `sources` | Public pilot register with cohort, local source locator H1–H7 or B1–B5, published or broadcast date, retrieval status, outlet and URL. The same PBS link appears five times by design. |
| `pilots` | Source register plus whitespace word count, minimal and stripped compound scores, minimal label and role. No headline or transcript text. |
| `measurements` | One row per input, sorted by numerical fields within source. No original order or historical IDs. `score` and `clean_score` are paired VADER compounds in [−1, 1]. `words` counts whitespace tokens before stripping. `placeholder`, `duplicate` and `title_repeat` are Boolean flags. |
| `audit` | Input size, blank count, excess exact copies, unavailable-text markers, repeated news titles, primary and filtered denominators, and number with known dates. Any blank or invalid input fails the build. |
| `distributions` | Cohort and variant, n, mean, sample SD, extrema, quartiles, median, three class counts and percentages. Each percentage divides by its own row's n. |
| `preprocessing` | Per cohort, count changed, mean and median signed change, mean and maximum absolute change, label flips, flip percent, and exact endpoint counts for each pass. Changes are stripped minus minimal. |
| `transitions` | All nine minimal-to-stripped label combinations per cohort including zeros. These are paired model outputs, separate from the human evaluation. |
| `confusion` | Counts by cohort, human class (row) and VADER class (column). All nine cells per matrix include explicit zeros. The balanced 20-record matrix equals the elementwise sum of the two 10-record matrices. Use either the combined matrix or the two source matrices to avoid double-counting. |
| `agreement` | Review count, diagonal matches, agreement fraction, expected agreement from class marginals and unweighted Cohen’s kappa by cohort. Expected agreement is the sum of products of human and model proportions for each class. Kappa is (observed − expected) / (1 − expected), undefined if expected is one. |
| `length` | Whitespace-token minimum, quartiles, median, mean, maximum, Pearson and Spearman correlations with signed score, and Spearman correlation with absolute score. Ranks use average ties. |
| `contrast` | Historical Reddit minus historical news. Mean score in compound units and share differences in percentage points, including the positive and negative contributions to the nonneutral gap. Central 95% percentile range under independent within-source resampling, 10,000 draws, NumPy seed 20260220. Missing thread and story IDs preclude cluster resampling. |
| `terms` | Occurrences, all eligible tokens and rates per 1,000 tokens by cohort. Count lowercase ASCII letter runs after HTTP link removal. Count repetitions, combine singular and plural, and retain all eligible tokens in the denominator. See the fixed eight-term vocabulary in the scoring module. |

### Scoring and exclusions

The primary variant follows the evidence pack. Collapse whitespace, remove lowercase named HTML entities and trim. For the stripped variant, remove HTTP URLs and non-word punctuation, lowercase and normalize spaces. Both use [VADER](https://doi.org/10.1609/icwsm.v8i1.14550) from vaderSentiment 3.3.2. Classify scores ≤ −0.05 as negative, scores ≥ +0.05 as positive and all interior scores as neutral. The proposal's strict alternative changes only the two endpoints, absent here.

Exact duplicates are excess occurrences after minimal normalization within a single source, keeping the first. The deduplicated variant removes only these. The filtered variant also excludes unavailable-text markers and repeated news titles identified after case folding and dropping the final publisher suffix for matching only. Labels still use the same minimal score. One duplicate also carries a placeholder flag. Exclusion uses the union of flags. Blank fields are never interpreted as neutral sentiment.

[The research report](report/analysis.pdf) describes the study limitations. The private named report uses the Rutgers Appendix A cover, including the specialization wording from the supplied template.

## Late-year capture

The private capture directory contains `raw/` and `metadata/`. The supplied run timestamp is 2026-12-19 02:29:54 UTC (December 18, 9:29 p.m. in New Jersey). It was set once before retrieval. It does not measure the exact return time of each record. The UTC suffix explains the December 19 filenames.

### News sampling and scoring

- The two `raw/news_tariffs_raw_20261219` files hold the same 100 Google News RSS results. The GNews query was `US tariffs`, period `30d`, maximum 100. Observed publication times range from 2026-11-19 08:00:00 to 2026-12-18 19:05:39 UTC. All 100 feed URLs, IDs and full strings were unique. There were 50 publishers, no blanks and one extra normalized title. The generated news ID depends on the collector's Python hash and order. Use the stored URL for joins within this frozen capture.
- The collection includes publisher, title, feed description, URL, publication timestamp, query, period, retrieval time and platform. Only titles are scored. Remove the exact stored publisher suffix, then use Unicode NFKC, HTML unescaping, case folding and collapsed spaces for matching. Preserve original case and punctuation for the minimal score. Choose the earliest feed copy within a window, breaking ties by URL. No near-duplicate or syndicated-story independence assumption is made.
- The two screens are retrospective, selected after inspecting coverage and before scoring. All dates are inclusive UTC calendar dates. They select relevant news independently of Reddit. They are not two samples of a single event.
- **November 25–26, 2026.** Require a whole word `tariff` or `tariffs` and at least one of China, EU, European Union, Brazil, 14, partner, partners, capacity, countries or factories. Of 44 in-window titles, 35 meet both tests. The earliest-copy rule retains 34 from 25 publishers.
- **December 14–15, 2026.** Require Vietnam and either tariff, tariffs or the phrase trade deal. Of 14 in-window titles, eight meet both tests, from seven outlets. The remaining 42 records in the 100-item feed fall outside both windows. Keyword selection can omit relevant stories or retain ambiguous ones.
- Score minimal and stripped text with the baseline functions after removing the suffix. Apply proposal §4.2 strictly, assigning both exact endpoints to neutral. There were zero endpoint hits. This choice preserves the earlier analysis and allows direct comparison of threshold conventions.

### Metadata audit only

The collector searched five communities for `US tariffs OR Trump tariffs` with the month filter, newest posts first, a maximum of 25 submissions per community and up to the first 20 available comments after discarding unexpanded branches. Four communities contributed rows. The filter applies to posts. Recorded comment times span 2026-11-21 12:16:48 to 2026-12-18 23:48:27 UTC. The raw 726 rows are not an eligible research sample. No author data is needed.

Read only projected comment and submission identifiers, submission titles, communities, timestamps and query fields from both `raw/reddit_tariffs_raw_20261219` files. Match the normalized submission title to the normalized headline. Check the 11 resulting IDs and their candidate URLs against both files under `metadata/api_20261219T024656711109Z/reddit_threads`. The shared metadata retrieval time is 2026-12-19 02:46:56 UTC. Ignore the earlier offline placeholder export. Verify each permalink, post chronology and article host. The private crosswalk stays in `local/derived/thread_audit` in both formats. It contains no comment bodies.

Require a matching publication date or the next UTC calendar day for the timing screen. This is a retrospective rule, not an elapsed 24-hour limit. Flag a feed time later than the post even on the same date. The BBC case is ambiguous because 75/100 feeds show exactly 08:00 UTC. Distinct URLs may also reflect tracking parameters. Publisher agreement means the outbound domain matches the outlet on the feed. It does not prove that a Google News redirect resolves to the exact canonical page.

Three timely threads agree with the outlet, including two linked to the same [TIME article](https://time.com/article/2026/11/26/china-brazil-eu-push-back-against-trump-tariffs/). Four timely threads link to AP under titles syndicated by [MPR](https://www.mprnews.org/story/2026/11/26/china-and-other-us-trading-partners-hit-back-at-trumps-new-tariff-plans) and [ABC](https://abcnews.com/Business/wireStory/us-vietnam-sign-trade-deal-includes-boeing-planes-138918765). The other three posts lag by two, six and eight days. All three fall outside the time rule. These are provenance checks only. The [research access requirement](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy) remains unresolved for this developer API capture.

### Additional paired result tables

| Stem | Meaning |
|---|---|
| `event_screen` | Dates, in-window totals, failures of the keyword rule, excess normalized titles, retained titles and publisher counts. |
| `event_scores` | Sorted numerical news measurements, including the repeat for sensitivity. Each row is an event code, repeat flag, whitespace length and the two compound scores. |
| `event_summary` | Disjoint events, each with a unique-title estimate and a with-repeats sensitivity run on overlapping observations. Do not sum variants. Delta is stripped minus minimal. Correlations use the minimal signed score or its absolute value. |
| `event_transitions` | All nine primary-to-stripped combinations per event, unique titles only. |
| `link_audit` | Mutually exclusive metadata checks. Threads, distinct titles, publisher matches and counts by screened event. Three late posts belong to neither screened event. No individual thread identifiers or URLs appear in this table. |

## Local scoring export

The separate local run is a technical audit source. Its comment scores, labels, event summaries and thread summaries remain excluded from Git and research outcomes. The release contains only the processing counts in `run_screen`. The supplied VADER 3.3.2 export uses the proposal’s strict thresholds in both passes. A compound score of exactly −0.05 or +0.05 is neutral. The checker does not rerun VADER on the original comment text.

The private folder contains four CSV/Parquet pairs. The local validator rejects incomplete, inconsistent or blank pairs before exporting an aggregate.

| Local stem | Checks |
|---|---|
| `comment_scores` | One row per scored comment. Require unique local keys, valid event, story and thread assignments, exact UTC dates, positive word counts and Boolean flags. Verify each compound in [−1,1], each component in [0,1] and the component sum within 0.001 of one for rounding. Reclassify both scores. Recompute stripped minus minimal score and label changes. |
| `screening` | One count per event, match type and disposition. Reconcile the number scored and all exclusions to the selected thread sizes. Unavailable covers literal removal and deletion markers. Automation is flagged by explicit bot or automatic-action text. A blank minimal or stripped text is excluded. |
| `event_summary` | Five combinations of event, direct or syndicated match and whether the reply falls inside the news dates. Recompute counts, means, medians, changes and repeat flags from individual exported rows. |
| `thread_summary` | The same checks with story and thread keys added. Ten summary rows can represent seven threads because the in-window flag splits three threads. |

The original run uses a thread’s position in the reviewed chronological crosswalk to assign its local key. Stories use first appearance of each distinct candidate news URL. The validator checks the mapping against the seven selected threads and checks each day’s scored row count against available timestamped records. No raw identifiers leave the private workspace. It cannot independently verify exact text, recompute repeat flags from bodies or judge the relevance of each reply from scores alone.

**Screened rows.** Direct links agree on headline, outlet and timing. Syndicated links point to AP stories under the titles carried by other outlets. There are 125 selected records, five unavailable markers, two automation markers and no other empty records. The score export has 118 rows. The 109 within the event dates comprise 37 direct November replies, 17 syndicated November replies and 55 syndicated December replies. Six November and three December replies arrived later. The three December threads represent one story. The count table is an audit of exclusions, with no estimate of sentiment or cross-platform effect.

## Historical length sensitivity

`length_balance` reports weighted nonneutral percentages and the Reddit-minus-news difference in percentage points. Use only archive word counts observed in both sources. For each length, compute each source's own nonneutral rate, then give both rates the same weight equal to the smaller source count at that length divided by the sum of all such minima. The raw sum of minima is 24. It is a weight denominator, not a count of actual record pairs. The primary sample covers 83 headlines and 36 comments across 14 shared lengths. The filtered version repeats the calculation after the baseline exclusions. Records from February and the late-year files never enter this calculation.


## News reference and source differences

The four reference titles are a subset of the 42 screened event headlines. They never enter a second copy of the main sample. The shared `headline_reference` table reports the feed outlet, publication date, link type, whitespace length and paired scores and labels. Public outlet names are shortened for readability. It contains no Reddit scores, post keys, raw titles or reply text.

The private build matches selected feed URLs to unique screened news records and checks event identity. It keeps one row for a repeated story even when several threads point to the same URL. `news_comparison` partitions each event into linked and remaining titles, so the groups are disjoint. The replay preserves multiplicities when different titles have identical numerical features. The remaining group means no link was found among the seven selected threads. It makes no statement about broader readership.

The historical nonneutral share equals positive plus negative shares. The same 10,000 within-source bootstrap samples produce all three differences. The point estimates add to 26 percentage points. Do not add interval endpoints. The archive lacks thread identifiers, which limits the precision of row resampling.

## Sensitivity tables and offline comparison

- [Archive views](results/archive_views.csv) crosses original or filtered rows, minimal or stripped scores, and three word-count treatments. In the full and shared-length views each retained row counts once. The balanced view uses the shared records with the weights described above. Reported n always counts records before weighting. Mean compound and all percentages use the selected weights. Word counts stay fixed across scoring passes. The [offline comparison](report/explorer.html) contains only the 24 aggregate rows for these 12 views. To reproduce Table 13, select minimal text and all records and change only word count.
- [Publisher blocks](results/publisher_blocks.csv) has one row per outlet within each 2026 news event. It stores the event, unique headline count and sum of minimally processed VADER scores. Two rows can have the same values when their publishers differ. Keep both rows. Grouping never crosses events. The private build recomputes blocks from publisher and title fields.
- [Publisher sensitivity](results/publisher_sensitivity.csv) compares the title mean to the unweighted mean of outlet means. The omission range drops one outlet at a time. The bootstrap resamples the observed number of outlets with replacement within each event, preserving each outlet’s complete set of headlines. Each draw divides the summed scores by the summed title counts. The central 95% uses empirical percentiles over 10,000 draws with seed 20260220, November first. Shared wire copy can cause dependence across outlets. Neither this range nor the historical resampling estimates uncertainty across Reddit threads.

## Private rerun

Keep all source material under the ignored `local/` directory. See [input contracts and source notes](#local-input-contract) for the approved archives and transcript boundaries. Never open the original notebook in an executing kernel. Never export original records, comments, blind IDs, signed forms or credentials to Git.

```bash
python -m tariff.extract
python -m tariff --local --labels local/deliverables/Human_Labeling.csv
CAPSTONE_LOCAL=1 python scripts/run_notebook.py
python -m pytest -q
python scripts/report.py --author "Your full name"
```

The extractor checks the two archive digests and reads only named data members and saved stdout. The CLI compares pilot results and historical summaries with the research capture. Local raw and scored records stay under `local/inputs/` and `local/derived/`. The named report and original-format blind worksheet go to `local/deliverables/`. The worksheet is never overwritten by the CLI.

### Verify the late-year capture

With the paired original files described in the [data dictionary](#late-year-capture), point the following variable to the directory containing `raw/` and `metadata/`. The command uses the existing snapshots. It makes no network requests. Use `--capture` without `--local` to replay the baseline while re-scoring the news. Set both to rerun everything supported by the local evidence.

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

The notebook checks the same local artifacts when both paths are set. A clone with neither path set can replay the shared aggregate evidence. See [screening checks and limits](#local-scoring-export).

### Reproduce the completed review

The original blank worksheet stays in `local/inputs/`. The completed copy is `local/deliverables/Human_Labeling.csv`, the default for `--local`. Only the human label column changed. The reviewer saw one record at a time and chose positive, neutral or negative for expressed tone. The evaluator regenerates the seeded sample and rejects missing or duplicate IDs, source or text changes and missing or invalid labels. It never fills in a judgment.

Private re-scoring checks all 20 pairs and writes aggregate results under `local/evaluation/` and `results/`. Only cohort-level counts and agreement statistics are shared. Replaying a clone uses the frozen aggregate counts and requires no individual labels.
