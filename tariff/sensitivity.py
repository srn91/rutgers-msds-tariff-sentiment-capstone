"""Hold rows fixed when changing weights. Keep each news event separate."""

import numpy as np
import pandas as pd

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from .core import SEED, LABELS, classify, filtered, verify_numeric, prepare
from .events import WINDOWS, screen


def archive_views(data):
    verify_numeric(data)
    sources = ["history_news", "history_reddit"]
    base = data[data.cohort.isin(sources)]
    rows = []
    for selection, records in [("all", base), ("filtered", filtered(base))]:
        counts = records.groupby(["words", "cohort"]).size().unstack(fill_value=0)
        mass = counts.min(axis=1)
        mass = mass[mass.gt(0)]
        if mass.empty:
            raise ValueError("No common word counts")
        overlap = records[records.words.isin(mass.index)]
        for lengths, frame in [
            ("all", records),
            ("shared", overlap),
            ("balanced", overlap),
        ]:
            for source in sources:
                part = frame[frame.cohort.eq(source)]
                weights = np.ones(len(part))
                if lengths == "balanced":
                    weights = (
                        part.words.map(mass) / part.words.map(counts[source])
                    ).to_numpy()
                for method, column in [
                    ("minimal", "score"),
                    ("stripped", "clean_score"),
                ]:
                    values = part[column]
                    predicted = values.map(classify)
                    shares = {
                        label + "_pct": 100
                        * np.average(predicted.eq(label), weights=weights)
                        for label in LABELS
                    }
                    rows.append(
                        dict(
                            selection=selection,
                            lengths=lengths,
                            cohort=source,
                            method=method,
                            n=len(part),
                            mean=np.average(values, weights=weights),
                            **shares,
                            nonneutral_pct=100 - shares["neutral_pct"],
                        )
                    )
    return pd.DataFrame(rows)


def publisher_blocks(news):
    """Keep one sum and count for each outlet within each event, without outlet keys."""
    rows, _ = screen(news)
    rows = rows[~rows.repeat].copy()
    if (
        not rows.source_platform.eq("google_news").all()
        or rows.publisher.str.strip().eq("").any()
    ):
        raise ValueError("Expected news with publisher metadata")
    model = SentimentIntensityAnalyzer()
    rows["value"] = [model.polarity_scores(prepare(s))["compound"] for s in rows.title]
    groups = rows.groupby(["event", "publisher"]).value.agg(n="size", total="sum")
    return (
        groups.reset_index()
        .drop(columns="publisher")
        .sort_values(["event", "n", "total"], ignore_index=True)
    )


def publisher_sensitivity(blocks, scores, screen_counts):
    """A delete-one-outlet check and a cluster bootstrap of the headline mean."""
    if (
        list(blocks) != ["event", "n", "total"]
        or blocks.isna().any().any()
        or set(blocks.event) != set(WINDOWS)
        or not pd.api.types.is_integer_dtype(blocks.n)
        or blocks.n.le(0).any()
        or (blocks.total.abs() > blocks.n).any()
    ):
        raise ValueError("Invalid outlet totals")
    rng = np.random.default_rng(SEED)
    rows = []
    for event in WINDOWS:
        b = blocks[blocks.event.eq(event)].sort_values(["n", "total"])
        n, total = b.n.to_numpy(), b.total.to_numpy()
        x = scores.loc[scores.event.eq(event) & ~scores.repeat, "score"]
        audit = screen_counts.set_index("event").loc[event]
        if (
            len(n) < 2
            or len(n) != audit.publishers
            or n.sum() != len(x)
            or len(x) != audit.retained
            or not np.isclose(total.sum(), x.sum(), atol=1e-10, rtol=0)
        ):
            raise ValueError("Publisher blocks do not reconcile with event")
        omit = (total.sum() - total) / (n.sum() - n)
        picks = rng.integers(0, len(n), size=(10000, len(n)))
        samples = total[picks].sum(axis=1) / n[picks].sum(axis=1)
        lo, hi = np.quantile(samples, [0.025, 0.975])
        rows.append(
            dict(
                event=event,
                n=len(x),
                outlets=len(n),
                largest_outlet=n.max(),
                mean=x.mean(),
                equal_outlets=(total / n).mean(),
                omit_min=omit.min(),
                omit_max=omit.max(),
                p025=lo,
                p975=hi,
                draws=len(picks),
                seed=SEED,
            )
        )
    return pd.DataFrame(rows)
