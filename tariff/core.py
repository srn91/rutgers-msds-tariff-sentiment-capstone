"""Source-preserving text validation and numerical analysis."""

import re
from collections import Counter

import numpy as np
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

SIZES = {"history_news": 100, "history_reddit": 100, "pilot_news": 7, "pilot_pbs": 5}
NAMES = {
    "history_news": "Archived news",
    "history_reddit": "Archived Reddit",
    "pilot_news": "February news",
    "pilot_pbs": "PBS speech",
}
LABELS = ("negative", "neutral", "positive")
TERMS = ("tariff", "trade", "price", "tax", "market", "court", "economy", "china")
WORD = re.compile(r"[a-z]+")
SEED = 20260220
COLUMNS = [
    "cohort",
    "score",
    "clean_score",
    "words",
    "placeholder",
    "duplicate",
    "title_repeat",
]


def classify(score, *, strict=False):
    if not np.isfinite(score) or not -1 <= score <= 1:
        raise ValueError("Invalid compound score")
    if strict and abs(score) == 0.05:
        return "neutral"
    return "negative" if score <= -0.05 else "positive" if score >= 0.05 else "neutral"


def prepare(text):
    # Preserve the exact ordering of operations from the evidence pack.
    return re.sub(r"&[a-z]+;", "", re.sub(r"\s+", " ", text)).strip()


def clean(text):
    no_url = re.sub(r"http\S+", "", text)
    return " ".join(re.sub(r"[^\w\s]", "", no_url).lower().split())


def validate_source(d, name, manifest):
    if name not in SIZES or len(d) != SIZES[name] or not d.cohort.eq(name).all():
        raise ValueError("Unexpected source or record count")
    for field in ["record_id", "text"]:
        if d[field].isna().any() or d[field].str.strip().eq("").any():
            raise ValueError(f"Blank {field}")
    if d.record_id.str.strip().duplicated().any():
        raise ValueError("Repeated record ID")
    if name.startswith("history"):
        if not d.date.eq("").all():
            raise ValueError("Original dates unknown")
        return
    keys = ["record_id", "date", "retrieved", "outlet", "url"]
    if d.text.map(prepare).duplicated().any() or (
        name == "pilot_news" and d.url.duplicated().any()
    ):
        raise ValueError("Repeated news URL or pilot text")
    if d[keys].isna().any().any() or any(d[k].str.strip().eq("").any() for k in keys):
        raise ValueError("Missing pilot metadata")
    ref = manifest.loc[manifest.cohort.eq(name), keys]
    for col in ["date", "retrieved"]:
        pd.to_datetime(
            d.loc[d[col] != "unknown", col], format="%Y-%m-%d", errors="raise"
        )
    if (
        not d.date.between("2026-02-20", "2026-02-23").all()
        or ((d.retrieved != "unknown") & (d.date > d.retrieved)).any()
    ):
        raise ValueError("Date outside the observation window")
    if (
        not d[keys]
        .sort_values("record_id")
        .reset_index(drop=True)
        .equals(ref.sort_values("record_id").reset_index(drop=True))
    ):
        raise ValueError("Record metadata does not match the source register")


def features(d, name, vader):
    """Only emit numerical measurements and cohort codes for Git."""
    base = d.text.map(prepare)
    if base.eq("").any():
        raise ValueError("Empty text after minimal processing")
    placeholder = base.str.casefold().isin(["[deleted]", "[removed]"])
    dup = base.duplicated()
    title_repeat = (
        base.str.rsplit(" - ", n=1).str[0].str.casefold().duplicated()
        if name == "history_news"
        else pd.Series(False, index=d.index)
    )

    def score(text):
        return vader.polarity_scores(text)["compound"]

    out = pd.DataFrame(
        dict(
            cohort=d.cohort,
            score=base.map(score),
            clean_score=base.map(clean).map(score),
            words=base.str.split().str.len(),
            placeholder=placeholder,
            duplicate=dup,
            title_repeat=title_repeat,
        )
    )
    counts = Counter()
    for text in base:
        counts.update(WORD.findall(re.sub(r"http\S+", "", text).lower()))
    forms = {"economy": "economies", "tax": "taxes", "china": "china"}
    frequencies = [
        dict(
            cohort=name,
            term=t,
            count=sum(counts[w] for w in {t, forms.get(t, t + "s")}),
            tokens=counts.total(),
        )
        for t in TERMS
    ]
    return out, frequencies


def from_local(root, sources):
    frames, frequencies, keyed = [], [], []
    vader = SentimentIntensityAnalyzer()
    for name in SIZES:
        d = pd.read_csv(root / f"{name}.csv", keep_default_na=False, dtype=str)
        validate_source(d, name, sources)
        f, counts = features(d, name, vader)
        frames.append(f)
        frequencies.extend(counts)
        keyed.append(
            pd.concat(
                [d[["record_id", "text"]].assign(text=d.text.map(prepare)), f], axis=1
            )
        )
    private = pd.concat(keyed, ignore_index=True)
    if private.record_id.duplicated().any():
        raise ValueError("Record IDs must be globally unique")
    # Deterministic sorting removes source order, ID and all text.
    public = pd.concat(frames).sort_values(COLUMNS, ignore_index=True)
    return public, pd.DataFrame(frequencies), private


def verify_numeric(d):
    if list(d.columns) != COLUMNS or d.isna().any().any():
        raise ValueError("Invalid numeric schema or missing values")
    if d.cohort.value_counts().to_dict() != SIZES:
        raise ValueError("Source count mismatch")
    for field in ["score", "clean_score"]:
        d[field].map(classify)
    if (d.words <= 0).any() or not pd.api.types.is_integer_dtype(d.words):
        raise ValueError("Invalid word counts")
    if any(d[c].dtype != bool for c in COLUMNS[4:]):
        raise ValueError("Invalid flag type")
    if (d.title_repeat & ~d.cohort.eq("history_news")).any():
        raise ValueError("Only archived news has publisher suffixes")
    if d.loc[d.cohort.str.startswith("pilot"), COLUMNS[4:]].any().any():
        raise ValueError("Unexpected pilot exclusions")


def filtered(d):
    return d.loc[~(d.placeholder | d.duplicate | d.title_repeat)].copy()


def summarize(d):
    """Full archive, minimal processing and paired ablation by source."""
    verify_numeric(d)
    audits, dist, sensitivity, lengths, transitions = [], [], [], [], []
    for name in SIZES:
        src = d[d.cohort == name]
        group = src
        audits.append(
            dict(
                cohort=name,
                received=len(src),
                blanks=0,
                exact_extras=int(src.duplicate.sum()),
                placeholders=int(src.placeholder.sum()),
                repeated_titles=int(src.title_repeat.sum()),
                primary_n=len(group),
                filtered_n=len(filtered(src)),
                known_dates=0 if name.startswith("history") else len(src),
            )
        )
        for variant, frame, col in [
            ("primary", group, "score"),
            ("clean", group, "clean_score"),
            ("deduplicated", src[~src.duplicate], "score"),
            ("filtered", filtered(src), "score"),
        ]:
            scores = frame[col]
            counts = scores.map(classify).value_counts()
            row = dict(
                cohort=name,
                variant=variant,
                n=len(frame),
                mean=scores.mean(),
                sd=scores.std(),
                minimum=scores.min(),
                q1=scores.quantile(0.25),
                median=scores.median(),
                q3=scores.quantile(0.75),
                maximum=scores.max(),
            )
            for label in LABELS:
                row[label] = int(counts.get(label, 0))
                row[label + "_pct"] = 100 * row[label] / len(frame)
            dist.append(row)
        before, after = group.score.map(classify), group.clean_score.map(classify)
        diff = group.clean_score - group.score
        sensitivity.append(
            dict(
                cohort=name,
                n=len(group),
                changed=int(diff.ne(0).sum()),
                mean_delta=diff.mean(),
                median_delta=diff.median(),
                mean_abs_delta=diff.abs().mean(),
                max_abs_delta=diff.abs().max(),
                flips=int((before != after).sum()),
                flip_pct=100 * (before != after).mean(),
                endpoint_hits=int(group.score.abs().eq(0.05).sum()),
                clean_endpoint_hits=int(group.clean_score.abs().eq(0.05).sum()),
            )
        )
        for a in LABELS:
            for b in LABELS:
                transitions.append(
                    dict(
                        cohort=name,
                        primary=a,
                        clean=b,
                        count=int(((before == a) & (after == b)).sum()),
                    )
                )
        w, s = group.words, group.score
        lengths.append(
            dict(
                cohort=name,
                n=len(group),
                minimum=w.min(),
                q1=w.quantile(0.25),
                median=w.median(),
                mean=w.mean(),
                q3=w.quantile(0.75),
                maximum=w.max(),
                pearson=w.corr(s),
                spearman=w.rank().corr(s.rank()),
                spearman_absolute=w.rank().corr(s.abs().rank()),
            )
        )
    return {
        key: pd.DataFrame(rows)
        for key, rows in [
            ("audit", audits),
            ("distributions", dist),
            ("preprocessing", sensitivity),
            ("transitions", transitions),
            ("length", lengths),
        ]
    }


def length_balance(d):
    """Give both archives identical weights at each shared whitespace-token count."""
    verify_numeric(d)
    history = d[d.cohort.isin(["history_news", "history_reddit"])]
    rows = []
    for variant, panel in [("primary", history), ("filtered", filtered(history))]:
        grouped = (
            panel.assign(nonneutral=panel.score.abs().ge(0.05))
            .groupby(["words", "cohort"])
            .nonneutral.agg(["size", "mean"])
            .unstack("cohort")
            .dropna()
        )
        if grouped.empty:
            raise ValueError("No shared lengths")
        # Within a word count, every record from that source contributes equally.
        # The smaller frequency sets the stratum's weight in both sources.
        mass = grouped["size"].min(axis=1)
        weights = mass / mass.sum()
        shares = 100 * grouped["mean"].mul(weights, axis=0).sum()
        rows.append(
            dict(
                variant=variant,
                shared_lengths=len(grouped),
                news_rows=int(grouped["size"].history_news.sum()),
                reddit_rows=int(grouped["size"].history_reddit.sum()),
                overlap_weight=int(mass.sum()),
                news_pct=shares.history_news,
                reddit_pct=shares.history_reddit,
                gap_pp=shares.history_reddit - shares.history_news,
            )
        )
    return pd.DataFrame(rows)


def contrast(d, draws=10000):
    """Historical only. Independence is a sensitivity assumption, not a sampling fact."""
    rng = np.random.default_rng(SEED)
    news, reddit = [
        d[d.cohort == name].score.to_numpy()
        for name in ("history_news", "history_reddit")
    ]
    boot = [rng.choice(x, size=(draws, len(x)), replace=True) for x in (news, reddit)]
    results = []
    for metric, fun in [
        ("mean_compound", lambda a: a.mean(axis=-1)),
        ("negative_pct", lambda a: 100 * (a <= -0.05).mean(axis=-1)),
        ("nonneutral_pct", lambda a: 100 * (abs(a) >= 0.05).mean(axis=-1)),
        ("positive_pct", lambda a: 100 * (a >= 0.05).mean(axis=-1)),
    ]:
        point = fun(reddit) - fun(news)
        lo, hi = np.quantile(fun(boot[1]) - fun(boot[0]), [0.025, 0.975])
        results.append(
            dict(
                metric=metric,
                reddit_minus_news=point,
                p025=lo,
                p975=hi,
                draws=draws,
                seed=SEED,
            )
        )
    return pd.DataFrame(results)
