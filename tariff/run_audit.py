"""Check a private VADER export without publishing its scores, labels or row identifiers."""

from pathlib import Path

import numpy as np
import pandas as pd

from .events import WINDOWS, strict

GROUP = ["panel", "match_type"]
WINDOW = GROUP + ["in_news_window"]
THREAD = WINDOW + ["story", "thread"]
PARTS = ["neg", "neu", "pos", "compound", "label"]
FIELDS = THREAD + [
    "comment_day_utc",
    "comment",
    "words",
    "repeat_in_thread",
    *PARTS,
    *("clean_" + c for c in PARTS),
    "delta",
    "flip",
]
EXCLUSIONS = ["automation_marker", "unavailable", "empty_after_cleaning"]
FLOW = GROUP + [
    "stories",
    "threads",
    "received",
    *EXCLUSIONS,
    "scored",
    "in_window",
    "outside_window",
]
STRATA = {("proposal", "direct"), ("proposal", "syndicated"), ("vietnam", "syndicated")}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pair(directory, name):
    stem = Path(directory) / name
    left = pd.read_csv(
        stem.with_suffix(".csv"), keep_default_na=False, skip_blank_lines=False
    )
    right = pd.read_parquet(stem.with_suffix(".parquet"))
    require(len(right) and not right.isna().any().any(), f"Missing values in {name}")
    for col in right.select_dtypes(include=["object", "string"]):
        require(not right[col].str.strip().eq("").any(), f"Blank value in {name}")
    try:
        pd.testing.assert_frame_equal(
            left, right, check_exact=False, atol=1e-12, rtol=1e-12
        )
    except AssertionError:
        raise ValueError(f"CSV and Parquet differ for {name}") from None
    return right


def counts_ok(s, minimum=0):
    return pd.api.types.is_integer_dtype(s) and s.ge(minimum).all()


def validate_rows(frame):
    require(
        set(frame.columns) == set(FIELDS) and not frame.isna().any().any(),
        "Score schema mismatch",
    )
    require(len(frame) and counts_ok(frame.words, 1), "Invalid word count")
    for k, pattern in [
        ("comment", r"C[0-9]{4}"),
        ("thread", r"T[0-9]{2}"),
        ("story", r"S[0-9]{2}"),
    ]:
        require(frame[k].str.fullmatch(pattern).all(), "Malformed local key")
    require(frame.comment.is_unique, "Duplicate local comment key")
    require(
        set(zip(frame.panel, frame.match_type)) == STRATA,
        "Unexpected event or match type",
    )
    require(
        frame.groupby("thread")[["story", *GROUP]].nunique().eq(1).all().all(),
        "Thread assigned to multiple stories or events",
    )
    require(
        frame.groupby("story")[GROUP].nunique().eq(1).all().all(),
        "Story assigned to multiple strata",
    )
    for c in ["in_news_window", "flip", "repeat_in_thread"]:
        require(frame[c].dtype == bool, "Invalid flag type")
    dates = pd.to_datetime(frame.comment_day_utc, format="%Y-%m-%d", utc=True)
    require(
        dates.dt.strftime("%Y-%m-%d").equals(frame.comment_day_utc), "Invalid UTC date"
    )
    for event, (start, end, *_) in WINDOWS.items():
        g = frame[frame.panel.eq(event)]
        require(
            g.in_news_window.eq(g.comment_day_utc.between(start, end)).all(),
            "Wrong comment window",
        )
    for prefix in ["", "clean_"]:
        components = frame[[prefix + c for c in PARTS[:3]]]
        require(
            (components.ge(0) & components.le(1)).all().all()
            and np.allclose(components.sum(axis=1), 1, atol=0.00100001, rtol=0),
            "Invalid rounded VADER components",
        )
        require(
            frame[prefix + "compound"].map(strict).eq(frame[prefix + "label"]).all(),
            "VADER class disagrees with compound",
        )
    require(
        np.allclose(
            frame.delta, frame.clean_compound - frame.compound, atol=1e-12, rtol=0
        ),
        "Invalid paired difference",
    )
    require(
        frame.flip.eq(frame.label.ne(frame.clean_label)).all(), "Invalid label flip"
    )


def check_summary(rows, actual, keys):
    """Independently recompute each stored cell before discarding the private summaries."""
    records = []
    for group, g in rows.groupby(keys, sort=True):
        record = dict(zip(keys, group, strict=True))
        record.update(
            n=len(g),
            threads=g.thread.nunique(),
            stories=g.story.nunique(),
            mean_compound=g.compound.mean(),
            median_compound=g.compound.median(),
            mean_words=g.words.mean(),
            mean_clean_delta=(g.clean_compound - g.compound).mean(),
            flips=int(g.label.ne(g.clean_label).sum()),
            repeats=int(g.repeat_in_thread.sum()),
        )
        for label in ("negative", "neutral", "positive"):
            record[label] = int(g.label.eq(label).sum())
        records.append(record)
    expected = pd.DataFrame(records)
    require(
        set(actual) == set(expected) and not actual.duplicated(keys).any(),
        "Unexpected summary keys",
    )
    ordered = actual.sort_values(keys, ignore_index=True)[expected.columns]
    try:
        pd.testing.assert_frame_equal(
            ordered, expected, check_exact=False, atol=1e-12, rtol=1e-12
        )
    except AssertionError:
        raise ValueError("Summary does not reconcile to scored rows") from None


def validate_flow(flow):
    require(
        list(flow) == FLOW
        and len(flow) == 3
        and set(zip(flow.panel, flow.match_type)) == STRATA,
        "Unexpected audit groups",
    )
    require(all(counts_ok(flow[c]) for c in FLOW[2:]), "Invalid audit count")
    require(
        (
            flow.stories.gt(0)
            & flow.stories.le(flow.threads)
            & flow.threads.le(flow.scored)
        ).all(),
        "Impossible story or thread counts",
    )
    require(
        (flow[EXCLUSIONS].sum(axis=1) + flow.scored).eq(flow.received).all()
        and (flow.in_window + flow.outside_window).eq(flow.scored).all(),
        "Screening totals disagree",
    )
    return flow


def reconcile(rows, screening, events, threads):
    validate_rows(rows)
    check_summary(rows, events, WINDOW)
    check_summary(rows, threads, THREAD)
    require(
        set(screening.columns) == set(GROUP + ["status", "n"])
        and not screening.duplicated(GROUP + ["status"]).any()
        and set(zip(screening.panel, screening.match_type)) == STRATA
        and screening.status.isin([*EXCLUSIONS, "scored"]).all()
        and counts_ok(screening.n),
        "Invalid exclusion counts",
    )
    records = []
    for (panel, match), g in rows.groupby(GROUP):
        totals = (
            screening[(screening.panel == panel) & (screening.match_type == match)]
            .set_index("status")
            .n
        )
        require(totals.get("scored", 0) == len(g), "Scored denominator mismatch")
        records.append(
            dict(
                panel=panel,
                match_type=match,
                stories=g.story.nunique(),
                threads=g.thread.nunique(),
                received=int(totals.sum()),
                **{k: int(totals.get(k, 0)) for k in EXCLUSIONS},
                scored=len(g),
                in_window=int(g.in_news_window.sum()),
                outside_window=int((~g.in_news_window).sum()),
            )
        )
    return validate_flow(pd.DataFrame(records, columns=FLOW))


def audit_run(directory, links=None, capture=None):
    rows = pair(directory, "comment_scores")
    flow = reconcile(
        rows,
        pair(directory, "screening"),
        pair(directory, "event_summary"),
        pair(directory, "thread_summary"),
    )
    if links is not None:
        check_selection(rows, flow, links, capture)
    return flow


def check_selection(rows, flow, links, capture):
    """Reconcile local aliases to the original selection using only source metadata."""
    tiers = {"same_outlet": "direct", "other_outlet": "syndicated"}
    chosen = links.loc[links.tier.isin(tiers)].copy()
    chosen["match_type"] = chosen.tier.map(tiers)
    chosen["thread"] = [f"T{i:02d}" for i in range(1, len(chosen) + 1)]
    chosen["story"] = [f"S{i + 1:02d}" for i in pd.factorize(chosen.url)[0]]
    keys = GROUP + ["story", "thread"]
    require(
        set(map(tuple, chosen[keys].values)) == set(map(tuple, rows[keys].values)),
        "Run disagrees with reviewed story assignments",
    )
    metadata = pd.read_parquet(
        Path(capture) / "raw" / "reddit_tariffs_raw_20261219.parquet",
        columns=["submission_id", "created_utc"],
    )
    merged = metadata.merge(
        chosen, how="inner", on="submission_id", validate="many_to_one"
    )
    merged["comment_day_utc"] = pd.to_datetime(
        merged.created_utc, utc=True, format="mixed"
    ).dt.strftime("%Y-%m-%d")
    require(
        merged.groupby(GROUP).size().to_dict()
        == flow.set_index(GROUP).received.to_dict(),
        "Captured and screened row counts differ",
    )
    units = ["thread", "comment_day_utc"]
    available = merged.groupby(units).size()
    used = rows.groupby(units).size()
    require(
        used.le(available.reindex(used.index, fill_value=0)).all(),
        "Impossible number of replies on a thread date",
    )
