from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from tariff.core import (
    LABELS,
    classify,
    clean,
    contrast,
    features,
    filtered,
    from_local,
    prepare,
    summarize,
    validate_source,
    verify_numeric,
)
from tariff.evaluation import blind_sample, evaluate, summarize_confusion
from tariff.extract import parse_stream, read_archive

RAW = Path("local/inputs")
DATA = pd.read_parquet("results/measurements.parquet")
REGISTER = pd.read_csv("results/sources.csv", dtype=str)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (-1, "negative"),
        (-0.050001, "negative"),
        (-0.05, "negative"),
        (0, "neutral"),
        (0.05, "positive"),
        (0.050001, "positive"),
        (1, "positive"),
    ],
)
def test_evidence_thresholds(value, expected):
    assert classify(value) == expected


@pytest.mark.parametrize("value", [-1.00001, 1.1, np.nan, np.inf])
def test_reject_out_of_range(value):
    with pytest.raises(ValueError):
        classify(value)


def test_recover_multiline_and_nested_lists():
    raw = "Fetched 3 rows\n1. first\n2. middle\n\n1. nested\n2. nested\n3. last"
    assert parse_stream(raw, 3) == ["first", "middle\n\n1. nested\n2. nested", "last"]


@pytest.mark.parametrize(
    "bad", ["1. only", "1. \n2. yes", "2. missing first", "1. A\n3. gap"]
)
def test_reject_corrupt_stream(bad):
    with pytest.raises(ValueError):
        parse_stream("Fetched 2 rows\n" + bad, 2)


def test_text_rules_and_real_vader():
    x = "  NOT   bad! https://example.org/test\n - Outlet"
    assert prepare(x) == "NOT bad! https://example.org/test - Outlet"
    assert prepare("price - effect") == "price - effect"
    assert clean("NOT bad! $125") == "not bad 125"
    assert prepare("A  &amp; B") == "A  B"
    assert clean(prepare(x)) == "not bad outlet"
    assert classify(-0.05, strict=True) == classify(0.05, strict=True) == "neutral"
    v = SentimentIntensityAnalyzer()
    assert v.polarity_scores("good")["compound"] == 0.4404
    assert classify(v.polarity_scores("not good")["compound"]) == "negative"


@pytest.mark.parametrize(
    "fault",
    [
        "blank",
        "missing",
        "repeated_id",
        "count",
        "bad_date",
        "in_window_wrong_date",
        "retrieved",
        "source",
        "url",
    ],
)
def test_fails_closed(fault):
    d = (
        REGISTER[REGISTER.cohort == "pilot_news"]
        .copy()
        .assign(text=lambda x: "test " + x.record_id)
    )
    validate_source(d, "pilot_news", REGISTER)
    if fault == "count":
        d = d.iloc[1:]
    else:
        col, val = {
            "blank": ("text", " \n"),
            "missing": ("text", None),
            "repeated_id": ("record_id", d.record_id.iloc[1]),
            "bad_date": ("date", "2026-02-24"),
            "in_window_wrong_date": ("date", "2026-02-22"),
            "retrieved": ("retrieved", "2025-01-01"),
            "source": ("cohort", "pilot_pbs"),
            "url": ("url", "bad"),
        }[fault]
        d.loc[d.index[0], col] = val
    with pytest.raises(ValueError):
        validate_source(d, "pilot_news", REGISTER)


def test_deduplication_order():
    d = pd.DataFrame(
        {
            "text": ["[deleted]", "[removed]", "[deleted]", "Good!", "Good!  ", "Bad"],
            "cohort": "history_reddit",
        }
    )
    f, _ = features(d, "history_reddit", SentimentIntensityAnalyzer())
    assert f.placeholder.sum() == 3 and f.duplicate.sum() == 2
    assert filtered(f).index.tolist() == [3, 5]


def test_separate_cohorts_and_reconcile():
    tables = summarize(DATA)
    assert tables["audit"].received.tolist() == [100, 100, 7, 5]
    assert tables["audit"].filtered_n.tolist() == [99, 96, 7, 5]
    assert tables["audit"].known_dates.tolist() == [0, 0, 7, 5]
    assert tables["audit"].exact_extras.tolist() == [0, 2, 0, 0]
    assert tables["preprocessing"].flips.tolist() == [1, 6, 0, 0]
    dist = tables["distributions"]
    assert dist[list(LABELS)].sum(axis=1).eq(dist.n).all()
    assert np.allclose(dist[[k + "_pct" for k in LABELS]].sum(axis=1), 100)
    for row in tables["preprocessing"].itertuples():
        t = tables["transitions"].query("cohort == @row.cohort")
        assert t["count"].sum() == row.n
        assert t[t.primary != t.clean]["count"].sum() == row.flips


def test_only_historical_contrast_and_seed():
    changed = DATA.copy()
    changed.loc[changed.cohort.str.startswith("pilot"), "score"] = 1.0
    assert_frame_equal(contrast(DATA), contrast(changed))
    hist = DATA
    scores = hist.groupby("cohort").score.mean()
    assert contrast(DATA).iloc[0].reddit_minus_news == pytest.approx(
        scores.history_reddit - scores.history_news
    )


@pytest.mark.parametrize(
    "fault", ["extra_column", "blank_score", "count", "wrong_flag"]
)
def test_invalid_snapshot(fault):
    d = DATA.copy()
    if fault == "extra_column":
        d["text"] = "no"
    if fault == "blank_score":
        d.loc[0, "score"] = np.nan
    if fault == "count":
        d = d.iloc[1:]
    if fault == "wrong_flag":
        d.loc[d.index[-1], "duplicate"] = True
    with pytest.raises(ValueError):
        verify_numeric(d)


def test_export_parity():
    for path in Path("results").glob("*.parquet"):
        assert_frame_equal(
            pd.read_csv(path.with_suffix(".csv")),
            pd.read_parquet(path),
            check_dtype=False,
            check_exact=False,
            atol=1e-9,
            rtol=1e-9,
        )


def example_sheet():
    # Synthetic test data only. Never used in a study run.
    fake = DATA.assign(
        record_id=["fake" + str(i) for i in DATA.index],
        text=["test " + str(i) for i in DATA.index],
    )
    return blind_sample(fake)


@pytest.mark.parametrize(
    "fault",
    [
        "empty",
        "missing",
        "unknown",
        "duplicate",
        "swapped",
        "invalid",
        "extra",
        "source",
    ],
)
def test_reject_incomplete_or_misaligned_labels(fault):
    sheet, key = example_sheet()
    assert sheet.human_label.eq("").all() and len(sheet) == 20
    assert key.cohort.value_counts().to_dict() == {
        "history_news": 10,
        "history_reddit": 10,
    }
    bad = sheet.assign(human_label="neutral")
    if fault == "empty":
        bad.loc[0, "human_label"] = ""
    if fault == "missing":
        bad = bad.iloc[1:]
    if fault == "unknown":
        bad.loc[0, "id"] = "foreign"
    if fault == "duplicate":
        bad.loc[0, "id"] = bad.id.iloc[1]
    if fault == "swapped":
        bad.loc[0, "text"] = bad.text.iloc[1]
    if fault == "invalid":
        bad.loc[0, "human_label"] = "maybe"
    if fault == "source":
        bad.loc[0, "source"] = "Unknown"
    if fault == "extra":
        bad["prediction"] = 0
    with pytest.raises(ValueError):
        evaluate(bad, sheet, key)


def test_matrix_orientation_and_join_on_synthetic_fixture():
    sheet, key = example_sheet()
    key["score"] = [-0.7] * 6 + [0.0] * 7 + [0.7] * 7
    answer = sheet.assign(human_label="negative").iloc[::-1]
    summary, cm = evaluate(answer, sheet, key)
    total = cm.query("cohort == 'all_blind'")
    assert total.query("human == 'negative'")["count"].tolist() == [6, 7, 7]
    assert summary.query("cohort == 'all_blind'").agreement.item() == 0.3


@pytest.mark.skipif(
    not (RAW / "group21.zip").exists(), reason="Private source material absent"
)
def test_private_archive_and_rescore():
    frames = read_archive(RAW / "group21.zip")
    for name, d in frames.items():
        assert_frame_equal(d, pd.read_csv(RAW / f"{name}.csv", keep_default_na=False))
    assert "\n1. " in frames["history_reddit"].text.iloc[24]
    numeric, _, _ = from_local(RAW, REGISTER)
    assert_frame_equal(numeric, DATA)


def test_pilot_reference_and_dates():
    d = pd.read_parquet("results/pilots.parquet")
    news = d[d.cohort == "pilot_news"]
    speech = d[d.cohort == "pilot_pbs"]
    assert news.outlet.nunique() == 4 and news.url.nunique() == 7
    assert news.date.value_counts().to_dict() == {
        "2026-02-20": 4,
        "2026-02-21": 2,
        "2026-02-23": 1,
    }
    assert news.retrieved.eq("unknown").all()
    assert news.score.tolist() == [
        0.2732,
        0.5574,
        0.3400,
        -0.0679,
        0.7512,
        0.0,
        -0.2960,
    ]
    assert speech.date.eq("2026-02-20").all() and speech.url.nunique() == 1
    assert speech.words.tolist() == [110, 41, 59, 31, 112]
    assert speech.score.tolist() == [0.8516, -0.296, -0.8261, -0.2263, 0.7479]
    assert d.score.map(classify).equals(d.label)


def test_historical_reconciliation():
    t = summarize(DATA)
    main = t["distributions"].query("variant == 'primary'")
    assert main[list(LABELS)].values.tolist() == [
        [31, 51, 18],
        [36, 25, 39],
        [2, 1, 4],
        [3, 0, 2],
    ]
    assert t["length"]["median"].tolist() == [16, 20.5, 12, 59]
    assert t["length"].spearman_absolute.round(3).tolist() == [
        0.198,
        0.366,
        0.337,
        0.700,
    ]
    assert t["preprocessing"].mean_abs_delta.round(4).tolist() == [
        0.0034,
        0.0501,
        0,
        0.0094,
    ]
    assert not DATA[["score", "clean_score"]].abs().eq(0.05).any().any()


def test_strict_endpoints_and_neighbors():
    assert [
        classify(x, strict=True)
        for x in [-0.0501, -0.05, -0.0499, 0.0499, 0.05, 0.0501]
    ] == ["negative", "neutral", "neutral", "neutral", "neutral", "positive"]


def test_no_new_reddit_or_audience_sample():
    assert set(DATA.cohort) == {
        "history_news",
        "history_reddit",
        "pilot_news",
        "pilot_pbs",
    }
    assert (
        REGISTER.loc[REGISTER.cohort.eq("pilot_pbs"), "url"]
        .str.startswith("https://www.pbs.org/video/")
        .all()
    )


def test_unknown_dates_stay_unknown():
    d = pd.DataFrame(
        dict(
            record_id=[str(i) for i in range(100)],
            text="one",
            cohort="history_news",
            date="2025-05-01",
        )
    )
    with pytest.raises(ValueError, match="dates unknown"):
        validate_source(d, "history_news", REGISTER)


def test_reject_duplicate_pilot_despite_distinct_id():
    d = REGISTER[REGISTER.cohort == "pilot_news"].copy().assign(text="same")
    with pytest.raises(ValueError, match="Repeated"):
        validate_source(d, "pilot_news", REGISTER)


def test_private_material_absent_from_shared_tables():
    forbidden = {
        "text",
        "headline",
        "author",
        "submission_id",
        "human_label",
        "username",
        "body",
    }
    for path in Path("results").glob("*.parquet"):
        assert not forbidden.intersection(pd.read_parquet(path).columns)
    assert "record_id" not in DATA.columns


def test_reject_new_unreviewed_archive(tmp_path):
    file = tmp_path / "changed.zip"
    file.write_bytes(b"changed")
    with pytest.raises(ValueError, match="differs"):
        read_archive(file)


def test_blind_review_snapshot():
    cm = pd.read_parquet("results/confusion.parquet")
    summary = summarize_confusion(cm)
    assert_frame_equal(summary, pd.read_parquet("results/agreement.parquet"))
    assert summary.n.tolist() == [20, 10, 10]
    assert summary.matches.tolist() == [6, 3, 3]
    assert summary.agreement.tolist() == [0.30, 0.30, 0.30]
    total = cm[cm.cohort == "all_blind"].pivot(
        index="human", columns="vader", values="count"
    )
    assert total.loc[list(LABELS), list(LABELS)].values.tolist() == [
        [2, 5, 1],
        [1, 1, 2],
        [3, 2, 3],
    ]
    assert summary.iloc[0].expected_agreement == pytest.approx(0.32)
    assert summary.iloc[0].kappa == pytest.approx(-1 / 34)


@pytest.mark.parametrize(
    "error", ["missing", "negative", "duplicate", "mixed", "wrong_size", "unexpected"]
)
def test_bad_confusion_export_fails_closed(error):
    cm = pd.read_parquet("results/confusion.parquet")
    if error == "missing":
        cm = cm.iloc[1:]
    elif error == "negative":
        cm.loc[0, "count"] = -1
    elif error == "duplicate":
        cm.loc[0] = cm.loc[1]
    elif error == "mixed":
        cm.loc[0, "count"] += 1
        cm.loc[1, "count"] -= 1
    elif error == "wrong_size":
        cm.loc[
            (cm.cohort != "history_news")
            & (cm.human == "neutral")
            & (cm.vader == "positive"),
            "count",
        ] += 1
    elif error == "unexpected":
        cm["id"] = "forbidden"
    with pytest.raises(ValueError):
        summarize_confusion(cm)


def test_kappa_undefined_when_both_classifications_are_constant():
    sheet, key = example_sheet()
    key["score"] = 0.0
    summary, _ = evaluate(sheet.assign(human_label="neutral"), sheet, key)
    assert summary.agreement.eq(1.0).all()
    assert summary.kappa.isna().all()


@pytest.mark.skipif(
    not Path("local/deliverables/Human_Labeling.csv").is_file(),
    reason="Private blind review absent",
)
def test_complete_blind_review_matches_shared_aggregates():
    _, _, records = from_local(RAW, REGISTER)
    sheet, key = blind_sample(records)
    answers = pd.read_csv(
        "local/deliverables/Human_Labeling.csv", keep_default_na=False, dtype=str
    )
    summary, cm = evaluate(answers.iloc[::-1], sheet, key)
    assert_frame_equal(summary, pd.read_parquet("results/agreement.parquet"))
    assert_frame_equal(cm, pd.read_parquet("results/confusion.parquet"))
