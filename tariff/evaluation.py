"""Build a private blind sheet. Never infer or prefill a human response."""

import random

import pandas as pd

from .core import LABELS, classify


def blind_sample(private):
    rng = random.Random(597)
    indices = []
    for name in ("history_news", "history_reddit"):
        indices.extend(rng.sample(private.index[private.cohort == name].tolist(), 10))
    rng.shuffle(indices)
    sample = (
        private.loc[indices].reset_index(drop=True).rename(columns={"record_id": "id"})
    )
    sample["source"] = sample.cohort.map(
        {"history_news": "News", "history_reddit": "Reddit"}
    )
    # Spreadsheet formula prevention. Scoring always uses the original private data.
    sample["text"] = sample.text.map(
        lambda s: "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s
    )
    sheet = sample[["id", "source", "text"]].assign(human_label="")
    return sheet, sample[["id", "cohort", "score"]]


def validate_sheet(completed, sheet, *, require_labels=True):
    if list(completed.columns) != list(sheet.columns) or len(completed) != 20:
        raise ValueError("Expected exactly 20 rows with the original blind columns")
    if (
        completed.isna().any().any()
        or completed.id.duplicated().any()
        or set(completed.id) != set(sheet.id)
    ):
        raise ValueError("Missing, duplicate or unknown blind ID or value")
    paired = completed.merge(
        sheet[["id", "source", "text"]],
        on="id",
        validate="one_to_one",
        suffixes=("", "_original"),
    )
    if not (
        paired.text.eq(paired.text_original) & paired.source.eq(paired.source_original)
    ).all():
        raise ValueError("Blind text changed or assigned to the wrong ID")
    paired["human_label"] = paired.human_label.str.strip().str.lower()
    if not require_labels and paired.human_label.eq("").all():
        return paired
    if not paired.human_label.isin(LABELS).all():
        raise ValueError("Incomplete or invalid human labels")
    return paired


def evaluate(completed, sheet, key):
    paired = validate_sheet(completed, sheet)
    paired = paired.merge(key, on="id", how="left", validate="one_to_one")
    paired["prediction"] = paired.score.map(classify)
    rows = []
    for name, g in [("all_blind", paired), *paired.groupby("cohort")]:
        for human in LABELS:
            for predicted in LABELS:
                count = ((g.human_label == human) & (g.prediction == predicted)).sum()
                rows.append(
                    dict(cohort=name, human=human, vader=predicted, count=count)
                )
    matrix = pd.DataFrame(rows)
    summary = []
    for name, g in matrix.groupby("cohort"):
        matches = g.loc[g.human == g.vader, "count"].sum()
        summary.append(
            dict(
                cohort=name,
                n=g["count"].sum(),
                matches=matches,
                agreement=matches / g["count"].sum(),
            )
        )
    return pd.DataFrame(summary), matrix
