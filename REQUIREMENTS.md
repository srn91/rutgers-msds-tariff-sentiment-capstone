# Signed scope and course feedback

The December 2, 2026 approval and November proposal define the individual extension of Rutgers Spring 2025 Group 21. Page numbers refer to the [report](report/analysis.pdf). The signed documents and original feedback stay local.

## From the original draft to the current report

The six-page draft reconstructed the archive, scored the February news and broadcast pilots, and described a planned human evaluation. The current report preserves those samples separately and adds the completed blind study, November and December news screens, a metadata audit, source comparisons with uncertainty, and checks on selection and publisher influence. The question approved on December 2 is unchanged.

| Proposal question | Current evidence | Interpretation |
|---|---|---|
| 1. How do new source distributions compare? | New news, pp. 11 and 14. Linkage and exclusions, pp. 12–13. | **Blocked for the new cross-source estimate.** The export exists. Developer API access alone does not authorize research use. The 109 records are date-screened candidates across four stories. No recent reply outcome enters the estimate. |
| 2. What changes with cleaning, duplicates and length? | Tables 1, 4, 5, 9 and 13. [Twelve archive comparisons](results/archive_views.csv). | Seven archived labels flip. Restricting to common lengths changes the gap by −7.16 points. Reweighting those same rows adds 2.11 points. |
| 3. How well does VADER agree with a reviewer, and how uncertain are estimates? | Tables 2, 8 and 14. Figures 9–10. | One reviewer agreed on 6/20 records. Mean recall across classes is 29.2%. Historical intervals assume independent records. [News intervals](results/publisher_sensitivity.csv) resample publishers. Neither estimates uncertainty for the proposed new source comparison. |
| 4. Which visuals distinguish sentiment and vocabulary? | Figures 1–10 and the [offline comparison](report/explorer.html). | Shares, score distributions, paired changes and error matrices describe VADER. Normalized word rates describe vocabulary. |

## Signed work

| Item | Status | Result and limitation |
|---|---|---|
| Collect and document new U.S. tariff news | Satisfied | [Selection](results/event_screen.csv) and [dictionary](DATA.md#late-year-capture), p. 11. A 100-item snapshot supplies 34 and 8 unique headlines in two separately defined windows. All original titles and feed URLs are local. |
| Collect eligible new Reddit comments | Blocked | The developer API capture is outside the [research program](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy). A local run produced scores, but these are excluded from the research results. An eligible research sample with a compatible event window is still required. |
| Verify event alignment | Partial | [Metadata checks](results/link_audit.csv), p. 12. Eleven title matches include three with matching outlet and plausible timing, four timely cross-outlet matches, one timestamp conflict and three outside the date rule. The [reply-date screen](results/run_screen.csv) leaves 109 in-window records across four stories. [Four reference headlines](results/headline_reference.csv) are counted once each on p. 14. Individual reply relevance remains unverified. |
| Validate and test the workflow | Satisfied | [Baseline checks](tests/test_analysis.py), [news and linkage tests](tests/test_events.py), [artifact tests](tests/test_artifacts.py). Reject blanks, duplicate IDs, broken links between tables, impossible times and out-of-range scores. |
| VADER classification | Partial | [Historical and pilot distributions](results/distributions.csv) and [late-year news](results/event_summary.csv), pp. 5, 11 and 14. The local VADER export passed technical checks on p. 13. Its outcomes remain ineligible for the research comparison. Strict and inclusive endpoints tested. |
| Compare linked headlines with other eligible news | Satisfied | [News-only results](results/news_comparison.csv) and [paired headline scores](figures/headline_reference.png), p. 14. Three November and one December headline are separated from 31 and seven other titles. This is a supplementary check. |
| Reconcile the completed export | Satisfied | [Validator](tariff/run_audit.py) and [tests](tests/test_run_audit.py), p. 13. The four private file pairs agree. All 118 local scores reconcile to both summary levels. Nine rows postdate their event windows. Only screening counts from this export are shared. |
| Compare sources and quantify uncertainty | Partial | [Historical contrasts](results/contrast.csv), pp. 4–5 and 16. The [class differences](figures/archive_gaps.png) separate the 21-point positive gap from the five-point negative gap. The row bootstrap is exploratory. The [common-length check](results/length_balance.csv) gives a 20.95-point gap. Unknown historical clusters limit precision. |
| New same-event comparison and grouped uncertainty | Blocked | No eligible comment sample. All three December threads link to one story. A future analysis should review topical relevance and resample stories, preserving all nested threads and comments. Multiple threads per story cannot be treated as independent headline pairs. |
| Evaluate a manually reviewed subset | Satisfied | [Agreement](results/agreement.csv) and [confusion matrices](results/confusion.csv), pp. 10 and 16. One blind reviewer matched 6/20 historical records. No labels transferred to the new samples. |
| Analyze paired preprocessing and length | Satisfied for eligible cohorts | [Baseline changes](results/preprocessing.csv), [length](results/length.csv), [news changes](results/event_transitions.csv) and [news summary](results/event_summary.csv), pp. 6–7 and 11. |
| Reproducible code and documentation | Satisfied | [Notebook](analysis.ipynb), [CLI](tariff/__main__.py), [pinned dependencies](requirements.txt), [instructions](README.md#run-from-a-clone) and [dictionary](DATA.md). A clone can replay the numerical results. Raw scoring requires local inputs. |
| Report format and cover | Satisfied | The named 17-page PDF follows the supplied Appendix A example. The repository copy omits the student name. Formatting is assessed independently of the new data requirement. |

## Response to the May 2025 feedback

| Observation | Status | Revision |
|---|---|---|
| Collection dates unclear | Satisfied for new capture | The late-year capture has queries, run time, filters, source dates, units and caps. Historical dates and the February capture time remain unknown. |
| No automated tests or second backup format | Satisfied | Pytest checks CSV and Parquet parity, private data integration, fresh notebook execution outputs and report structure. Both formats are retained locally for private inputs. |
| Limited figures and unclear repeated word counts | Satisfied | [Label shares](figures/labels.png), [score distributions](figures/scores.png), [event plots](figures/events.png) and [term rates](figures/terms.png). Each term occurrence counts once, singular and plural forms are combined, and the rate uses all eligible tokens in its own source. |
| K-means colors interpreted as sentiment | Satisfied | The clustering graphic was omitted. Every sentiment color represents a labeled VADER class. The term chart describes vocabulary only. |
| Widget absent | Satisfied | The [offline comparison](report/explorer.html) varies three choices. Table 13 reproduces the length sequence in print. Download and open the HTML locally. |
| Credit, Git and environment | Satisfied | [README](README.md) credits Group 21. The independent repository preserves separate history, numerical outputs and pinned dependencies. |

## Rutgers document structure

The supplied guidelines §5.1 call the example Appendix B. The accompanying appendixes file actually places the master’s cover in Appendix A and the approval form in Appendix B. The named report follows the cover example. The degree language describes how a project contributes to the overall degree. It carries no assessment of the work.

| Guideline | Where to find it |
|---|---|
| §5.1 Title page | Page 1. Project title, author in the local copy, degree, specialization, university and month. |
| §§5.2–5.6 Front matter | Page 2. Abstract, contents, 14 table titles and 10 figure titles with linked page numbers. A separate dedication is optional. Group 21 is credited on page 3. |
| §5.7 Main text | Pages 3–16. Each numbered section begins on its own page. The conclusion is on page 16. |
| §5.8 References | Page 17. Numbered sources, publication links and reproducibility notes. The notebook and scripts accompany the report. |

The historical comparison is valuable for checking model behavior. It cannot answer how people reacted to the two late-year events.
