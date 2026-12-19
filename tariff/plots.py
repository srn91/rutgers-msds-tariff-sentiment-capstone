"""Draw the same figures from private re-scoring or the text-free snapshot."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

from .core import LABELS, NAMES, classify

INK = "#1E3049"
TEAL = "#097873"
RED = "#AC4335"
GRAY = "#526482"
COLORS = [RED, GRAY, TEAL]
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#B5C1CA",
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "axes.axisbelow": True,
    }
)


def finish(fig, path):
    fig.savefig(
        path,
        dpi=170,
        bbox_inches="tight",
        pad_inches=0.15,
        facecolor="white",
        metadata={"Software": "Rutgers MSDS analysis"},
    )
    plt.close(fig)


def render(data, tables, out):
    out.mkdir(exist_ok=True, parents=True)
    d = data
    cohorts = [d[d.cohort == k] for k in NAMES]
    names = [f"{label}  (n={len(g)})" for label, g in zip(NAMES.values(), cohorts)]
    dist = tables["distributions"].query("variant == 'primary'").set_index("cohort")
    fig, ax = plt.subplots(figsize=(9.5, 3.3))
    left = np.zeros(4)
    y = np.array([3.3, 2.3, 1, 0])
    for label, color in zip(LABELS, COLORS):
        p = dist.loc[list(NAMES), label + "_pct"].to_numpy()
        ax.barh(y, p, height=0.66, left=left, color=color, label=label.title())
        for h, x, v in zip(y, left, p):
            if v:
                ax.text(
                    x + v / 2,
                    h,
                    f"{v:.1f}%",
                    color="white",
                    ha="center",
                    va="center",
                    weight="bold",
                    fontsize=10,
                )
        left += p
    ax.set(
        yticks=y,
        yticklabels=names,
        xlim=(0, 100),
        xlabel="Share of records within each source",
    )
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1), frameon=False)
    ax.axhline(1.65, lw=0.8, color="#B5C1CA")
    finish(fig, out / "labels.png")

    for col, filename, xlabel in [
        ("score", "scores", "VADER compound score"),
        ("words", "lengths", "Words per record (log scale)"),
    ]:
        fig, axes = plt.subplots(
            1, 2, figsize=(10, 3.7), sharey=True, layout="constrained"
        )
        for j, ax in enumerate(axes):
            for k in (2 * j, 2 * j + 1):
                a = np.sort(cohorts[k][col])
                lo, hi = (-1, 1) if col == "score" else (1, 300)
                ax.step(
                    [lo, *a, hi],
                    [0, *np.arange(1, len(a) + 1) / len(a), 1],
                    where="post",
                    label=names[k],
                    color=[INK, TEAL][k % 2],
                    linewidth=2,
                    linestyle=["-", "--"][k % 2],
                )
            ax.set(xlim=(lo, hi), ylim=(-0.015, 1.03), xlabel=xlabel)
            if col == "words":
                ax.set_xscale("log")
                ax.set_xticks(
                    [1, 3, 10, 30, 100, 300], ["1", "3", "10", "30", "100", "300"]
                )
            else:
                ax.axvspan(-0.05, 0.05, color="#DBE2EA", alpha=0.65, zorder=0)
            ax.yaxis.set_major_formatter(PercentFormatter(1))
            ax.grid(axis="y", color="#DFE6EB")
            ax.legend(
                fontsize=9, loc="upper left", frameon=False, bbox_to_anchor=(0, 1.27)
            )
        axes[0].set_ylabel("Share at or below value")
        finish(fig, out / f"{filename}.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True, layout="constrained")
    for j, ax in enumerate(axes):
        for k in (2 * j, 2 * j + 1):
            g = cohorts[k]
            ax.scatter(
                g.words,
                g.score,
                alpha=0.67,
                s=28 if j == 0 else 46,
                color=[INK, TEAL][k % 2],
                marker=["o", "^"][k % 2],
                label=names[k],
                linewidth=0,
            )
        ax.set(
            xscale="log",
            xlim=(1, 300),
            ylim=(-1.04, 1.04),
            xlabel="Words per record (log scale)",
        )
        ax.set_xticks([1, 3, 10, 30, 100, 300], ["1", "3", "10", "30", "100", "300"])
        ax.axhline(0, color=GRAY, lw=0.7)
        ax.grid(axis="y", color="#DFE6EB")
        ax.legend(fontsize=9, loc="upper left", frameon=False, bbox_to_anchor=(0, 1.27))
    axes[0].set_ylabel("VADER compound score")
    finish(fig, out / "length_score.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    freq = tables["terms"]
    for j, ax in enumerate(axes):
        for k in (2 * j, 2 * j + 1):
            g = freq[freq.cohort == list(NAMES)[k]]
            ax.barh(
                np.arange(len(g)) + (0.18 if k % 2 == 0 else -0.18),
                g.per_1000,
                height=0.33,
                label=names[k],
                color=[INK, TEAL][k % 2],
            )
        ax.set(
            yticks=np.arange(len(g)),
            yticklabels=g.term,
            xlim=(0, max(85, freq.per_1000.max() * 1.08)),
            xlabel="Occurrences per 1,000 tokens",
        )
        ax.grid(axis="x", color="#DFE6EB")
        ax.legend(fontsize=9, frameon=False, loc="lower left", bbox_to_anchor=(0, 1))
    finish(fig, out / "terms.png")

    fig, axes = plt.subplots(
        2, 2, figsize=(9.8, 4.8), sharex=True, layout="constrained"
    )
    for ax, g, name in zip(axes.flat, cohorts, names):
        delta = g.clean_score - g.score
        flipped = g.clean_score.map(classify) != g.score.map(classify)
        ax.axvline(0, color="#9AA7B1", lw=0.8)
        for row, mask, color in [(1, ~flipped, TEAL), (0, flipped, RED)]:
            changed = delta[mask & delta.ne(0)]
            ax.scatter(
                changed, np.full(len(changed), row), color=color, s=28, alpha=0.80
            )
        ax.set(
            yticks=[0, 1],
            yticklabels=["Flipped", "Same label"],
            ylim=(-0.6, 1.6),
            xlim=(-1, 1),
            xticks=[-1, -0.5, 0, 0.5, 1],
        )
        suffix = "flip" if flipped.sum() == 1 else "flips"
        ax.set_title(
            f"{name}    {int(flipped.sum())} {suffix}", fontsize=10, loc="left"
        )
        ax.grid(axis="x", color="#DFE6EB")
        ax.text(
            0.98,
            0.42,
            f"{int(delta.eq(0).sum())} unchanged scores",
            transform=ax.transAxes,
            fontsize=8,
            ha="right",
            color=GRAY,
        )
    fig.supxlabel("Change in compound score (stripped minus minimal)", fontsize=11)
    finish(fig, out / "changes.png")


def render_events(tables, out):
    """Show individual scores and class counts without mixing the two news windows."""
    from .events import NAMES as event_names

    fig, axes = plt.subplots(
        2,
        2,
        figsize=(10, 3.9),
        width_ratios=[1.1, 1.7],
        gridspec_kw={"hspace": 0.8, "wspace": 0.22},
    )
    summary = tables["event_summary"].query("variant=='unique'").set_index("event")
    scores = tables["event_scores"]
    for idx, (key, title) in enumerate(event_names.items()):
        row = summary.loc[key]
        a, b = axes[idx]
        a.set_title(f"{title}  (n={int(row.n)})", loc="left", fontsize=11, pad=7)
        a.set(xlim=(0, 100), ylim=(-0.65, 0.65))
        a.axis("off")
        start = 0
        for label, color in zip(LABELS, COLORS):
            size = row[label + "_pct"]
            a.barh(0, size, left=start, height=0.82, color=color)
            a.text(
                start + size / 2,
                0,
                str(int(row[label])),
                ha="center",
                va="center",
                color="white",
                weight="bold",
                fontsize=10,
            )
            start += size
        sample = scores.loc[(scores.event == key) & (~scores.repeat), "score"]
        b.axvspan(-0.05, 0.05, color="#E6EBF0")
        b.axvline(0, lw=0.7, color="#9AABBF")
        for value, count in sample.value_counts().items():
            color = COLORS[LABELS.index(classify(value, strict=True))]
            b.scatter(
                [value],
                [0],
                s=34 * count,
                color=color,
                alpha=0.88,
                edgecolor="white",
                linewidth=0.7,
            )
            if count >= 3:
                b.text(
                    value,
                    0,
                    str(count),
                    color="white",
                    fontsize=9,
                    ha="center",
                    va="center",
                    weight="bold",
                )
        b.set(xlim=(-1, 1), ylim=(-1, 1), yticks=[], xticks=[-1, -0.5, 0, 0.5, 1])
        b.tick_params(labelsize=9)
        b.spines["left"].set_visible(False)
        b.set_title(
            f"Mean {row['mean']:+.3f}    ·    Median {row['median']:.2f}",
            fontsize=10,
            loc="left",
            pad=7,
        )
    for i, (label, color) in enumerate(zip(LABELS, COLORS)):
        axes[1, 0].text(
            i * 0.345,
            -0.42,
            label.title(),
            transform=axes[1, 0].transAxes,
            color=color,
            weight="bold",
            fontsize=10,
        )
    axes[1, 1].set_xlabel("Compound score   ·   Dot area shows frequency", fontsize=10)
    finish(fig, out / "events.png")


def render_comparisons(tables, out):
    """Use identical figures in the report, notebook and repository overview."""
    from matplotlib.patches import Rectangle

    # Point estimates and bootstrap intervals share a single percentage-point axis.
    dist = tables["distributions"].query("variant == 'primary'").set_index("cohort")
    intervals = tables["contrast"].set_index("metric")
    fig = plt.figure(figsize=(11.3, 3.95))
    ax = fig.add_axes([0.405, 0.245, 0.365, 0.47])
    ax.set(xlim=(-12, 42), ylim=(-0.5, 2.5), xticks=[-10, 0, 10, 20, 30, 40], yticks=[])
    ax.tick_params(axis="x", colors=GRAY, labelsize=10, length=0, pad=6)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(
        0.015,
        0.922,
        "Archived headlines and comments",
        color=INK,
        weight="bold",
        fontsize=17,
    )
    fig.text(
        0.015,
        0.835,
        "100 news headlines   •   100 Reddit comments   •   VADER labels",
        color=GRAY,
        fontsize=11.5,
    )
    for x, title, alignment in [
        (0.015, "Label", "left"),
        (0.237, "News", "center"),
        (0.335, "Reddit", "center"),
        (0.587, "Reddit minus news (points)", "center"),
        (0.887, "Gap and 95% range", "center"),
    ]:
        fig.text(x, 0.745, title, ha=alignment, fontsize=10.8, weight="bold", color=INK)
    ax.axhspan(1.55, 2.45, color="#EFF4F6", zorder=0)
    ax.axvline(0, color=GRAY, lw=1, ls=(0, (3, 3)), zorder=1)
    for y, (name, label, colour) in enumerate(
        [
            ("negative", "Negative", RED),
            ("positive", "Positive", TEAL),
            ("nonneutral", "Nonneutral", INK),
        ]
    ):
        row = intervals.loc[name + "_pct"]
        fy = 0.245 + (y + 0.5) * 0.47 / 3
        fig.text(
            0.015, fy, label, va="center", color=colour, weight="bold", fontsize=12
        )
        for x, cohort in [(0.237, "history_news"), (0.335, "history_reddit")]:
            v = dist.loc[cohort]
            share = 100 - v.neutral_pct if name == "nonneutral" else v[name + "_pct"]
            fig.text(
                x, fy, f"{share:.0f}%", ha="center", va="center", fontsize=12, color=INK
            )
        ax.hlines(y, row.p025, row.p975, color=colour, lw=3, zorder=2)
        ax.vlines([row.p025, row.p975], y - 0.08, y + 0.08, lw=1.8, color=colour)
        ax.scatter(
            row.reddit_minus_news, y, color=colour, edgecolor="white", s=120, zorder=3
        )
        fig.text(
            0.887,
            fy,
            f"{row.reddit_minus_news:+.0f}   [{row.p025:+.0f}, {row.p975:+.0f}]".replace(
                "-", "−"
            ),
            va="center",
            ha="center",
            fontsize=11.6,
            weight="bold",
            color=colour,
        )
    fig.text(
        0.015,
        0.055,
        "10,000 within-source bootstrap draws. Repeated stories and threads may make the ranges too narrow.",
        fontsize=10.8,
        color=GRAY,
    )
    finish(fig, out / "archive_gaps.png")

    # The news titles are counted once. No points are plotted for unapproved comment outcomes.
    sample = tables["headline_reference"].sort_values(["day", "outlet"])
    fig = plt.figure(figsize=(10.6, 4.18))
    ax = fig.add_axes([0.31, 0.22, 0.41, 0.60])
    ax.set(xlim=(-1, 1), ylim=(-0.5, 3.5), yticks=[], xticks=[-1, -0.5, 0, 0.5, 1])
    ax.tick_params(length=0, labelsize=10, colors=GRAY, pad=6)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.axvspan(-0.05, 0.05, color="#E6ECF1")
    for v in [-1, -0.5, 0.5, 1]:
        ax.axvline(v, color="#DBE3EB", linewidth=0.8)
    for x, head, al in [
        (0.012, "News outlet", "left"),
        (0.195, "Date", "left"),
        (0.515, "Headline compound", "center"),
        (0.815, "Minimal", "center"),
        (0.945, "Stripped", "center"),
    ]:
        fig.text(x, 0.885, head, weight="bold", fontsize=11.3, ha=al)
    for i, r in enumerate(sample.itertuples()):
        y = 3 - i
        fy = 0.22 + (y + 0.5) * 0.60 / 4
        fig.text(0.012, fy, r.outlet, weight="bold", fontsize=12, va="center")
        fig.text(
            0.195,
            fy,
            ("Nov " if r.panel == "proposal" else "Dec ") + r.day[-2:],
            va="center",
            fontsize=11,
        )
        ax.plot([r.score, r.clean_score], [y, y], color=GRAY, linewidth=2.5)
        ax.scatter(r.score, y, marker="o", s=115, color=INK, zorder=3)
        ax.scatter(
            r.clean_score,
            y,
            marker="D",
            s=33,
            linewidth=1.6,
            edgecolor=TEAL,
            facecolor="white",
            zorder=4,
        )
        for x, val, c in [(0.815, r.score, INK), (0.945, r.clean_score, TEAL)]:
            fig.text(
                x,
                fy,
                f"{val:.4f}".replace("-", "−"),
                ha="center",
                va="center",
                color=c,
                fontsize=11.3,
                weight="bold",
            )
    ax.axhline(0.5, color="#AABBC7", ls=(0, (3, 3)), lw=0.9)
    fig.text(
        0.012,
        0.046,
        "2026   •   One point per headline and processing rule. Overlapping symbols indicate equal scores.",
        color=GRAY,
        fontsize=10.6,
    )
    ax.scatter([], [], color=INK, s=55, label="Minimal")
    ax.scatter(
        [],
        [],
        marker="D",
        s=34,
        linewidth=1.6,
        edgecolor=TEAL,
        facecolor="white",
        label="Stripped",
    )
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.50, 1.095),
        ncol=2,
        frameon=False,
        fontsize=9.2,
        handlelength=1,
        columnspacing=1.3,
    )
    finish(fig, out / "headline_reference.png")

    # Confusion matrices use a common count scale and retain all zero cells.
    matrix = tables["confusion"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.55))
    fig.subplots_adjust(left=0.118, right=0.98, wspace=0.24, top=0.77, bottom=0.18)
    for ax, (cohort, title) in zip(
        axes,
        [
            ("history_news", "Headlines"),
            ("history_reddit", "Comments"),
            ("all_blind", "Combined"),
        ],
    ):
        values = (
            matrix.loc[matrix.cohort == cohort]
            .pivot(index="human", columns="vader", values="count")
            .loc[list(LABELS), list(LABELS)]
            .to_numpy()
        )
        ax.set_title(
            f"{title}   ·   {np.trace(values)}/{values.sum()} agree",
            fontsize=11.5,
            pad=11,
        )
        ax.set_xlim(-0.5, 2.5)
        ax.set_ylim(2.5, -0.5)
        ax.set_xticks(range(3), ["Neg", "Neutral", "Pos"], fontsize=10)
        ax.set_yticks(
            range(3),
            ["Negative", "Neutral", "Positive"] if ax is axes[0] else [""] * 3,
            fontsize=10,
        )
        ax.tick_params(length=0, pad=5)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for (i, j), count in np.ndenumerate(values):
            tile = TEAL if i == j else RED
            ax.add_patch(
                Rectangle(
                    (j - 0.482, i - 0.481),
                    0.964,
                    0.962,
                    facecolor=tile,
                    alpha=min(1.0, 0.075 + 0.17 * count),
                    edgecolor="none",
                )
            )
            ax.text(
                j,
                i,
                str(count),
                va="center",
                ha="center",
                color="white" if count >= 4 else INK,
                weight="bold",
                fontsize=14,
            )
    fig.text(
        0.118,
        0.947,
        "Human labels in rows    /    VADER labels in columns",
        weight="bold",
        fontsize=11.5,
    )
    fig.text(
        0.118,
        0.015,
        "Counts from the same 20 blind judgments. Teal marks agreement and rust marks disagreement.",
        color=GRAY,
        fontsize=10.7,
    )
    finish(fig, out / "blind_review.png")
