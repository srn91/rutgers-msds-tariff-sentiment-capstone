"""Render the capstone report. A named Appendix A copy can only go under local/."""

import argparse
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

TITLE = "Comparative Sentiment Analysis of News Headlines and Reddit Discussions on U.S. Tariffs"
INK, MID, ACCENT, LINE = "#152C45", "#415774", "#086F70", "#CEDBE2"
LEFT, WIDTH = 55, 502
NAMES = ["Archived news", "Archived Reddit", "February news", "PBS speech"]
SECTIONS = [
    "Introduction and source audit",
    "Methods and uncertainty",
    "Sentiment distributions",
    "Paired preprocessing changes",
    "Length and score magnitude",
    "February pilots",
    "Language and interpretation",
    "Blind validation and error analysis",
    "Two late-year news events",
    "Which links support a match?",
    "Audit of the local scoring run",
    "Four linked news headlines",
    "Sensitivity to sample composition",
    "What the evidence supports",
    "References and source notes",
]
TABLES = [
    ("Record counts and exclusions", 3),
    ("Historical differences and intervals", 4),
    ("Counts and compound scores", 5),
    ("Effects of stripping text", 6),
    ("Word counts and correlations", 7),
    ("Publisher headlines", 8),
    ("Broadcast turns", 8),
    ("Blind review confusion matrix", 10),
    ("News selection and classification", 11),
    ("Title, publisher and timing checks", 12),
    ("Screening by event and link type", 13),
    ("Linked and remaining headlines", 14),
    ("Length selection and weighting", 15),
    ("News means by publisher weighting", 15),
]
FIGURES = [
    ("Sentiment shares", 5),
    ("Compound score distributions", 5),
    ("Paired changes in score", 6),
    ("Word-count distributions", 7),
    ("Length versus signed score", 7),
    ("Policy terms per 1,000 tokens", 9),
    ("Labels and scores by news event", 11),
    ("Scores of linked news headlines", 14),
    ("Historical gaps and uncertainty", 16),
    ("Blind judgments by source", 16),
]


def read(name):
    return pd.read_parquet(f"results/{name}.parquet")


def link(url, label):
    return f'<link href="{escape(url)}" color="{ACCENT}"><u>{escape(label)}</u></link>'


class Report:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.c = canvas.Canvas(
            str(path), pagesize=(612, 792), invariant=1, pageCompression=1
        )
        self.c.setAuthor("Rutgers MSDS individual research project")
        self.c.setTitle(TITLE)
        self.c.setSubject("Individual capstone, December 2026")
        self.number = 0
        self.y = 0

    def text(self, x, y, t, size=10, font="Helvetica", color=INK, align="left"):
        self.c.setFillColor(colors.HexColor(color))
        self.c.setFont(font, size)
        fn = {
            "left": self.c.drawString,
            "right": self.c.drawRightString,
            "center": self.c.drawCentredString,
        }[align]
        fn(x, y, str(t))

    def line(self, y):
        self.c.setStrokeColor(colors.HexColor(LINE))
        self.c.setLineWidth(0.6)
        self.c.line(LEFT, y, LEFT + WIDTH, y)

    def cover(self, author):
        self.number = 1
        self.c.bookmarkPage("p1")
        self.c.addOutlineEntry("Title page", "p1")
        for y, t in [
            (636, "Comparative Sentiment Analysis of News Headlines"),
            (609, "and Reddit Discussions on U.S. Tariffs"),
        ]:
            self.text(306, y, t, 19, "Times-Bold", "#111111", "center")
        for y, t in [
            (519, "By"),
            (492, author or "Author omitted from repository copy"),
            (390, "A Research Project Submitted in"),
            (368, "Partial Fulfillment of the"),
            (346, "Requirements for the Degree of Master of Science in Statistics"),
            (324, "Specialization in Data Science (MSDS)"),
            (280, "At"),
            (258, "Rutgers, the State University of New Jersey"),
            (157, "December 2026"),
        ]:
            self.text(306, y, t, 14, "Times-Roman", "#111111", "center")

    def start(self, title):
        if self.number > 1:
            self.end_check()
        self.c.showPage()
        self.number += 1
        key = f"p{self.number}"
        self.c.bookmarkPage(key)
        self.c.addOutlineEntry(title, key)
        self.text(
            LEFT,
            752,
            "RUTGERS    /    M.S. IN DATA SCIENCE",
            9,
            "Helvetica-Bold",
            ACCENT,
        )
        self.text(
            557,
            752,
            "U.S. TARIFFS    /    SENTIMENT ANALYSIS",
            9,
            "Helvetica",
            MID,
            "right",
        )
        self.line(741)
        self.text(LEFT, 703, title, 24, "Times-Bold")
        self.line(48)
        self.text(
            LEFT,
            32,
            "Individual capstone     /     December 2026",
            9,
            "Helvetica",
            MID,
        )
        self.text(557, 32, self.number, 10, "Helvetica-Bold", MID, "right")
        self.y = 683

    def end_check(self):
        print(f"Page {self.number} body ends at {self.y:.1f} pt")
        if self.y < 49:
            raise ValueError(f"Page {self.number} exceeded the body area")

    def h(self, title):
        self.y -= 16
        self.text(LEFT, self.y, title, 13, "Helvetica-Bold", ACCENT)
        self.y -= 10

    def para(self, s, size=11.5, gap=10):
        style = ParagraphStyle(
            "text",
            fontName="Times-Roman",
            fontSize=size,
            leading=size * 1.33,
            textColor=colors.HexColor(INK),
        )
        p = Paragraph(s, style)
        _, ht = p.wrap(WIDTH, 700)
        self.y -= ht
        p.drawOn(self.c, LEFT, self.y)
        self.y -= gap

    def caption(self, tag, title):
        self.y -= 11
        self.text(LEFT, self.y, tag.upper(), 9.3, "Helvetica-Bold", ACCENT)
        self.text(LEFT + 61, self.y, title, 10.2, "Helvetica-Bold")
        self.y -= 9

    def table(self, number, rows, widths, left=(0,), height=20):
        self.caption(f"Table {number}", TABLES[number - 1][0])
        if sum(widths) != WIDTH:
            raise ValueError("Table width mismatch")
        for i, row in enumerate(rows):
            self.y -= height
            if i == 0 or i % 2 == 0:
                self.c.setFillColor(colors.HexColor(INK if not i else "#EFF4F6"))
                self.c.rect(LEFT, self.y, WIDTH, height, stroke=0, fill=1)
            x = LEFT
            for j, (w, value) in enumerate(zip(widths, row, strict=True)):
                font = "Helvetica-Bold" if not i else "Helvetica"
                if self.c.stringWidth(str(value), font, 9.4) > w - 10:
                    raise ValueError(f"Cell too wide: {value}")
                self.text(
                    x + 6 if j in left else x + w - 6,
                    self.y + height / 2 - 3.4,
                    value,
                    9.4,
                    font,
                    "#FFFFFF" if not i else INK,
                    "left" if j in left else "right",
                )
                x += w
        self.line(self.y)
        self.y -= 12

    def fig(self, number, filename, max_height):
        self.caption(f"Figure {number}", FIGURES[number - 1][0])
        pic = ImageReader(f"figures/{filename}.png")
        w, h = pic.getSize()
        ratio = min(max_height / h, WIDTH / w)
        self.y -= h * ratio
        self.c.drawImage(
            pic, (612 - w * ratio) / 2, self.y, w * ratio, h * ratio, mask="auto"
        )
        self.y -= 10

    def contents(self, title, entries, x, top, width):
        self.text(x, top, title, 12, "Helvetica-Bold", ACCENT)
        for i, (label, page) in enumerate(entries, 1):
            y = top - i * 13.5
            self.text(x, y, label, 9.5)
            self.text(x + width, y, page, 9.5, "Helvetica-Bold", MID, "right")
            self.c.linkRect(
                "", f"p{page}", (x, y - 3, x + width, y + 10), relative=0, thickness=0
            )

    def save(self):
        self.end_check()
        self.c.save()


def render(author):
    path = Path(
        "local/deliverables/Rutgers_MSDS_Capstone.pdf"
        if author
        else "report/analysis.pdf"
    )
    r = Report(path)
    dist = read("distributions").query("variant == 'primary'")
    paired = read("preprocessing")
    pilots = read("pilots")
    labels = ["negative", "neutral", "positive"]
    review = read("agreement").set_index("cohort")
    counts = (
        read("confusion")
        .query("cohort == 'all_blind'")
        .pivot(index="human", columns="vader", values="count")
        .loc[labels, labels]
    )
    overall = review.loc["all_blind"]
    recent = (
        read("event_summary")
        .query("variant == 'unique'")
        .merge(read("event_screen"), on="event", validate="one_to_one")
    )
    links = read("link_audit")
    flow = read("run_screen")
    balance = read("length_balance")
    comparison = read("news_comparison")
    reference = read("headline_reference")
    by_outlet = read("publisher_sensitivity")
    views = read("archive_views")
    original = views.query("selection == 'all' and method == 'minimal'")
    rates = original.pivot(index="lengths", columns="cohort", values="nonneutral_pct")
    gaps = rates.history_reddit - rates.history_news
    differences = read("contrast").set_index("metric")
    if (
        dist.n.tolist() != [100, 100, 7, 5]
        or gaps.loc[["all", "shared", "balanced"]].round(2).tolist()
        != [26, 18.84, 20.95]
        or by_outlet[["n", "outlets"]].values.tolist() != [[34, 25], [8, 7]]
        or by_outlet[["mean", "equal_outlets", "p025", "p975"]].round(4).values.tolist()
        != [[-0.1149, -0.1123, -0.1792, -0.0571], [0.0929, 0.1262, -0.0481, 0.2874]]
        or paired.flips.tolist() != [1, 6, 0, 0]
        or dist.neutral.tolist() != [51, 25, 1, 0]
        or len(pilots) != 12
        or counts.values.tolist() != [[2, 5, 1], [1, 1, 2], [3, 2, 3]]
        or review.matches.to_dict()
        != {"all_blind": 6, "history_news": 3, "history_reddit": 3}
        or overall.agreement != 0.30
        or overall.expected_agreement != 0.32
        or round(overall.kappa, 3) != -0.029
        or recent[
            ["n", "negative", "neutral", "positive", "changed", "flips"]
        ].values.tolist()
        != [[34, 10, 22, 2, 2, 1], [8, 2, 3, 3, 0, 0]]
        or recent.endpoints.sum() != 0
        or links.threads.tolist() != [3, 1, 4, 3]
        or links.titles.tolist() != [2, 1, 2, 2]
        or flow[
            [
                "stories",
                "threads",
                "received",
                "automation_marker",
                "unavailable",
                "scored",
                "in_window",
                "outside_window",
            ]
        ].values.tolist()
        != [
            [2, 3, 45, 1, 1, 43, 37, 6],
            [1, 1, 20, 1, 2, 17, 17, 0],
            [1, 3, 60, 0, 2, 58, 55, 3],
        ]
        or flow.empty_after_cleaning.sum() != 0
        or balance.gap_pp.round(2).tolist() != [20.95, 20.61]
        or reference.outlet.tolist() != ["AP News", "MPR News", "TIME", "ABC News"]
        or reference.score.tolist() != [0.0, 0.0, -0.4215, 0.0]
        or reference.clean_score.tolist() != [0.0, 0.0, -0.7003, 0.0]
        or comparison[["n", "negative", "neutral", "positive"]].values.tolist()
        != [[3, 1, 2, 0], [31, 9, 20, 2], [1, 0, 1, 0], [7, 2, 2, 3]]
        or differences.loc["positive_pct", ["reddit_minus_news", "p025", "p975"]]
        .round(4)
        .tolist()
        != [21.0, 9.0, 33.0]
    ):
        raise ValueError(
            "The evidence has changed. Reconcile the narrative before rendering."
        )
    r.cover(author)
    r.start("Abstract")
    r.para(
        "How does VADER classify U.S. tariff coverage and discussion? In the Group 21 archive, "
        "75 of 100 comments and 49 of 100 headlines received positive or negative labels. "
        "Positive labels accounted for 21 of the 26 percentage points separating them. "
        "A blind reviewer agreed with six of 20 labels, limiting inferences about perceived tone.",
        11.8,
        7,
    )
    r.para(
        "Restricting both samples to shared word counts reduced the gap to 18.84 points. "
        "Applying common length weights to those same records raised it to 20.95 points.",
        11.5,
        7,
    )
    r.para(
        "In two 2026 events, VADER labeled 22 of 34 November headlines and three of eight December "
        "headlines neutral. Seven threads linked to four titles. The developer export supported a "
        "linkage audit only, so the cross-source findings apply to the archive.",
        11.5,
        7,
    )
    r.y -= 6
    r.line(r.y)
    top = r.y - 28
    r.contents(
        "Table of contents",
        [("Abstract", 2)] + [(f"{i}.  {s}", i + 2) for i, s in enumerate(SECTIONS, 1)],
        LEFT,
        top,
        WIDTH,
    )
    lower = top - 237
    r.contents(
        "List of tables",
        [(f"{i}.  {x}", p) for i, (x, p) in enumerate(TABLES, 1)],
        LEFT,
        lower,
        238,
    )
    r.contents(
        "List of figures",
        [(f"{i}.  {x}", p) for i, (x, p) in enumerate(FIGURES, 1)],
        319,
        lower,
        238,
    )
    r.y = lower - 190

    def section(i):
        r.start(f"{i}. {SECTIONS[i - 1]}")

    section(1)
    r.para(
        "A headline may describe a policy defeat in restrained language. A comment about the same "
        "policy may express frustration, quote another speaker or use sarcasm. A lexicon can respond "
        "to those differences even when the writers hold similar views. This study asks how the "
        "model responds to the wording, length and preparation of each text."
    )
    r.h("What the archive can answer")
    r.para(
        "The Spring 2025 Data Wrangling and Husbandry project by Group 21 searched for “Trump tariffs” "
        "using Google News and Reddit. Two saved output streams contain numbered headlines and "
        "comments [1]. The historical observation windows, submission identifiers and sampling "
        "probabilities are unknown. The semester identifies the course only."
    )
    r.para(
        "The individual extension reconstructs multiline records offline, tests source integrity, "
        "reruns VADER, evaluates paired changes and measures uncertainty. It also examines a dated "
        "news pilot, a broadcast example and two later news events. Table 1 covers the original four cohorts. Table 9 accounts for the late-year headlines."
    )
    r.table(
        1,
        [["Source", "Received", "Blank", "Extra copies", "Markers", "Filtered n"]]
        + [
            [nm, a.received, a.blanks, a.exact_extras, a.placeholders, a.filtered_n]
            for nm, a in zip(NAMES, read("audit").itertuples())
        ],
        [123, 73, 59, 90, 75, 82],
    )
    r.para(
        "“Extra copies” counts repeated minimal texts after the first occurrence. “Markers” counts "
        "deleted or removed entries. One of the two repeated Reddit rows is itself a marker. "
        "These categories overlap. All 100 records per historical source remain in the primary analysis."
    )
    r.h("How much does selection change the result?")
    r.para(
        "Removing exact repeats leaves 98 Reddit rows. Excluding all three markers and the remaining "
        "substantive repeat leaves 96. A separate title check ignores publisher suffixes and case "
        "when matching, identifying one repeated headline among the 100 distinct saved strings. "
        "The filtered sensitivity analysis retains 99 headlines."
    )
    r.para(
        "On those filtered records, 77.1% of comments and 49.5% of headlines receive a nonneutral "
        "label, a gap of 27.6 percentage points. The primary gap is 26 points. Duplicate handling "
        "alone does not explain the difference in these samples."
    )

    section(2)
    r.h("Two scoring passes per record")
    r.para(
        "The first pass collapses whitespace and removes lowercase named HTML entities. It preserves "
        "archived outlet suffixes. Section 9 removes the new feed suffixes. The second pass removes HTTP links and "
        "punctuation, lowercases the remaining text and normalizes spacing. It retains stopwords. "
        "Each difference is the stripped score minus the minimal score on the same row."
    )
    r.para(
        "VADER combines a sentiment lexicon with rules for cues such as emphasis and negation [2]. "
        "The compound score ranges from -1 to +1. This analysis uses vaderSentiment 3.3.2 and "
        "the evidence pack rule [3]. Values at or below -0.05 are negative, values at or above "
        "+0.05 are positive and the interior is neutral."
    )
    r.para(
        "The November proposal uses strict inequalities at both endpoints [4]. Automated tests "
        "cover each convention and values immediately inside and outside the thresholds. No score "
        "in either pass hit either endpoint, so the observed counts are identical under both rules."
    )
    r.h("An exploratory historical comparison")
    r.para(
        "The two archive samples are unpaired. Within each source, 10,000 bootstrap draws resample "
        "100 records with replacement using seed 20260220. Each draw subtracts the news statistic "
        "from the Reddit statistic. The central 95% of draws gives a sensitivity range under the "
        "assumption that rows within each source are independent."
    )
    rows = [
        ["Reddit minus news", "Difference", "2.5th percentile", "97.5th percentile"]
    ]
    for name, a in zip(
        ["Mean compound", "Negative share (pp)", "Nonneutral share (pp)"],
        differences.loc[["mean_compound", "negative_pct", "nonneutral_pct"]]
        .reset_index()
        .itertuples(),
        strict=True,
    ):
        rows.append(
            [
                name,
                *[
                    f"{v:+.4f}" if a.metric == "mean_compound" else f"{v:+.1f}"
                    for v in (a.reddit_minus_news, a.p025, a.p975)
                ],
            ]
        )
    r.table(2, rows, [165, 91, 121, 125])
    r.para(
        "Shares use percentage points (pp). The mean difference and negative-share intervals "
        "include zero. The nonneutral gap remains positive in the central range of resamples."
    )
    r.para(
        "Repeated stories and comments within threads can be dependent. Missing thread identifiers "
        "prevent a cluster bootstrap and may make these ranges too narrow. The intervals cannot "
        "correct selection bias. No pilot record contributes to this comparison."
    )

    r.h("Does the gap persist at comparable lengths?")
    r.para(
        "The archives share 14 exact word counts, covering 83 headlines and 36 comments. "
        "I weighted each length by the smaller of its two counts and used those weights for both "
        f"sources. Nonneutral shares were {balance.news_pct.iloc[0]:.2f}% for news and "
        f"{balance.reddit_pct.iloc[0]:.2f}% for Reddit. The gap was {balance.gap_pp.iloc[0]:.2f} points "
        "versus 26 overall. Sparse overlap and different topics limit this sensitivity check.",
        11.1,
        5,
    )

    section(3)
    r.para(
        "Archived comments received both more positive labels and more negative labels than "
        "headlines. Their compound scores also varied more widely. The sample standard deviations "
        "were 0.501 for comments and 0.259 for headlines."
    )
    r.table(
        3,
        [["Source", "n", "Negative", "Neutral", "Positive", "Mean", "Median"]]
        + [
            [
                name,
                a.n,
                a.negative,
                a.neutral,
                a.positive,
                f"{a.mean:+.4f}",
                f"{a.median:.4f}",
            ]
            for name, a in zip(NAMES, dist.itertuples())
        ],
        [112, 39, 74, 66, 67, 72, 72],
        height=18,
    )
    r.fig(1, "labels", 155)
    r.fig(2, "scores", 156)
    r.para(
        "Each step is the fraction of that source at or below the horizontal value. The shaded band "
        "marks the neutral region. Large jumps near zero show why mean scores alone hide much "
        "of the historical difference. The two pilots have separate denominators and no matched control.",
        10.8,
    )

    section(4)
    r.para(
        "Removing punctuation, capitalization and links changed 21 of 100 historical comment "
        "scores. Six crossed a classification boundary. Only one historical headline score changed, "
        "and it moved from neutral to negative. Score changes and class changes answer different questions."
    )
    r.table(
        4,
        [["Source", "n", "Changed", "Mean change", "Mean |change|", "Flips"]]
        + [
            [
                name,
                a.n,
                a.changed,
                f"{a.mean_delta:+.4f}",
                f"{a.mean_abs_delta:.4f}",
                a.flips,
            ]
            for name, a in zip(NAMES, paired.itertuples())
        ],
        [121, 40, 74, 98, 110, 59],
    )
    r.fig(3, "changes", 225)
    r.para(
        "Each dot represents a nonzero change. Overlapping dots can conceal repeated values. "
        "Counts in Table 4 include all paired observations, including unchanged scores.",
        10.8,
    )
    r.h("What the net counts conceal")
    r.para(
        "Three comments changed from positive to negative and one changed from negative to "
        "positive. Two more moved to neutral, one from each direction. The net negative count "
        "rose by just one, from 36 to 37. Four direct reversals would be invisible in a comparison "
        "of net totals alone."
    )
    r.para(
        "No pilot label changed. Two PBS scores shifted slightly. This bundled transformation "
        "does not separate the effects of token boundaries, punctuation, case and URLs."
    )

    section(5)
    r.para(
        "Historical comments had a median of 20.5 whitespace tokens and a maximum of 209. "
        "Headlines had a median of 16 and a maximum of 28. The long upper tail matters when "
        "interpreting average length and signed correlation."
    )
    r.table(
        5,
        [
            [
                "Source",
                "Min",
                "Q1",
                "Median",
                "Q3",
                "Max",
                "Signed r",
                "Rank r",
                "Abs. rank r",
            ]
        ]
        + [
            [
                nm,
                a.minimum,
                f"{a.q1:g}",
                f"{a.median:g}",
                f"{a.q3:g}",
                a.maximum,
                f"{a.pearson:.3f}",
                f"{a.spearman:.3f}",
                f"{a.spearman_absolute:.3f}",
            ]
            for nm, a in zip(NAMES, read("length").itertuples())
        ],
        [100, 33, 34, 52, 43, 35, 65, 60, 80],
        height=18,
    )
    r.para(
        "Signed r is Pearson correlation with the compound score. The final two columns use "
        "Spearman correlation with signed and absolute scores, respectively, with average ranks for ties.",
        10.6,
    )
    r.fig(4, "lengths", 146)
    r.fig(5, "length_score", 146)
    r.para(
        "The length association is stronger for magnitude than direction in both archived samples. "
        "A longer record offers more opportunities for sentiment-bearing words. Genre and topic "
        "may also contribute. The five- and seven-record correlations are descriptive only.",
        10.9,
    )

    section(6)
    r.h("Seven publisher headlines")
    r.para(
        "The news pilot covers the February 20, 2026 Supreme Court tariff ruling and immediate "
        "policy responses through February 23. Four publishers contributed seven distinct headline "
        "and URL pairs [H1-H7]. The dates below are publication dates. The evidence pack does "
        "not specify the original retrieval date or exact search query."
    )
    r.table(
        6,
        [["ID", "February 2026", "Publisher", "Words", "Score", "Label"]]
        + [
            [
                a.record_id,
                a.date[-2:],
                a.outlet,
                a.words,
                f"{a.score:+.4f}",
                a.label.title(),
            ]
            for a in pilots.iloc[:7].itertuples()
        ],
        [40, 100, 136, 61, 72, 93],
        left=(0, 2, 5),
        height=18,
    )
    r.para(
        "Four headlines scored positive, one neutral and two negative. In H5, language about limited "
        "relief still received a strongly positive score. A model label cannot establish the outlet’s "
        "position on tariffs or whether the decision helped those affected."
    )
    r.h("Five consecutive broadcast turns")
    r.para(
        "The February 20 PBS News Hour transcript [5] supplies an analyst’s first response through "
        "her answer on refunds. Speaker tags and caption hash marks were removed before whitespace "
        "normalization. The resulting word counts and scores match all five evidence records."
    )
    r.table(
        7,
        [["ID", "Speaker role", "Words", "Score", "Stripped", "Label"]]
        + [
            [
                a.record_id,
                a.role.title(),
                a.words,
                f"{a.score:+.4f}",
                f"{a.clean_score:+.4f}",
                a.label.title(),
            ]
            for a in pilots.iloc[7:].itertuples()
        ],
        [40, 134, 66, 78, 88, 96],
        left=(0, 1, 5),
        height=18,
    )
    r.para(
        "Both analyst turns scored positive. The host’s two turns and the quoted speaker’s turn "
        "scored negative. These five remarks belong to one conversation. They provide no measure "
        "of viewer reaction. No YouTube comments were collected or scored."
    )

    section(7)
    r.para(
        "The archive search targeted tariffs, so high rates of the search term are unsurprising. "
        "For example, tariff or tariffs occurred 103 times in 1,531 alphabetic headline tokens "
        "and 45 times in 3,418 comment tokens. That is 67.3 versus 13.2 occurrences per 1,000."
    )
    r.fig(6, "terms", 210)
    r.h("Counting rules")
    r.para(
        "The chart uses eight policy terms selected for interpretation. It counts each occurrence, "
        "including repetitions, after removing HTTP links and extracting lowercase alphabetic runs. "
        "Singular and plural forms are combined. The denominator includes all alphabetic tokens "
        "in that source. Word lengths in Section 5 instead follow the draft’s whitespace rule."
    )
    r.para(
        "Historical headlines include publisher suffixes. Some mentions can come from outlet names. "
        "The high rate of “court” in seven February headlines reflects event selection. Each occurrence "
        "adds 12.5 per 1,000 in that 80-token sample, so the apparent precision is limited."
    )
    r.h("What these measures can establish")
    r.para(
        "A word count shows topic vocabulary. A VADER score summarizes lexical tone. Neither "
        "identifies a writer’s stance toward a particular policy. Quoted criticism, irony, negation "
        "and legal language can all separate sentence tone from the writer’s view."
    )
    r.para(
        "The original word clouds and unsupervised clusters are omitted. A common denominator "
        "makes the term chart interpretable across records, while the score distributions show "
        "sentiment directly without giving a topic cluster a sentiment label."
    )

    section(8)
    r.h("Blind review of 20 historical records")
    r.para(
        "One reviewer labeled ten headlines and ten Reddit comments individually in shuffled order, "
        "without seeing VADER predictions. Sampling without replacement used seed 597. All 20 IDs, "
        "sources and texts matched the original worksheet. The evaluation compares each human label "
        "with the minimal-processing classification of the same record."
    )
    r.para(
        f"Exact agreement was {int(overall.matches)} of {int(overall.n)} ({overall.agreement:.0%}). "
        "The model matched 3 of 10 headlines and 3 of 10 comments. The matrix counts the same "
        "20 judgments once each. Rows are human labels and columns are model labels."
    )
    body = [
        [name.title(), *row.tolist(), int(row.sum())] for name, row in counts.iterrows()
    ]
    r.table(
        8,
        [
            [
                "Human label",
                "VADER negative",
                "VADER neutral",
                "VADER positive",
                "Total",
            ],
            *body,
            ["Total", *counts.sum().tolist(), int(counts.values.sum())],
        ],
        [108, 108, 105, 109, 72],
        height=20,
    )
    r.para(
        "The diagonal contains two negative, one neutral and three positive matches. Five of the "
        "eight human-negative records received neutral model labels. All five were headlines. "
        "Four judgments crossed directly between positive and negative."
    )
    r.para(
        f"Independent assignments with the same class proportions would agree {overall.expected_agreement:.0%} "
        f"of the time. Cohen’s kappa was {overall.kappa:.3f}, close to zero. With one reviewer and "
        "ten records per source, a single match changes a source’s rate by ten percentage points. "
        "These judgments cannot establish population accuracy or distinguish model errors from "
        "differences in how tone was interpreted."
    )
    r.h("How well did each label perform?")
    r.para(
        "The reviewer assigned eight negative, four neutral and eight positive labels. VADER "
        "recovered 2/8 negative, 1/4 neutral and 3/8 positive judgments. Their mean recall was "
        "29.2%. The reviewer evaluated only archived material. These 20 observations were never "
        "used to tune a threshold or to label later records."
    )
    r.h("Interpretation of the archive")
    r.para(
        "VADER more often assigned nonneutral labels to archived comments, even after removing "
        "repeated or unavailable text. Low agreement with the reviewer limits any inference that "
        "the underlying comments actually expressed stronger sentiment than the headlines."
    )

    section(9)
    r.para(
        "The Google News search for “US tariffs” returned its limit of 100 stories from 50 publishers "
        "over a rolling 30 days. The run started December 19, 2026 at 02:29 UTC (December 18 in New "
        "Jersey). Feed dates span November 19 to December 18. All 100 URLs were distinct. The two "
        "saved formats agreed and no headline was blank."
    )
    r.h("How the two samples were selected")
    r.para(
        "I chose two windows after reviewing the available dates and topics, before computing scores. "
        "For November 25-26, a title had to mention tariffs and a partner, country group or capacity "
        "term. For December 14-15 it had to name Vietnam and mention tariffs or a trade deal. The "
        "data dictionary lists every search term. Of 58 in-window stories, 15 failed the title screen."
    )
    r.para(
        "I removed the recorded outlet suffix, kept the earliest copy of each normalized title and "
        "scored each remaining title once. Scores below -0.05 and above +0.05 define the outer "
        "classes. The endpoints are neutral. Neither endpoint appeared in either pass."
    )
    r.table(
        9,
        [
            [
                "Event",
                "In dates",
                "Outlets",
                "Unique n",
                "Negative",
                "Neutral",
                "Positive",
            ]
        ]
        + [
            [name, a.in_window, a.publishers, a.n, a.negative, a.neutral, a.positive]
            for name, a in zip(["Nov. proposal", "Dec. deal"], recent.itertuples())
        ],
        [108, 65, 61, 70, 69, 63, 66],
        height=19,
    )
    r.fig(7, "events", 174)
    r.para(
        "Bars show counts within each event. The shaded region marks the neutral interval. "
        "Restoring the repeated November title raises the negative share from 10/34 (29.4%) to "
        "11/35 (31.4%). Stripping surface cues changed two November scores and moved one neutral "
        "label to negative. No December score changed.",
        11.1,
    )
    r.para(
        "Median lengths were 11 and 12.5 words. Spearman correlations of length with signed "
        "score were +0.32 and -0.07, respectively. A single December headline moves its class "
        "share by 12.5 points. Shared reporting and selection by topic limit interpretation. "
        "These samples cannot establish a shift in opinion.",
        11.1,
    )

    section(10)
    r.para(
        "I checked whether the supplied metadata could link specific news stories to discussions. "
        "The collection used “US tariffs OR Trump tariffs”, newest first, with a rolling month filter, "
        "up to 25 posts per community and the first 20 available comments per post. The saved files "
        "contain 726 rows under 46 posts. I used identifiers, titles, links and timestamps for "
        "linkage. Section 11 checks a separate local VADER export."
    )
    r.h("From a title match to a candidate event")
    r.para(
        "After removing the feed’s outlet suffix, I normalized Unicode, HTML entities, case and "
        "spacing. Seven titles matched 11 submissions with nine distinct outbound URLs. The "
        "screen accepts the same or following UTC date, then checks publisher domain and timestamp "
        "order. This retrospective rule tests proximity, not article identity."
    )
    r.table(
        10,
        [["Metadata check", "Threads", "Titles", "November event", "December event"]]
        + [
            [name, a.threads, a.titles, a.proposal, a.vietnam]
            for name, a in zip(
                [
                    "Outlet and time agree",
                    "Feed time follows post",
                    "Different outlet",
                    "Outside date rule",
                ],
                links.itertuples(),
            )
        ],
        [164, 65, 58, 109, 106],
        height=20,
    )
    r.para(
        "Three posts align with two November headlines at AP and "
        + link(
            "https://time.com/article/2026/11/26/china-brazil-eu-push-back-against-trump-tariffs/",
            "TIME",
        )
        + ". One BBC post precedes the recorded feed time by about six hours. Feed times can be "
        "coarse, so I flag that order. Two Canada posts followed their story by six and eight "
        "calendar days. A third late post concerned U.S. politics. All three are outside the screen."
    )
    r.para(
        "Four timely posts linked to AP coverage under headlines published by "
        + link(
            "https://www.mprnews.org/story/2026/11/26/china-and-other-us-trading-partners-hit-back-at-trumps-new-tariff-plans",
            "MPR News",
        )
        + " and "
        + link(
            "https://abcnews.com/Business/wireStory/us-vietnam-sign-trade-deal-includes-boeing-planes-138918765",
            "ABC News",
        )
        + ". Both outlets credit AP. This supports a shared event, but the feed links and outbound "
        "URLs differ. A matching title cannot establish that every reply addresses that event."
    )
    r.h("Which observations enter the analysis?")
    r.para(
        "The 2026 export came from the developer API. The project had developer access only. "
        "Under proposal section 4.1 [4] and the "
        + link(
            "https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data",
            "Reddit research access rules",
        )
        + ", I excluded the new reply scores from the sentiment comparison. Table 11 reports "
        "only processing counts. The historical comments and broadcast turns remain separate."
    )
    r.h("How a matched comparison would work")
    r.para(
        "For each event, verify the relevance of replies to the parent story. Compare the mean "
        "score of eligible replies under each story with its headline score, then give each "
        "story equal weight. Resampling whole stories keeps related threads and replies together. "
        "The three November stories offer little replication and December has only one."
    )

    section(11)
    r.para(
        "A separate local VADER 3.3.2 run covered seven of the 11 title-matched threads. It "
        "excluded the three late posts and the one with an ambiguous feed time. The audit tracks "
        "how many rows survived each check. The date screen uses the time of each reply."
    )
    r.h("Which rows reached the scoring step?")
    r.para(
        "The seven selected threads contained 125 records. Five had removal or deletion markers. "
        "Two carried automated-message disclosures. No other record became empty during cleaning. "
        "The export contained 118 unique local row keys with no repeated normalized text flagged "
        "within a thread. The automation rule cannot detect every automated account."
    )
    names = ["Nov. direct", "Nov. syndicated", "Dec. syndicated"]
    cols = ["stories", "threads", "received", "scored", "in_window", "outside_window"]
    r.table(
        11,
        [["Link group", "Stories", "Threads", "Input", "Scored", "In dates", "Later"]]
        + [[name, *row] for name, row in zip(names, flow[cols].values.tolist())]
        + [["Total", *flow[cols].sum().tolist()]],
        [125, 60, 72, 54, 63, 68, 60],
        height=21,
    )
    r.para(
        "Direct means the title, publisher domain and timing agreed. Syndicated means the headline "
        "appeared at a different outlet carrying the same wire story. The date test applies to each "
        "reply, even when its parent post passed the earlier timing screen."
    )
    r.h("Why the denominator matters")
    r.para(
        "Six replies followed the November 25-26 window and three followed December 14-15, "
        "leaving 109 in-window rows. The 54 November rows trace to three stories. All 55 December "
        "rows trace to a single story shared in three threads. Treating 55 replies as 55 independent "
        "news events would overstate precision. There is no estimate of between-story variation "
        "for December."
    )
    r.h("Checks and limits")
    r.para(
        "I compared the four CSV and Parquet pairs, checked score ranges and both label passes, "
        "and recomputed changes, flip flags and all five event and ten thread summary rows. "
        "The checks reconciled. They establish internal consistency only. They cannot recover "
        "the wording from the scores, verify each reply’s relevance or determine human agreement."
    )
    r.para(
        "Dates and publisher identity answer different questions. Requiring a direct outlet "
        "match leaves 37 November records across two titles and no December records. Accepting "
        "syndication adds 17 November and 55 December records. The choice determines whether "
        "December is represented at all."
    )

    section(12)
    r.para(
        "The 109 in-window replies came from seven threads pointing to four news stories. "
        "I counted each feed URL once, regardless of the number of replies or threads. Three "
        "stories concern the November tariff proposal and one concerns the December agreement. "
        "Figure 8 shows only publisher headlines. It contains no scores from the new replies."
    )
    r.fig(8, "headline_reference", 177)
    r.para(
        "AP News, MPR News and ABC News received zero in both passes. TIME received -0.4215 "
        "with minimal preprocessing and -0.7003 after stripping. All four labels were stable. "
        "Zero indicates that VADER found no net polarity in that wording. It does not establish "
        "impartiality or the economic effect of the policy."
    )
    r.h("How do these headlines compare with the other coverage?")
    r.para(
        "The table separates the four linked titles from the other eligible news in the two "
        "date windows. Each title contributes once. A remaining headline had no link among "
        "the seven selected threads. It may have been discussed elsewhere."
    )
    r.table(
        12,
        [
            [
                "Event and titles",
                "n",
                "Negative",
                "Neutral",
                "Positive",
                "Mean",
                "Stripped",
            ]
        ]
        + [
            [
                label,
                a.n,
                a.negative,
                a.neutral,
                a.positive,
                f"{a.mean:+.4f}",
                f"{a.clean_mean:+.4f}",
            ]
            for label, a in zip(
                ["Nov. linked", "Nov. remaining", "Dec. linked", "Dec. remaining"],
                comparison.itertuples(),
                strict=True,
            )
        ],
        [118, 35, 70, 65, 65, 72, 77],
        height=19,
    )
    r.para(
        "Mean and stripped columns give mean compound scores. One negative story drives the "
        "November linked mean. December has a single linked headline. This descriptive check "
        "cannot establish an association between tone and selection into discussion, or measure "
        "how readers reacted to the stories.",
        11.2,
    )

    section(13)
    r.h("How much does restricting the sample change the gap?")
    r.para(
        "Restricting both archives to word counts observed in each source excludes 17 headlines "
        "and 64 comments. This changes the records under study. The final row changes only the "
        "weights, holding the surviving records fixed. All rows use minimal preprocessing."
    )
    rows = [["Sample", "News n", "Reddit n", "News %", "Reddit %", "Gap (pp)"]]
    for key, name in [
        ("all", "All lengths"),
        ("shared", "Shared lengths"),
        ("balanced", "Common weights"),
    ]:
        group = original[original.lengths.eq(key)].set_index("cohort")
        rows.append(
            [
                name,
                int(group.loc["history_news", "n"]),
                int(group.loc["history_reddit", "n"]),
                f"{rates.loc[key, 'history_news']:.2f}",
                f"{rates.loc[key, 'history_reddit']:.2f}",
                f"{gaps[key]:+.2f}",
            ]
        )
    r.table(13, rows, [141, 67, 73, 70, 76, 75], height=19)
    r.para(
        "Percentages count positive and negative labels together. Selecting shared lengths reduced "
        "the gap by 7.16 points. Common weights added 2.11 points back. That reversal matters "
        "because most comments fall outside the overlap. The data cannot isolate a causal effect of length."
    )
    r.h("Do outlets with more headlines drive the event means?")
    r.para(
        "The headline mean weights each unique title equally. The outlet mean first averages scores "
        "within each publisher and then weights publishers equally. Both use the same headlines. "
        "The last two columns give the central 95% range of the headline mean under publisher resampling."
    )
    rows = [["Event", "Titles", "Outlets", "By title", "By outlet", "2.5%", "97.5%"]]
    for name, row in zip(
        ["Nov. proposal", "Dec. deal"], by_outlet.itertuples(), strict=True
    ):
        rows.append(
            [
                name,
                row.n,
                row.outlets,
                *[
                    f"{v:+.4f}"
                    for v in (row.mean, row.equal_outlets, row.p025, row.p975)
                ],
            ]
        )
    r.table(14, rows, [105, 52, 60, 71, 76, 69, 69], height=19)
    r.para(
        "For each event, I sampled the observed number of publishers with replacement 10,000 times "
        "(seed 20260220), keeping all titles from each sampled outlet. The November range stayed "
        "below zero. The December range crossed zero. Seven outlets and shared wire copy limit the "
        "December estimate. The ranges describe these samples and cannot correct for selection."
    )
    r.h("A check on influential publishers")
    r.para(
        "Omitting one publisher at a time gave November means from "
        f"{by_outlet.omit_min.iloc[0]:+.4f} to {by_outlet.omit_max.iloc[0]:+.4f}. "
        f"December means ranged from {by_outlet.omit_min.iloc[1]:+.4f} to {by_outlet.omit_max.iloc[1]:+.4f}. "
        "No single omission reversed either sign. The two events concern different policies, so "
        "these estimates do not measure a trend."
    )

    section(14)
    r.para(
        "Positive labels explain most of the gap in nonneutral classifications. VADER assigned them to "
        "39 comments and 18 headlines. This difference accounts for 21 points of "
        "the 26-point gap. Negative labels contributed the remaining five points."
    )
    r.fig(9, "archive_gaps", 148)
    r.para(
        "The negative-share range includes zero. The positive-share range runs from 9 to 33 "
        "points under independent row resampling. The original data lack thread and story "
        "identifiers, so the range may understate uncertainty. The two component ranges cannot "
        "be added to obtain the range for the combined gap.",
        11.1,
    )
    r.fig(10, "blind_review", 143)
    r.para(
        "The two sources each had three matches out of ten, but their errors differed. Five "
        "headlines the reviewer considered negative received neutral labels. VADER labeled "
        "nine of ten reviewed comments as positive or negative. Each source panel uses "
        "ten observations. The combined matrix uses the same judgments.",
        11.1,
    )
    r.h("Conclusion")
    r.para(
        "The archive supports a difference in how VADER labels the two forms of writing. "
        "Low agreement limits claims about perceived tone. The new headline scores are "
        "descriptive. The 2026 links establish shared coverage. They cannot tell us whether the replies "
        "were more negative than the corresponding headlines.",
        11.1,
    )

    section(15)
    r.h("Bibliography and study records")
    r.para(
        "[1] Group 21. Data Wrangling and Husbandry, Spring 2025, Rutgers University. "
        "Saved notebook outputs, cells 4 and 5 for numbered records and cell 10 for the original "
        "summary (zero-based). Only saved outputs were read. The group notebook was never run."
    )
    r.para(
        "The archived negative, neutral and positive counts were 31, 52 and 17 for headlines "
        "and 38, 25 and 37 for comments. The original used NLTK. Differences from the current "
        "rerun cannot be attributed to a single implementation or cleaning choice."
    )
    r.para(
        "[2] Hutto, C. J., and Gilbert, E. (2014). "
        + link(
            "https://ojs.aaai.org/index.php/ICWSM/article/view/14550",
            "VADER: A Parsimonious Rule-Based Model for Sentiment Analysis of Social Media Text",
        )
        + ". Proceedings of the International AAAI Conference on Web and Social Media, 8(1), 216-225."
    )
    r.para(
        "[3] Individual capstone evidence pack and broadcast review draft, December 2026. "
        "Headline data, scored CSV and Parquet, audit summaries, broadcast method and five "
        "turn-level records. Private research materials."
    )
    r.para(
        "[4] Individual project approval, signed December 2, 2026, and November 2026 MSDS "
        "proposal, sections 3-7. Rutgers final project instructions and Appendix A cover example."
    )
    r.para(
        "[5] PBS News Hour, February 20, 2026. "
        + link(
            pilots.url.iloc[-1], "Why the Supreme Court ruled against Trump’s tariffs"
        )
        + ". Publisher transcript rechecked December 18, 2026. Capture lines 189-221 include a "
        "visibly shortened word in the fourth turn. The captured wording was preserved."
    )
    r.h("Publisher records")
    r.para(
        "Links identify the supplied publication pages. The source register records dates, outlets "
        "and URLs for each headline. The descriptions below summarize the subject of each record.",
        11,
    )
    summaries = [
        "Supreme Court tariff decision",
        "Replacement tariff and investigations",
        "Limits on executive authority",
        "Economic implications of the ruling",
        "Republican responses",
        "Increase in the announced rate",
        "Changes to customs collection",
    ]
    for a, topic in zip(pilots.iloc[:7].itertuples(), summaries):
        r.para(
            f"[{a.record_id}] {a.outlet}, February {int(a.date[-2:])}, 2026. "
            + link(a.url, topic)
            + ".",
            10.8,
            5,
        )
    r.h("Reproduction materials")
    r.para(
        "The companion notebook reproduces the tables from numerical measurements. The offline "
        "comparison lets readers vary cleaning, exclusions and length weights independently. "
        "The data dictionary describes the private inputs, observation windows and sampling limits.",
        10.9,
        5,
    )
    r.save()
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author", help="Render a local-only named copy")
    render(parser.parse_args().author)
