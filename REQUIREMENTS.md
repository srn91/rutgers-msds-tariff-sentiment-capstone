# Signed scope and course feedback

The December 2, 2026 approval and November proposal define the individual extension of Rutgers Spring 2025 Group 21. Page numbers refer to the [review report](report/analysis.pdf). The signed documents and original feedback stay local.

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
| Compare sources and quantify uncertainty | Partial | [Historical contrasts](results/contrast.csv), pp. 4–5 and 15. The [class differences](figures/archive_gaps.png) separate the 21-point positive gap from the five-point negative gap. The row bootstrap is exploratory. The [common-length check](results/length_balance.csv) gives a 20.95-point gap. Unknown historical clusters limit precision. |
| New same-event comparison and grouped uncertainty | Blocked | No eligible comment sample. All three December threads link to one story. A future analysis should review topical relevance and resample stories, preserving all nested threads and comments. Multiple threads per story cannot be treated as independent headline pairs. |
| Evaluate a manually reviewed subset | Satisfied | [Agreement](results/agreement.csv) and [confusion matrices](results/confusion.csv), pp. 10 and 15. One blind reviewer matched 6/20 historical records. No labels transferred to the new samples. |
| Analyze paired preprocessing and length | Satisfied for eligible cohorts | [Baseline changes](results/preprocessing.csv), [length](results/length.csv), [news changes](results/event_transitions.csv) and [news summary](results/event_summary.csv), pp. 6–7 and 11. |
| Reproducible code and documentation | Satisfied | [Notebook](analysis.ipynb), [CLI](tariff/__main__.py), [pinned dependencies](requirements.txt), [instructions](README.md#run-from-a-clone) and [dictionary](DATA.md). A clone can replay the numerical results. Raw scoring requires local inputs. |
| Report with Appendix A cover | Partial | The 16-page review copy has an anonymous cover. A named local copy uses the supplied Rutgers template. The new Reddit comparison is still outstanding. |

## Response to the May 2025 feedback

| Observation | Status | Revision |
|---|---|---|
| Collection dates unclear | Partial | The late-year capture has queries, run time, filters, source dates, units and caps. Historical dates and the February capture time remain unknown. |
| No automated tests or second backup format | Satisfied | Pytest checks CSV and Parquet parity, private data integration, fresh notebook execution outputs and report structure. Both formats are retained locally for private inputs. |
| Limited figures and unclear repeated word counts | Satisfied | [Label shares](figures/labels.png), [score distributions](figures/scores.png), [event plots](figures/events.png) and [term rates](figures/terms.png). Each term occurrence counts once, singular and plural forms are combined, and the rate uses all eligible tokens in its own source. |
| K-means colors interpreted as sentiment | Satisfied | The clustering graphic was omitted. Every sentiment color represents a labeled VADER class. The term chart describes vocabulary only. |
| Widget absent | Optional | Proposal §5 makes interactivity conditional. The review uses reproducible static plots with numerical tables so all evidence survives PDF export. |
| Credit, Git and environment | Satisfied | [README](README.md) credits Group 21. The independent repository preserves separate history, numerical outputs and pinned dependencies. |

The historical comparison is valuable for checking model behavior. It cannot answer how people reacted to the two late-year events.
