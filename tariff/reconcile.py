"""Verify the new computation against the frozen, private research records."""

import json
import zipfile

import numpy as np
import pandas as pd

from .core import LABELS, classify


def check_evidence(root, private, tables):
    with zipfile.ZipFile(root / "Rutgers_Capstone_Evidence_With_Broadcast.zip") as z:
        audit = json.loads(z.read("audit_result.json"))
        turns = pd.DataFrame(json.loads(z.read("video_pilot.json")))
        headlines = pd.read_csv(z.open("News_Pilot_Scored.csv"))
        pd.testing.assert_frame_equal(
            headlines,
            pd.read_parquet(z.open("News_Pilot_Scored.parquet")),
            check_dtype=False,
        )
    for name, expected in [("pilot_news", headlines), ("pilot_pbs", turns)]:
        rows = private[private.cohort == name].reset_index(drop=True)
        if (
            not np.array_equal(rows.score, expected.compound)
            or not rows.score.map(classify).eq(expected.label).all()
        ):
            raise ValueError("Pilot score or label changed")
        if name == "pilot_pbs" and not rows.words.eq(expected.words).all():
            raise ValueError("Transcript word count mismatch")
        if name == "pilot_news" and not rows.text.eq(expected.headline).all():
            raise ValueError("Headline mismatch")
    for name, source in [("history_news", "News"), ("history_reddit", "Reddit")]:
        ref = audit[source]
        stats = tables["preprocessing"].set_index("cohort").loc[name]
        length = tables["length"].set_index("cohort").loc[name]
        if (
            stats.flips != ref["flips"]
            or not np.isclose(stats.mean_abs_delta, ref["mae"])
            or not np.isclose(length.spearman_absolute, ref["rho"])
        ):
            raise ValueError("Historical paired or length analysis changed")
        for version, field in [
            ("primary", "distribution"),
            ("clean", "stripped_distribution"),
        ]:
            dist = (
                tables["distributions"]
                .set_index(["cohort", "variant"])
                .loc[(name, version)]
            )
            if any(dist[k] != ref[field][k] for k in LABELS):
                raise ValueError("Historical label counts changed")
    print("Reconciled historical summaries, 7 headline scores and 5 transcript scores.")
