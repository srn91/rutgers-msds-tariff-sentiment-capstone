# U.S. tariff sentiment in news headlines and Reddit comments

**Rutgers MSDS · Individual capstone · December 2026**

[Read the report](report/analysis.pdf) · [Open the executed notebook](analysis.ipynb) · [Review the signed scope](REQUIREMENTS.md) · [Explore the data dictionary](DATA.md)

Did VADER label archived Reddit comments more negatively than news headlines about U.S. tariffs? **The clearest difference was in positive labels.** The model marked 39 of 100 comments positive, compared with 18 of 100 headlines. The negative shares were much closer, at 36% and 31%.

![Historical VADER label shares for news and Reddit, with the difference and central 95 percent bootstrap range for each measure](figures/archive_gaps.png)

Positive and negative labels together account for the 26-point difference in nonneutral shares. The negative-share range crosses zero. The archive lacks story and thread IDs, so repeated coverage and related replies could make the plotted ranges too narrow.

[Bootstrap results](results/contrast.csv) · [Source distributions](results/distributions.csv) · [Methods and code](tariff/core.py)

**Try the [interactive comparison](report/explorer.html).** Download the HTML file and open it in a browser. The 12 views vary preprocessing, record exclusions and word-count weights. All calculations are available [as a table](results/archive_views.csv). The file runs offline.

## How well did VADER match a reader?

One reviewer classified ten archived headlines and ten archived comments, one at a time, without seeing VADER predictions. **Six of 20 labels agreed.** Agreement expected from the class frequencies was 32%, giving Cohen’s κ of −0.029.

![Three confusion matrices with human rows and VADER columns, showing three matches in each source and six combined](figures/blind_review.png)

The same agreement rate masked different errors. VADER called five human-negative headlines neutral. Among the comments, it assigned nine of ten a positive or negative label. This small review gives little support for treating model scores as a measure of policy stance or public opinion.

[Agreement](results/agreement.csv) · [Confusion matrices](results/confusion.csv) · [Blind review protocol](DATA.md#reproduce-the-completed-review)

## Which headlines correspond to the 109 replies?

Seven threads pointed to **four distinct stories**. Each headline was scored once, regardless of the number of threads or replies it attracted. The figure shows news scores only. The developer API export documents the number of candidate replies. The [research access rules](https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data) preclude using those reply scores in this study. The [scope matrix](REQUIREMENTS.md) separates acquisition, date checks and eligibility.

![AP News, MPR News and ABC News scored zero in both passes. TIME scored minus 0.4215 initially and minus 0.7003 after stripping.](figures/headline_reference.png)

| 2026 event | Linked headlines | Threads | In-window replies | Linked headline mean | Other headline mean |
|---|---:|---:|---:|---:|---:|
| Nov 25–26 · Multi-partner tariff proposal | 3 | 4 | 54 | −0.1405 | −0.1125 (31 titles) |
| Dec 14–15 · U.S.–Vietnam trade deal | 1 | 3 | 55 | 0.0000 | +0.1062 (7 titles) |

Requiring the same outlet leaves 37 November replies and zero December replies. Allowing syndication adds 17 and 55, respectively. All 55 December replies trace to one story. Three threads about it cannot establish variation across stories. The other headlines are the remaining titles from the same news screen. They may have been discussed elsewhere.

<details>
<summary><strong>How the selection narrowed from 726 rows to 109</strong></summary>

The metadata audit found 46 posts. Eleven matched a news title. Three fell outside the date rule and one had ambiguous timing. Of the seven retained threads, three matched the outlet directly and four used syndicated articles.

| Link group | Stories | Threads | Input rows | Scored locally | In dates | Later |
|---|---:|---:|---:|---:|---:|---:|
| November · direct | 2 | 3 | 45 | 43 | 37 | 6 |
| November · syndicated | 1 | 1 | 20 | 17 | 17 | 0 |
| December · syndicated | 1 | 3 | 60 | 58 | 55 | 3 |
| **Total** | **4** | **7** | **125** | **118** | **109** | **9** |

Five rows had deletion or removal markers and two had automation markers. Each reply’s UTC date was checked separately. The four private CSV and Parquet pairs reconciled. The audit cannot establish whether every reply addressed its parent story.

[Link checks](results/link_audit.csv) · [Exclusion counts](results/run_screen.csv) · [Audit code](tariff/run_audit.py)

</details>

[Four headline scores](results/headline_reference.csv) · [Linked and remaining titles](results/news_comparison.csv) · [Matching rules](DATA.md#news-reference-and-source-differences)

### The wider news sample

The Google News query returned 100 items. After applying separate event windows, title rules and duplicate checks, 34 November headlines and eight December headlines remained. The four linked headlines above are included in these totals.

![November had 10 negative, 22 neutral and two positive headlines. December had two negative, three neutral and three positive headlines.](figures/events.png)

November’s mean was −0.1149 and December’s was +0.0929. Both medians were zero. Resampling whole publishers gave central 95% ranges of −0.1792 to −0.0571 for November and −0.0481 to +0.2874 for December. December had only seven publishers. These samples describe different events and cannot establish a trend. See the [publisher sensitivity results](results/publisher_sensitivity.csv).

[Selection counts](results/event_screen.csv) · [Event statistics](results/event_summary.csv) · [Preprocessing transitions](results/event_transitions.csv)

## Does preprocessing or length change the result?

Removing URLs and punctuation and lowercasing the same texts changed six archived comment labels and one archived headline label. Four comments switched directly between negative and positive.

![Paired score differences for the historical samples and separate February pilots](figures/changes.png)

At the 14 word counts represented in both archives, 83 headlines and 36 comments contributed to the comparison. Selecting those records reduced the gap from **26.00 to 18.84 percentage points**. Applying common length weights to those same rows raised it to **20.95 points**. The two steps pushed the result in opposite directions.

[Paired score changes](results/preprocessing.csv) · [Class transitions](results/transitions.csv) · [Length sensitivity](results/length_balance.csv)

<details>
<summary><strong>View word-count distributions and length correlations</strong></summary>

![Empirical distributions of whitespace word counts, with a logarithmic horizontal axis](figures/lengths.png)

Archived headlines had a median of 16 words. Comments had a median of 20.5 and reached 209 words. The association between length and absolute compound score was stronger for comments (Spearman ρ = 0.37) than headlines (0.20).

![Record-level word count against signed compound by cohort](figures/length_score.png)

[Summary statistics and correlations](results/length.csv)

</details>

## What the words and scores measure

The term chart counts every occurrence and combines singular and plural forms. Each rate uses the full count of eligible alphabetic tokens from its own source. The historical archive contained 103 mentions of tariff or tariffs in 1,531 headline tokens and 45 in 3,418 comment tokens.

![Eight policy terms measured per 1,000 alphabetic tokens, separated by source and pilot](figures/terms.png)

The February pilot contains seven headlines and five consecutive PBS broadcast turns. Those turns are speech from one broadcast. They provide no viewer reactions. The two pilots stay separate from the historical archives and the later news events.

<details>
<summary><strong>View all baseline label shares and compound-score distributions</strong></summary>

![Negative, neutral and positive shares for each of the four baseline cohorts](figures/labels.png)

![Empirical cumulative distributions of VADER compound scores in each cohort](figures/scores.png)

Both historical score medians were zero. Their mean difference was +0.0346, with a central bootstrap range from −0.0743 to +0.1428. The larger difference was in how often VADER assigned an outer class.

[Term rates](results/terms.csv) · [February source register](results/sources.csv) · [Pilot results](results/pilots.csv)

</details>

## Individual contribution

Rutgers Spring 2025 Data Wrangling and Husbandry **Group 21** developed the original question and collected the archived news and Reddit texts. This individual extension recovered the saved outputs offline, tested multiline extraction, added the two news windows, checked story links, evaluated blind labels and measured sensitivity to cleaning, duplicate removal and length. Normalized term counts replace word clouds. The analysis makes no sentiment claims from topic clusters.

The original notebook was never executed. The repository contains no source archives, credentials, personal forms, raw comments or private scoring files.

## Run from a clone

Use Python 3.13 from the repository root. No API keys or live data requests are needed for replay.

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

The CLI regenerates the tables and figures from text-free measurements and aggregate counts. The notebook starts with cleared outputs in a fresh kernel. Tests that need private inputs skip in a clone. The [private rerun instructions](DATA.md#private-rerun) describe the original scoring and audit paths.

[Report PDF](report/analysis.pdf) · [Results in CSV and Parquet](results/) · [Automated tests](tests/) · [Responses to course feedback](REQUIREMENTS.md)
