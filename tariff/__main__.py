"""Rebuild from the numerical snapshot or approved, local inputs."""

import argparse
from pathlib import Path

import pandas as pd

from .core import SIZES, TERMS, classify, contrast, from_local, summarize
from .evaluation import blind_sample, evaluate, validate_sheet
from .plots import render
from .reconcile import check_evidence


def save(frame, stem):
    stem.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(stem.with_suffix(".csv"), index=False, float_format="%.12g")
    frame.to_parquet(stem.with_suffix(".parquet"), index=False)


def build(local=False, labels=None, output=Path(".")):
    root = Path("local/inputs")
    register = pd.read_csv("results/sources.csv", dtype=str)
    if local:
        data, counts, private = from_local(root, register)
        check_evidence(root, private, summarize(data))
        sheet, key = blind_sample(private)
        original = root / "Human_Labeling.csv"
        if not labels and original.exists():
            candidate = pd.read_csv(original, keep_default_na=False, dtype=str)
            verified = validate_sheet(candidate, sheet, require_labels=False)
            if verified.human_label.ne("").all():
                labels = original
            else:
                print(
                    "Verified all 20 original blind IDs, sources and texts. 0 labels filled."
                )
        if labels:
            answer = pd.read_csv(labels, keep_default_na=False, dtype=str)
            agreement, matrix = evaluate(answer, sheet, key)
            save(agreement, Path("local/evaluation/agreement"))
            save(matrix, Path("local/evaluation/confusion"))
            print(agreement.to_string(index=False))
            print(
                matrix.pivot(index=["cohort", "human"], columns="vader", values="count")
            )
        dest = Path("local/deliverables")
        dest.mkdir(exist_ok=True, parents=True)
        # Leave existing work untouched if the user has begun labeling.
        if not (dest / "Human_Labeling.csv").exists():
            sheet.to_csv(dest / "Human_Labeling.csv", index=False)
        save(private, Path("local/derived/scored"))
        pilot = register.merge(
            private[["record_id", "words", "score", "clean_score"]],
            on="record_id",
            validate="one_to_one",
            how="left",
        )
        pilot["label"] = pilot.score.map(classify)
        turns = pd.read_csv(root / "pilot_pbs.csv").set_index("record_id")
        pilot["role"] = pilot.record_id.map(turns.speaker.str.lower()).fillna(
            "headline"
        )
        counts["per_1000"] = counts["count"] * 1000 / counts.tokens
    else:
        if labels:
            raise ValueError("Blind evaluation requires --local")
        data = pd.read_parquet("results/measurements.parquet")
        counts = pd.read_parquet("results/terms.parquet")
        pilot = pd.read_parquet("results/pilots.parquet")
        pd.testing.assert_frame_equal(pilot[register.columns], register)
    if not pilot.score.map(classify).eq(pilot.label).all():
        raise ValueError("Incorrect pilot classification")
    fields = ["cohort", "words", "score", "clean_score"]
    pilots = data.loc[data.cohort.str.startswith("pilot"), fields]
    pd.testing.assert_frame_equal(
        pilot[fields].sort_values(fields, ignore_index=True),
        pilots.sort_values(fields, ignore_index=True),
    )
    if not labels:
        print("Human evaluation pending. No agreement or confusion matrix estimated.")
    if (
        set(counts.term) != set(TERMS)
        or set(counts.cohort) != set(SIZES)
        or counts.duplicated(["cohort", "term"]).any()
        or len(counts) != len(SIZES) * len(TERMS)
        or (counts.tokens <= 0).any()
        or (counts["count"] < 0).any()
        or not (counts.per_1000 == counts["count"] * 1000 / counts.tokens).all()
    ):
        raise ValueError("Invalid vocabulary or counts")
    tables = summarize(data)
    tables.update(
        measurements=data,
        terms=counts,
        sources=register,
        pilots=pilot,
        contrast=contrast(data),
    )
    for name, table in tables.items():
        save(table, output / "results" / name)
    render(data, tables, output / "figures")
    print("Local VADER re-score" if local else "Replay of text-free measurements")
    print(tables["audit"].to_string(index=False))
    return tables


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--local", action="store_true", help="Validate and score local private inputs"
    )
    parser.add_argument(
        "--labels", type=Path, help="Completed blind CSV, with --local only"
    )
    parser.add_argument("--output", type=Path, default=Path("."))
    args = parser.parse_args()
    build(args.local, args.labels, args.output)
