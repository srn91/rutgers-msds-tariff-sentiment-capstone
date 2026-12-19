"""Two separate news windows. Only screened Google News titles enter VADER."""

from hashlib import sha256
import html
from pathlib import Path
import re
import unicodedata

import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from .core import LABELS, classify, clean, prepare

NEWS_DIGEST = "0015882035cfab2c9fb20099a3af53367e8026a87f233c985d722aae7ce1f166"
WINDOWS = {
    "proposal": (
        "2026-11-25",
        "2026-11-26",
        r"\btariffs?\b",
        r"\b(china|eu|european union|brazil|14|partners?|capacity|countries|factories)\b",
    ),
    "vietnam": (
        "2026-12-14",
        "2026-12-15",
        r"\bvietnam\b",
        r"\b(tariffs?|trade deal)\b",
    ),
}
NAMES = {"proposal": "Multi-partner proposal", "vietnam": "U.S.–Vietnam deal"}


def read_pair(stem, columns=None):
    a = pd.read_csv(
        stem.with_suffix(".csv"),
        usecols=columns,
        dtype=str,
        keep_default_na=False,
        skip_blank_lines=False,
    )
    b = pd.read_parquet(stem.with_suffix(".parquet"), columns=columns)
    if set(a.columns) != set(b.columns) or not a.equals(b[a.columns].astype(str)):
        raise ValueError("Source CSV and Parquet disagree")
    if b.isna().any().any() or any(a[c].str.strip().eq("").any() for c in a):
        raise ValueError("Missing source value")
    return a


def key(t):
    return " ".join(unicodedata.normalize("NFKC", html.unescape(t)).casefold().split())


def load_news(base):
    stem = Path(base) / "raw" / "news_tariffs_raw_20261219"
    if sha256(stem.with_suffix(".csv").read_bytes()).hexdigest() != NEWS_DIGEST:
        raise ValueError("News capture changed. Review the screen before scoring.")
    return validate_news(read_pair(stem))


def validate_news(d):
    d = d.copy()
    if len(d) != 100 or d.record_id.duplicated().any() or d.url.duplicated().any():
        raise ValueError("News count or key mismatch")
    for col, expected in [
        ("source_platform", "google_news"),
        ("period_filter", "30d"),
        ("search_query", "US tariffs"),
    ]:
        if not d[col].eq(expected).all():
            raise ValueError("Unexpected news sampling frame")
    if not d.url.str.startswith("https://news.google.com/rss/").all():
        raise ValueError("Unexpected feed link")
    d["published"] = pd.to_datetime(d.published_date, utc=True, format="mixed")
    captured = pd.to_datetime(d.retrieval_timestamp_utc, utc=True, format="mixed")
    if (
        captured.nunique() != 1
        or not (captured - d.published)
        .between(pd.Timedelta(0), pd.Timedelta(days=30))
        .all()
    ):
        raise ValueError("Invalid publication window")
    d["day"] = d.published.dt.strftime("%Y-%m-%d")
    d["title"] = [
        t.removesuffix(" - " + p).strip() for t, p in zip(d.text, d.publisher)
    ]
    if d.title.map(prepare).eq("").any() or d.title.eq(d.text).any():
        raise ValueError("Missing headline or publisher suffix")
    d["key"] = d.title.map(key)
    return d


def screen(news):
    """Apply title rules before scoring. Keep the earliest feed copy, then URL order."""
    selected, audit = [], []
    for event, (start, end, first, second) in WINDOWS.items():
        window = news[news.day.between(start, end)]
        hits = window.loc[
            window.key.map(lambda s: bool(re.search(first, s) and re.search(second, s)))
        ]
        hits = hits.sort_values(["published", "url"]).copy()
        hits["repeat"] = hits.key.duplicated()
        hits["event"] = event
        keep = hits[~hits.repeat]
        audit.append(
            dict(
                event=event,
                start=start,
                end=end,
                in_window=len(window),
                off_topic=len(window) - len(hits),
                title_extras=int(hits.repeat.sum()),
                retained=len(keep),
                publishers=keep.publisher.nunique(),
            )
        )
        selected.append(hits)
    return pd.concat(selected, ignore_index=True), pd.DataFrame(audit)


def score_news(news):
    selected, audit = screen(news)
    if not selected.source_platform.eq("google_news").all():
        raise ValueError("Only news titles may enter event scoring")
    vader = SentimentIntensityAnalyzer()
    texts = selected.title.map(prepare)
    stripped = texts.map(clean)
    if texts.eq("").any() or stripped.eq("").any():
        raise ValueError("Empty scored input")

    def compound(s):
        return vader.polarity_scores(s)["compound"]

    scores = selected[["event", "repeat"]].assign(
        words=texts.str.split().str.len(),
        score=texts.map(compound),
        clean_score=stripped.map(compound),
    )
    return scores.sort_values(list(scores), ignore_index=True), audit


def strict(x):
    return classify(x, strict=True)


def event_tables(scores, audit):
    if (
        list(scores) != ["event", "repeat", "words", "score", "clean_score"]
        or scores.isna().any().any()
    ):
        raise ValueError("Unexpected measurement schema")
    if (
        scores.repeat.dtype != bool
        or not pd.api.types.is_integer_dtype(scores.words)
        or (scores.words < 1).any()
        or set(scores.event) != set(WINDOWS)
        or list(audit.event) != list(WINDOWS)
    ):
        raise ValueError("Invalid event measurements")
    rows, transitions = [], []
    for a in audit.itertuples():
        g = scores[scores.event == a.event]
        d = g[~g.repeat]
        if (
            (a.start, a.end) != WINDOWS[a.event][:2]
            or len(g) + a.off_topic != a.in_window
            or len(d) != a.retained
            or len(g) - len(d) != a.title_extras
            or not 0 < a.publishers <= len(d)
            or a.off_topic < 0
        ):
            raise ValueError("Event screening totals do not reconcile")
        for variant, f in [("unique", d), ("with_repeats", g)]:
            x, y, w = f.score, f.clean_score, f.words
            before, after = x.map(strict), y.map(strict)
            changes = y - x
            row = dict(
                event=a.event,
                variant=variant,
                n=len(f),
                mean=x.mean(),
                median=x.median(),
                sd=x.std(),
                minimum=x.min(),
                q1=x.quantile(0.25),
                q3=x.quantile(0.75),
                maximum=x.max(),
                clean_mean=y.mean(),
                changed=int(changes.ne(0).sum()),
                flips=int((before != after).sum()),
                delta=changes.mean(),
                mean_abs_delta=changes.abs().mean(),
                endpoints=int(x.abs().eq(0.05).sum() + y.abs().eq(0.05).sum()),
                min_words=w.min(),
                q1_words=w.quantile(0.25),
                median_words=w.median(),
                q3_words=w.quantile(0.75),
                max_words=w.max(),
                mean_words=w.mean(),
                pearson=w.corr(x),
                spearman=w.rank().corr(x.rank()),
                spearman_absolute=w.rank().corr(x.abs().rank()),
            )
            for label in LABELS:
                row[label] = int(before.eq(label).sum())
                row[label + "_pct"] = 100 * row[label] / len(f)
                row["clean_" + label] = int(after.eq(label).sum())
                if variant == "unique":
                    for dest in LABELS:
                        transitions.append(
                            dict(
                                event=a.event,
                                primary=label,
                                clean=dest,
                                count=int((before.eq(label) & after.eq(dest)).sum()),
                            )
                        )
            rows.append(row)
    return dict(
        event_scores=scores,
        event_screen=audit,
        event_summary=pd.DataFrame(rows),
        event_transitions=pd.DataFrame(transitions),
    )


def replay():
    return event_tables(
        *(
            pd.read_parquet(f"results/event_{name}.parquet")
            for name in ["scores", "screen"]
        )
    )


def linked_news(news, links):
    """Score one publisher title per eligible feed URL. No comment outcomes are used."""
    sample, _ = screen(news)
    eligible = links.loc[
        links.tier.isin(["same_outlet", "other_outlet"]), ["panel", "url", "tier"]
    ].drop_duplicates()
    if eligible.url.duplicated().any() or len(eligible) != 4:
        raise ValueError("Expected four distinct stories with consistent link types")
    selected = eligible.merge(
        sample.loc[~sample.repeat], on="url", how="left", validate="one_to_one"
    )
    if (
        not selected.panel.eq(selected.event).all()
        or not selected.source_platform.eq("google_news").all()
    ):
        raise ValueError("A linked URL is absent from its screened news window")
    # Only the publisher name, day, sample category and numerical results leave this step.
    vader = SentimentIntensityAnalyzer()
    rows = []
    for r in selected.itertuples():
        text = prepare(r.title)
        score = vader.polarity_scores(text)["compound"]
        stripped = vader.polarity_scores(clean(text))["compound"]
        rows.append(
            dict(
                panel=r.panel,
                day=r.day,
                outlet=r.publisher.split(" - ")[0].replace("Time Magazine", "TIME"),
                match_type="direct" if r.tier == "same_outlet" else "syndicated",
                words=len(text.split()),
                score=score,
                clean_score=stripped,
                label=strict(score),
                clean_label=strict(stripped),
            )
        )
    return pd.DataFrame(rows).sort_values(["day", "outlet"], ignore_index=True)


def check_reference(ref, scores, flow):
    """Reconcile the public reference to the private screening counts and wider news samples."""
    cols = [
        "panel",
        "day",
        "outlet",
        "match_type",
        "words",
        "score",
        "clean_score",
        "label",
        "clean_label",
    ]
    if (
        list(ref) != cols
        or len(ref) != 4
        or ref.isna().any().any()
        or ref.duplicated(["day", "outlet"]).any()
    ):
        raise ValueError("Invalid headline reference")
    expected = {
        ("proposal", "2026-11-25", "AP News", "direct"),
        ("proposal", "2026-11-26", "MPR News", "syndicated"),
        ("proposal", "2026-11-26", "TIME", "direct"),
        ("vietnam", "2026-12-14", "ABC News", "syndicated"),
    }
    if set(ref[cols[:4]].itertuples(index=False, name=None)) != expected:
        raise ValueError("Review headline provenance")
    keys = ["panel", "match_type"]
    if ref.groupby(keys).size().to_dict() != flow.set_index(keys).stories.to_dict():
        raise ValueError("Story counts disagree with the screening audit")
    for prefix in ["", "clean_"]:
        if not ref[prefix + "score"].map(strict).eq(ref[prefix + "label"]).all():
            raise ValueError("Headline classification changed")
    features = ["event", "words", "score", "clean_score"]
    available = scores.loc[~scores.repeat].groupby(features).size()
    used = ref.rename(columns={"panel": "event"}).groupby(features).size()
    if not used.le(available.reindex(used.index, fill_value=0)).all():
        raise ValueError("Reference scores absent from wider news sample")
    return ref


def news_comparison(reference, scores):
    """Partition unique news within each event, subtracting each linked title once."""
    keys = ["event", "words", "score", "clean_score"]
    pool = scores.loc[~scores.repeat, keys].copy()
    linked = reference.rename(columns={"panel": "event"})[keys].copy()
    # Different titles can have identical numeric features. The private join already
    # established identity by URL. Only multiplicity is needed for numerical replay.
    for group in (pool, linked):
        group["instance"] = group.groupby(keys).cumcount()
    tagged = pool.merge(
        linked,
        on=keys + ["instance"],
        how="outer",
        indicator=True,
        validate="one_to_one",
    )
    if (tagged._merge == "right_only").any():
        raise ValueError("Headline scores must be a subset of unique news measurements")
    rows = []
    for event in WINDOWS:
        for name, condition in [("linked", "both"), ("remaining", "left_only")]:
            g = tagged.loc[(tagged.event == event) & (tagged._merge == condition)]
            if g.empty:
                raise ValueError("Empty news partition")
            labels = g.score.map(strict)
            rows.append(
                dict(
                    event=event,
                    group=name,
                    n=len(g),
                    **{k: int(labels.eq(k).sum()) for k in LABELS},
                    mean=g.score.mean(),
                    median=g.score.median(),
                    clean_mean=g.clean_score.mean(),
                    flips=int(labels.ne(g.clean_score.map(strict)).sum()),
                )
            )
    return pd.DataFrame(rows)
