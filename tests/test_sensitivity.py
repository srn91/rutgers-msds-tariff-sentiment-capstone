"""Regression and hand-calculation checks for the individual extension."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from tariff.core import prepare
from tariff.events import load_news, screen
from tariff.explorer import render_explorer
from tariff.sensitivity import archive_views, publisher_blocks, publisher_sensitivity


def read(name):
    return pd.read_parquet(f"results/{name}.parquet")


def test_all_processing_choices_hold_rows_fixed():
    result = archive_views(read("measurements"))
    pd.testing.assert_frame_equal(result, read("archive_views"))
    assert len(result) == 24 and set(result.cohort) == {
        "history_news",
        "history_reddit",
    }
    assert (result.groupby(["cohort", "selection", "lengths"]).n.nunique() == 1).all()
    np.testing.assert_allclose(
        result[["negative_pct", "neutral_pct", "positive_pct"]].sum(axis=1), 100
    )
    np.testing.assert_allclose(
        result.negative_pct + result.positive_pct, result.nonneutral_pct
    )
    primary = result.query("selection=='all' and method=='minimal'")
    wide = primary.pivot(index="lengths", columns="cohort", values="nonneutral_pct")
    # Independent counts after intersecting the word counts.
    assert wide.loc["shared", "history_news"] == pytest.approx(100 * 42 / 83)
    assert wide.loc["shared", "history_reddit"] == pytest.approx(100 * 25 / 36)
    for source in ["history_news", "history_reddit"]:
        assert wide.loc["balanced", source] == pytest.approx(
            read("length_balance").iloc[0][source[8:] + "_pct"]
        )


def test_views_no_shared_lengths():
    data = read("measurements")
    data.loc[data.cohort == "history_reddit", "words"] = 500
    with pytest.raises(ValueError, match="common word"):
        archive_views(data)


def test_html_regenerates_without_private_data(tmp_path):
    output = tmp_path / "explorer.html"
    views = read("archive_views")
    render_explorer(views, output)
    assert output.read_bytes() == Path("report/explorer.html").read_bytes()
    html = output.read_text()
    assert "default-src 'none'" in html and "BACKING_VALUES" not in html
    assert not any(
        x in html for x in ("https://", "http://", "fetch(", "XMLHttpRequest")
    )
    with pytest.raises((KeyError, ValueError)):
        render_explorer(views.iloc[:-1], output)


def calculate(blocks):
    return publisher_sensitivity(blocks, read("event_scores"), read("event_screen"))


def test_cluster_bootstrap_and_omissions():
    blocks = read("publisher_blocks")
    result = calculate(blocks)
    pd.testing.assert_frame_equal(result, read("publisher_sensitivity"))
    pd.testing.assert_frame_equal(result, calculate(blocks.iloc[::-1]))
    assert result.outlets.tolist() == [25, 7]
    assert result.largest_outlet.tolist() == [3, 2]
    assert result.p975.iloc[0] < 0
    assert result.p025.iloc[1] < 0 < result.p975.iloc[1]
    for row in result.itertuples():
        b = blocks[blocks.event.eq(row.event)]
        alternatives = []
        for i in b.index:
            remaining = b.drop(index=i)
            alternatives.append(remaining.total.sum() / remaining.n.sum())
        assert [row.omit_min, row.omit_max] == pytest.approx(
            [min(alternatives), max(alternatives)]
        )
        assert row.equal_outlets == pytest.approx(
            sum(r.total / r.n for r in b.itertuples()) / len(b)
        )


@pytest.mark.parametrize(
    "bad", ["nonpositive", "missing", "sum", "too_large", "extra", "event"]
)
def test_bad_publishers(bad):
    d = read("publisher_blocks")
    if bad == "nonpositive":
        d.loc[0, "n"] = 0
    if bad == "missing":
        d = d.iloc[1:]
    if bad == "sum":
        d.loc[0, "total"] += 0.01
    if bad == "too_large":
        d.loc[0, "total"] = 100
    if bad == "extra":
        d["hidden_column"] = "x"
    if bad == "event":
        d.loc[0, "event"] = "other"
    with pytest.raises(ValueError):
        calculate(d)


def test_rebuild_against_news_capture():
    capture = os.getenv("CAPSTONE_CAPTURE")
    if not capture:
        pytest.skip("Needs private Google News capture")
    news = load_news(capture)
    blocks = publisher_blocks(news)
    pd.testing.assert_frame_equal(blocks, read("publisher_blocks"))
    actual = calculate(blocks)
    raw, _ = screen(news)
    model = SentimentIntensityAnalyzer()
    for row in actual.itertuples():
        titles = raw[~raw.repeat & raw.event.eq(row.event)].copy()
        values = titles.title.map(
            lambda t: model.polarity_scores(prepare(t))["compound"]
        )
        assert row.mean == pytest.approx(values.mean())
        assert row.equal_outlets == pytest.approx(
            values.groupby(titles.publisher).mean().mean()
        )
