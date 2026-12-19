"""A self-contained comparison for the historical archive. Only numeric summaries leave Python."""

import json
from pathlib import Path


def render_explorer(views, output):
    metrics = [
        "n",
        "negative_pct",
        "neutral_pct",
        "positive_pct",
        "mean",
        "nonneutral_pct",
    ]
    data = {}
    for (selection, lengths, method), frame in views.groupby(
        ["selection", "lengths", "method"]
    ):
        rows = frame.set_index("cohort").loc[
            ["history_news", "history_reddit"], metrics
        ]
        if len(rows) != 2 or rows.isna().any().any():
            raise ValueError("Expected two complete source rows")
        data["/".join([selection, lengths, method])] = rows.round(9).to_numpy().tolist()
    if len(data) != 12:
        raise ValueError("Missing sensitivity view")
    document = Path(__file__).with_name("explorer.template").read_text(encoding="utf8")
    payload = json.dumps(data, allow_nan=False, sort_keys=True, separators=(",", ":"))
    if "<" in payload or ">" in payload:
        raise ValueError("Unexpected markup in summaries")
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(document.replace("BACKING_VALUES", payload), encoding="utf8")
