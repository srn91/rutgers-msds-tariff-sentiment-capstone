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
    return summarize_confusion(matrix), matrix


def summarize_confusion(matrix):
    """Validate aggregate counts and recompute exact agreement without private rows."""
    cohorts = {"all_blind": 20, "history_news": 10, "history_reddit": 10}
    keys = ["cohort", "human", "vader"]
    if (
        list(matrix.columns) != keys + ["count"]
        or matrix.isna().any().any()
        or not pd.api.types.is_integer_dtype(matrix["count"])
        or (matrix["count"] < 0).any()
        or matrix.duplicated(keys).any()
        or len(matrix) != 27
        or set(matrix.cohort) != set(cohorts)
        or set(matrix.human) != set(LABELS)
        or set(matrix.vader) != set(LABELS)
    ):
        raise ValueError("Expected three complete 3 by 3 count matrices")
    wide = matrix.pivot(index=["human", "vader"], columns="cohort", values="count")
    if not wide.all_blind.eq(wide.history_news + wide.history_reddit).all():
        raise ValueError("Combined counts do not equal the two source matrices")
    summary = []
    for name, expected in cohorts.items():
        g = matrix[matrix.cohort == name]
        n = int(g["count"].sum())
        if n != expected:
            raise ValueError("Unexpected blind sample size")
        matches = int(g.loc[g.human == g.vader, "count"].sum())
        # Expected agreement under independent assignments with the same class proportions.
        human = g.groupby("human")["count"].sum()
        vader = g.groupby("vader")["count"].sum()
        expected_pairs = int(human.dot(vader))
        denom = n * n - expected_pairs
        summary.append(
            dict(
                cohort=name,
                n=n,
                matches=matches,
                agreement=matches / n,
                expected_agreement=expected_pairs / (n * n),
                kappa=(matches * n - expected_pairs) / denom if denom else float("nan"),
            )
        )
    return pd.DataFrame(summary)
