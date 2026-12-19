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
| `contrast` | Historical Reddit minus historical news. Mean score in compound units and share differences in percentage points. Central 95% percentile range under independent within-source resampling, 10,000 draws, NumPy seed 20260220. Missing thread and story IDs preclude cluster resampling. |
| `terms` | Occurrences, all eligible tokens and rates per 1,000 tokens by cohort. Count lowercase ASCII letter runs after HTTP link removal. Count repetitions, combine singular and plural, and retain all eligible tokens in the denominator. See the fixed eight-term vocabulary in the scoring module. |

### Scoring and exclusions

The primary variant follows the evidence pack. Collapse whitespace, remove lowercase named HTML entities and trim. For the stripped variant, remove HTTP URLs and non-word punctuation, lowercase and normalize spaces. Both use [VADER](https://doi.org/10.1609/icwsm.v8i1.14550) from vaderSentiment 3.3.2. Classify scores ≤ −0.05 as negative, scores ≥ +0.05 as positive and all interior scores as neutral. The proposal's strict alternative changes only the two endpoints, absent here.

Exact duplicates are excess occurrences after minimal normalization within a single source, keeping the first. The deduplicated variant removes only these. The filtered variant also excludes unavailable-text markers and repeated news titles identified after case folding and dropping the final publisher suffix for matching only. Labels still use the same minimal score. One duplicate also carries a placeholder flag. Exclusion uses the union of flags. Blank fields are never interpreted as neutral sentiment.

[The review report](report/analysis.pdf) describes the study limitations. The private named report uses the Rutgers Appendix A cover, including the specialization wording from the supplied template.
