"""Reference denominators, archive-only inference and GitHub presentation."""

import os
from pathlib import Path
import re

import pandas as pd
import pytest

from tariff.events import (
    check_reference,
    linked_news,
    load_news,
    news_comparison,
    screen,
    strict,
)
from tariff.linkage import audit_links
from tariff.core import contrast


def read(name):
    return pd.read_parquet(Path("results") / (name + ".parquet"))


def test_reviewed_reference_and_news_partitions():
    scores, flow = read("event_scores"), read("run_screen")
    ref = check_reference(read("headline_reference"), scores, flow)
    assert len(ref) == 4 and ref.label.tolist() == [
        "neutral",
        "neutral",
        "negative",
        "neutral",
    ]
    assert ref.score.tolist() == [0, 0, -0.4215, 0]
    assert ref.clean_score.tolist() == [0, 0, -0.7003, 0]
    assert all(ref.clean_score.map(strict) == ref.label)
    compare = news_comparison(ref, scores)
    pd.testing.assert_frame_equal(compare, read("news_comparison"))
    assert compare.n.tolist() == [3, 31, 1, 7]
    assert compare["mean"].round(4).tolist() == [-0.1405, -0.1125, 0, 0.1062]
    parent = read("event_summary").query("variant=='unique'").set_index("event")
    for event, g in compare.groupby("event"):
        for name in ["n", "negative", "neutral", "positive", "flips"]:
            assert g[name].sum() == parent.loc[event, name]
        for name in ["mean", "clean_mean"]:
            assert (g.n * g[name]).sum() / g.n.sum() == pytest.approx(
                parent.loc[event, name]
            )


@pytest.mark.parametrize(
    "field,value",
    [
        ("score", -0.9),
        ("clean_label", "negative"),
        ("match_type", "unknown"),
        ("outlet", "unknown"),
        ("day", "2026-12-31"),
        ("words", 999),
    ],
)
def test_reference_rejects_invalid_records(field, value):
    ref = read("headline_reference")
    ref.loc[0, field] = value
    with pytest.raises(ValueError):
        check_reference(ref, read("event_scores"), read("run_screen"))


def test_multiplicity_and_input_order():
    ref, scores = read("headline_reference"), read("event_scores")
    shuffled = news_comparison(ref.iloc[::-1], scores.sample(frac=1, random_state=123))
    pd.testing.assert_frame_equal(shuffled, read("news_comparison"))
    extra = pd.concat([ref, ref[ref.outlet == "TIME"]])
    with pytest.raises(ValueError, match="subset"):
        news_comparison(extra, scores)
    with pytest.raises(ValueError):
        check_reference(extra, scores, read("run_screen"))


def test_url_identity_and_no_thread_weighting():
    base = os.getenv("CAPSTONE_CAPTURE")
    if not base:
        pytest.skip("Original news and metadata needed")
    news = load_news(base)
    _, details = audit_links(news, base)
    pd.testing.assert_frame_equal(
        linked_news(news, pd.concat([details, details])), read("headline_reference")
    )
    eligible = details[details.tier.isin(["same_outlet", "other_outlet"])]
    assert eligible.url.nunique() == 4 and len(eligible) == 7
    keep, _ = screen(news)
    keep = keep[~keep.repeat]
    # Independent URL anti-join versus replay using feature multiplicities.
    private = keep.assign(
        group=keep.url.isin(eligible.url).map({True: "linked", False: "remaining"})
    )
    counts = private.groupby(["event", "group"]).size().to_dict()
    assert counts == read("news_comparison").set_index(["event", "group"]).n.to_dict()
    with pytest.raises(ValueError):
        linked_news(news, eligible.assign(panel="wrong"))


def test_signed_decomposition():
    d = read("measurements")
    result = contrast(d)
    pd.testing.assert_frame_equal(result, read("contrast"))
    m = result.set_index("metric")
    positive = m.loc["positive_pct"]
    negative = m.loc["negative_pct"]
    assert positive.reddit_minus_news + negative.reddit_minus_news == pytest.approx(
        m.loc["nonneutral_pct", "reddit_minus_news"]
    )
    assert [positive.reddit_minus_news, positive.p025, positive.p975] == pytest.approx(
        [21, 9, 33]
    )
    assert negative.p025 < 0 < negative.p975
    assert m.loc["mean_compound", "p025"] < 0 < m.loc["mean_compound", "p975"]


def test_readme_displays_report_figures_and_resolves_links():
    document = Path("README.md").read_text()
    images = re.findall(r"!\[([^\]]+)\]\((figures/[^\)]+)\)", document)
    assert len(images) == 10 and all(len(alt) > 24 for alt, _ in images)
    assert {path for _, path in images} == {
        str(path) for path in Path("figures").glob("*.png")
    }
    for doc in ["README.md", "REQUIREMENTS.md", "DATA.md"]:
        content = Path(doc).read_text()
        for link in re.findall(r"\]\(([^)]+)\)", content):
            if link.startswith("https://"):
                continue
            name, _, anchor = link.partition("#")
            dest = Path(name or doc)
            assert dest.exists(), link
            if anchor:
                titles = re.findall(r"^#+ (.+)$", dest.read_text(), flags=re.MULTILINE)
                assert anchor in [
                    re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
                    for heading in titles
                ], link
