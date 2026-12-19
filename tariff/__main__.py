"""Rebuild from the numerical snapshot or approved, local inputs."""

import argparse
from pathlib import Path

import pandas as pd

from .core import (
    SIZES,
    TERMS,
    classify,
    contrast,
    from_local,
    length_balance,
    summarize,
)
from .evaluation import blind_sample, evaluate, summarize_confusion
from .events import (
    event_tables,
    load_news,
    replay,
    score_news,
    linked_news,
    check_reference,
    news_comparison,
)
from .sensitivity import archive_views, publisher_blocks, publisher_sensitivity
from .explorer import render_explorer
from .linkage import audit_links, validate_counts
from .plots import render, render_events, render_comparisons
from .reconcile import check_evidence
from .run_audit import audit_run, validate_flow


def save(frame, stem):
    stem.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(stem.with_suffix(".csv"), index=False, float_format="%.12g")
    frame.to_parquet(stem.with_suffix(".parquet"), index=False)


def build(local=False, labels=None, output=Path("."), capture=None, matched_run=None):
    if matched_run is not None and capture is None:
        raise ValueError("Use --capture with --matched-run to check thread assignments")
    if capture is not None:
        news = load_news(capture)
        audit, detail = audit_links(news, capture)
        validate_counts(audit)
        events = event_tables(*score_news(news))
        blocks = publisher_blocks(news)
        reference = linked_news(news, detail)
        save(detail, Path("local/derived/thread_audit"))
    else:
        events = replay()
        blocks = pd.read_parquet("results/publisher_blocks.parquet")
        reference = pd.read_parquet("results/headline_reference.parquet")
        audit = validate_counts(pd.read_parquet("results/link_audit.parquet"))
    if matched_run is not None:
        flow = audit_run(matched_run, detail, capture)
    else:
        flow = validate_flow(pd.read_parquet("results/run_screen.parquet"))
    print(
        "Private export screening checks"
        if matched_run
        else "Aggregate screening replay"
    )
    print(flow.to_string(index=False))
    check_reference(reference, events["event_scores"], flow)
    root = Path("local/inputs")
    register = pd.read_csv("results/sources.csv", dtype=str)
    if local:
        data, counts, private = from_local(root, register)
        check_evidence(root, private, summarize(data))
        sheet, key = blind_sample(private)
        if labels is None:
            labels = Path("local/deliverables/Human_Labeling.csv")
        if not labels.is_file():
            raise FileNotFoundError(
                "Local evaluation needs the completed blind CSV. Use --labels or replay without --local."
            )
        answer = pd.read_csv(labels, keep_default_na=False, dtype=str)
        agreement, matrix = evaluate(answer, sheet, key)
        save(agreement, Path("local/evaluation/agreement"))
        save(matrix, Path("local/evaluation/confusion"))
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
        matrix = pd.read_parquet("results/confusion.parquet")
        agreement = summarize_confusion(matrix)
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
    print(agreement.to_string(index=False))
    print(matrix.pivot(index=["cohort", "human"], columns="vader", values="count"))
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
        agreement=agreement,
        confusion=matrix,
        measurements=data,
        terms=counts,
        sources=register,
        pilots=pilot,
        contrast=contrast(data),
        length_balance=length_balance(data),
        run_screen=flow,
    )
    tables.update(
        events,
        link_audit=audit,
        headline_reference=reference,
        news_comparison=news_comparison(reference, events["event_scores"]),
    )
    tables.update(
        archive_views=archive_views(data),
        publisher_blocks=blocks,
        publisher_sensitivity=publisher_sensitivity(
            blocks, events["event_scores"], events["event_screen"]
        ),
    )
    render_explorer(tables["archive_views"], output / "report/explorer.html")
    for name, table in tables.items():
        save(table, output / "results" / name)
    render(data, tables, output / "figures")
    render_events(tables, output / "figures")
    render_comparisons(tables, output / "figures")
    print("Event news re-scored" if capture else "Event news replay")
    print(tables["event_screen"].to_string(index=False))
    print(audit.to_string(index=False))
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
    parser.add_argument(
        "--capture",
        type=Path,
        help="Private data folder containing raw/ and metadata/. Score news and check thread metadata only.",
    )
    parser.add_argument(
        "--matched-run",
        type=Path,
        help="Verify one local score export with --capture. Only screening counts are shared.",
    )
    args = parser.parse_args()
    build(args.local, args.labels, args.output, args.capture, args.matched_run)
