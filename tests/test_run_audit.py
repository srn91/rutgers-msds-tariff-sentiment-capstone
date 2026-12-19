"""Checks on synthetic data, the numerical replay and optional local integration."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tariff.core import length_balance
from tariff.events import load_news
from tariff.linkage import audit_links
from tariff.run_audit import (
    FLOW,
    THREAD,
    WINDOW,
    audit_run,
    check_summary,
    pair,
    reconcile,
    validate_flow,
    validate_rows,
)


def read(name):
    return pd.read_parquet(Path("results") / (name + ".parquet"))


def fixture():
    # Boundaries, two dates within a thread and an explicit flip.
    rows = []
    for i, (event, kind, number, date, before, after) in enumerate(
        [
            ("proposal", "direct", 1, "2026-11-25", 0.05, 0.4),
            ("proposal", "direct", 1, "2026-11-27", -0.05, -0.05),
            ("proposal", "syndicated", 2, "2026-11-26", -0.6, -0.6),
            ("vietnam", "syndicated", 3, "2026-12-15", 0.4, 0.4),
        ]
    ):
        row = dict(
            panel=event,
            match_type=kind,
            thread=f"T{number:02d}",
            story=f"S{number:02d}",
            comment=f"C{i:04d}",
            comment_day_utc=date,
            words=8,
            in_news_window=i != 1,
            repeat_in_thread=False,
            delta=after - before,
            flip=i == 0,
        )
        for prefix, x in [("", before), ("clean_", after)]:
            row[prefix + "neg"] = max(-x, 0)
            row[prefix + "pos"] = max(x, 0)
            row[prefix + "neu"] = 1 - abs(x)
            row[prefix + "compound"] = x
            row[prefix + "label"] = (
                "negative" if x < -0.05 else "positive" if x > 0.05 else "neutral"
            )
        rows.append(row)
    return pd.DataFrame(rows)


def synthetic_tables():
    rows = fixture()

    def one_per_group(keys):
        t = rows[keys].copy()
        t["n"] = t["threads"] = t["stories"] = 1
        for lab in ["negative", "neutral", "positive"]:
            t[lab] = (rows.label == lab).astype(int)
        t["mean_compound"] = t["median_compound"] = rows.compound
        t["mean_words"] = 8.0
        t["mean_clean_delta"] = rows.delta
        t["flips"] = rows.flip.astype(int)
        t["repeats"] = 0
        return t

    exclusions = pd.DataFrame(
        [
            ["proposal", "direct", "scored", 2],
            ["proposal", "direct", "unavailable", 1],
            ["proposal", "syndicated", "scored", 1],
            ["vietnam", "syndicated", "scored", 1],
        ],
        columns=["panel", "match_type", "status", "n"],
    )
    return rows, exclusions, one_per_group(WINDOW), one_per_group(THREAD)


def test_synthetic_round_trip_and_privacy():
    tables = synthetic_tables()
    flow = reconcile(*(d.iloc[::-1] for d in tables))
    assert list(flow) == FLOW
    assert (
        flow.received.sum() == 5
        and flow.scored.sum() == 4
        and flow.in_window.sum() == 3
    )
    assert not {
        "comment",
        "thread",
        "story",
        "url",
        "compound",
        "label",
        "text",
        "permalink",
    } & set(flow)


@pytest.mark.parametrize(
    "column,value",
    [
        ("thread", "T02"),
        ("comment", "C0001"),
        ("story", "S02"),
        ("match_type", "unverified"),
        ("in_news_window", False),
        ("comment_day_utc", "2026-11-29"),
        ("words", 0),
        ("label", "positive"),
        ("clean_label", "neutral"),
        ("compound", 1.2),
        ("clean_compound", np.nan),
        ("neg", 0.1),
        ("clean_neu", -1.0),
        ("delta", 0.2),
        ("flip", False),
    ],
)
def test_corrupt_comment_rows(column, value):
    rows = fixture()
    rows.loc[0, column] = value
    with pytest.raises(ValueError):
        validate_rows(rows)


@pytest.mark.parametrize(
    "table,key",
    [
        (2, "negative"),
        (2, "mean_words"),
        (3, "mean_compound"),
        (3, "median_compound"),
        (2, "flips"),
        (3, "stories"),
    ],
)
def test_invalid_summary(table, key):
    tables = synthetic_tables()
    tables[table].loc[0, key] += 1
    with pytest.raises(ValueError, match="reconcile"):
        reconcile(*tables)


def test_repeated_summary_key():
    rows, _, events, _ = synthetic_tables()
    with pytest.raises(ValueError, match="keys"):
        check_summary(rows, pd.concat([events, events]), WINDOW)


def test_wrong_screen_or_extra_column():
    tables = synthetic_tables()
    tables[1].loc[0, "n"] = 9
    with pytest.raises(ValueError, match="denominator"):
        reconcile(*tables)
    with pytest.raises(ValueError, match="groups"):
        validate_flow(read("run_screen").assign(comment="excluded"))


def test_export_format_mismatch(tmp_path):
    table = fixture()
    table.to_parquet(tmp_path / "private.parquet", index=False)
    table.to_csv(tmp_path / "private.csv", index=False)
    pd.testing.assert_frame_equal(table, pair(tmp_path, "private"))
    table.iloc[1:].to_csv(tmp_path / "private.csv", index=False)
    with pytest.raises(ValueError, match="differ"):
        pair(tmp_path, "private")


def test_audit_snapshot_counts_only():
    d = validate_flow(read("run_screen"))
    assert d[["received", "scored", "in_window", "outside_window"]].sum().tolist() == [
        125,
        118,
        109,
        9,
    ]
    assert d.threads.sum() == 7 and d.stories.sum() == 4
    assert d.in_window.tolist() == [37, 17, 55]
    assert d.unavailable.sum() == 5 and d.automation_marker.sum() == 2
    assert set(d.select_dtypes(exclude="number")) == {"panel", "match_type"}


def test_length_weights_and_no_pilot_leakage():
    d = read("measurements")
    actual = length_balance(d)
    pd.testing.assert_frame_equal(actual, read("length_balance"))
    d.loc[d.cohort.str.startswith("pilot"), "score"] = 1.0
    pd.testing.assert_frame_equal(
        length_balance(d.sample(frac=1, random_state=5)), actual
    )
    assert actual.shared_lengths.tolist() == [14, 14]
    assert actual.news_rows.tolist() == [83, 82] and actual.reddit_rows.tolist() == [
        36,
        36,
    ]
    assert actual.gap_pp.round(2).tolist() == [20.95, 20.61]
    # Independent record weighting using the smaller sample frequency at each length.
    news, reddit = (d[d.cohort.eq(k)] for k in ["history_news", "history_reddit"])
    weights = news.words.value_counts().to_dict()
    weights = {k: min(v, int(reddit.words.eq(k).sum())) for k, v in weights.items()}
    assert sum(weights.values()) == 24
    for group, key in [(reddit, "reddit_pct"), (news, "news_pct")]:
        values = [
            (group[group.words == w].score.abs() >= 0.05).mean() * v
            for w, v in weights.items()
            if v
        ]
        assert actual.iloc[0][key] == pytest.approx(100 * sum(values) / 24)
    d.loc[d.cohort.eq("history_news"), "words"] = 1000
    with pytest.raises(ValueError, match="shared"):
        length_balance(d)


def test_private_run():
    source = os.getenv("CAPSTONE_CAPTURE")
    folder = os.getenv("CAPSTONE_MATCHED_RUN")
    if not source or not folder:
        pytest.skip("Local capture and score export needed")
    _, links = audit_links(load_news(source), source)
    pd.testing.assert_frame_equal(audit_run(folder, links, source), read("run_screen"))
    with pytest.raises(ValueError, match="story assignments"):
        audit_run(folder, links.iloc[::-1], source)
