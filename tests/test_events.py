"""Replay is self-contained. Private checks opt in with CAPSTONE_CAPTURE."""

import os
from pathlib import Path

import pandas as pd
import pytest

from tariff.events import (
    event_tables,
    key,
    load_news,
    read_pair,
    replay,
    score_news,
    screen,
    strict,
    validate_news,
)
from tariff.linkage import (
    FIELDS,
    META_FOLDER,
    audit_links,
    check_links,
    validate_counts,
)


def saved(name):
    return pd.read_parquet(f"results/{name}.parquet")


def test_two_independent_news_screens():
    results = replay()
    for k, v in results.items():
        pd.testing.assert_frame_equal(v, saved(k))
    t = results["event_summary"]
    assert t.n.tolist() == [34, 35, 8, 8]
    assert t[["negative", "neutral", "positive"]].values.tolist() == [
        [10, 22, 2],
        [11, 22, 2],
        [2, 3, 3],
        [2, 3, 3],
    ]
    assert t.changed.tolist() == [2, 2, 0, 0]
    assert t.flips.tolist() == [1, 1, 0, 0]
    assert t.endpoints.sum() == 0
    assert t.query("variant=='unique'").median_words.tolist() == [11, 12.5]
    assert (
        t[["negative_pct", "neutral_pct", "positive_pct"]]
        .sum(axis=1)
        .round(8)
        .eq(100)
        .all()
    )
    transitions = results["event_transitions"]
    assert len(transitions) == 18
    assert transitions.groupby("event")["count"].sum().to_dict() == {
        "proposal": 34,
        "vietnam": 8,
    }
    assert transitions[transitions.primary != transitions.clean]["count"].sum() == 1


def test_no_comment_body_or_link_in_shared_measurements():
    assert "text" not in FIELDS and "score" not in FIELDS
    assert list(saved("event_scores")) == [
        "event",
        "repeat",
        "words",
        "score",
        "clean_score",
    ]
    audit = validate_counts(saved("link_audit"))
    assert audit.threads.tolist() == [3, 1, 4, 3]
    assert audit.titles.tolist() == [2, 1, 2, 2]
    assert audit.proposal.tolist() == [3, 1, 1, 0]
    assert audit.vietnam.tolist() == [0, 0, 3, 0]
    assert set(audit.select_dtypes(exclude="number")) == {"check"}


@pytest.mark.parametrize(
    "field,value",
    [
        ("score", 1.1),
        ("clean_score", float("nan")),
        ("words", 0),
        ("event", "history_news"),
        ("repeat", True),
    ],
)
def test_tampered_scores(field, value):
    d = saved("event_scores")
    d.loc[0, field] = value
    with pytest.raises(ValueError):
        event_tables(d, saved("event_screen"))


def test_calendar_and_headline_rules():
    d = pd.DataFrame(
        [
            ("2026-11-24", "Tariffs on China"),
            ("2026-11-25", "Tariffs on China"),
            ("2026-11-26", "TARIFFS  on China"),
            ("2026-11-27", "Tariffs on China"),
            ("2026-11-26", "China and Brazil"),
            ("2026-12-14", "Vietnam tariff news"),
            ("2026-12-15", "Vietnam trade deal"),
            ("2026-12-16", "Vietnam tariffs"),
            ("2026-12-15", "New tariff heading"),
        ],
        columns=["day", "title"],
    )
    d = d.assign(
        key=d.title.map(key),
        published=d.day,
        url=d.index,
        publisher="fixture",
        source_platform="google_news",
    )
    hits, audit = screen(d.iloc[::-1])
    assert hits.url.tolist() == [1, 2, 5, 6]
    assert hits.repeat.tolist() == [False, True, False, False]
    assert audit.in_window.tolist() == [3, 3]
    assert audit.off_topic.tolist() == [1, 1]
    with pytest.raises(ValueError, match="Only news"):
        score_news(d.assign(source_platform="other"))


def test_normalization_and_strict_thresholds():
    assert key("  Ｃhina &amp;   EU ") == "china & eu"
    assert [strict(x) for x in (-0.0501, -0.05, 0.05, 0.0501)] == [
        "negative",
        "neutral",
        "neutral",
        "positive",
    ]


def test_invalid_link_audit():
    a = saved("link_audit")
    a.loc[1, "threads"] += 1
    with pytest.raises(ValueError):
        validate_counts(a)


def test_pair_drift_or_blank(tmp_path):
    stem = tmp_path / "fixture"
    for a, b, err in [("a", "b", "disagree"), (" ", " ", "Missing source")]:
        pd.DataFrame({"field": [a]}).to_csv(stem.with_suffix(".csv"), index=False)
        pd.DataFrame({"field": [b]}).to_parquet(
            stem.with_suffix(".parquet"), index=False
        )
        with pytest.raises(ValueError, match=err):
            read_pair(stem)


@pytest.fixture
def capture():
    if not os.getenv("CAPSTONE_CAPTURE"):
        pytest.skip("CAPSTONE_CAPTURE needed for private integration")
    return Path(os.environ["CAPSTONE_CAPTURE"])


def test_capture_reproduces_outputs(capture):
    news = load_news(capture)
    assert news.key.nunique() == 99 and news.publisher.nunique() == 50
    assert news.day.min() == "2026-11-19" and news.day.max() == "2026-12-18"
    for name, frame in event_tables(*score_news(news)).items():
        pd.testing.assert_frame_equal(frame, saved(name))
    audit, links = audit_links(news, capture)
    pd.testing.assert_frame_equal(audit, saved("link_audit"))
    assert links.linked_url.nunique() == 9 and links.submission_id.nunique() == 11
    assert sorted(links.lag_days.tolist()) == [0, 0, 0, 0, 0, 1, 1, 1, 2, 6, 8]
    assert links.feed_later.sum() == 1


@pytest.mark.parametrize("change", ["duplicate", "blank", "timestamp", "query"])
def test_bad_news(capture, change):
    d = load_news(capture)
    if change == "duplicate":
        d.loc[1, "url"] = d.loc[0, "url"]
    if change == "blank":
        d.loc[0, "text"] = " - " + d.loc[0, "publisher"]
    if change == "timestamp":
        d.loc[0, "published_date"] = "2026-12-22T00:00:00Z"
    if change == "query":
        d.loc[0, "search_query"] = "unrelated"
    with pytest.raises(ValueError):
        validate_news(d)


@pytest.mark.parametrize(
    "change",
    ["offline", "wrong_post", "wrong_url", "after_comment", "duplicate", "missing"],
)
def test_metadata_fails_closed(capture, change):
    news = load_news(capture)
    raw = read_pair(capture / "raw" / "reddit_tariffs_raw_20261219", FIELDS)
    meta = read_pair(capture / "metadata" / META_FOLDER / "reddit_threads")
    if change == "offline":
        meta.loc[0, "permalink_source"] = "constructed"
    if change == "wrong_post":
        meta.loc[0, "permalink"] = meta.loc[1, "permalink"]
    if change == "wrong_url":
        meta.loc[0, "candidate_google_news_url"] = "https://example.org/"
    if change == "after_comment":
        meta.loc[0, "submission_created_utc"] = "2026-12-19T00:00:00Z"
    if change == "duplicate":
        meta.loc[0, "submission_id"] = meta.loc[1, "submission_id"]
    if change == "missing":
        meta = meta.iloc[1:]
    with pytest.raises(ValueError):
        check_links(news, raw, meta)
