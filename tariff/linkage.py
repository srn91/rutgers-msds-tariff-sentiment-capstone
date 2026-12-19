"""Local provenance check only. Never read comment bodies or score Reddit records."""

from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

from .events import key, read_pair, screen

DOMAINS = {
    "AP News": "apnews.com",
    "BBC": "bbc.com",
    "Time Magazine": "time.com",
    "Reuters": "reuters.com",
    "MPR News": "mprnews.org",
    "PBS": "pbs.org",
    "ABC News - Breaking News, Latest News and Videos": "abcnews.com",
}
META_FOLDER = "api_20261219T024656711109Z"
META_DIGEST = "96b37192f179eb346f141109ff30cc069ba8895dfc6da130bd095bd497ddc5eb"
FIELDS = [
    "record_id",
    "submission_id",
    "submission_title",
    "subreddit",
    "created_utc",
    "search_query",
    "time_filter",
    "retrieval_timestamp_utc",
    "source_platform",
]
TIERS = ("same_outlet", "timing_flag", "other_outlet", "outside_window")


def utc(s):
    values = pd.to_datetime(s, format="mixed", utc=True, errors="raise")
    if values.isna().any():
        raise ValueError("Missing timestamp")
    return values


def check_links(news, raw, meta):
    if (
        len(raw) != 726
        or raw.record_id.duplicated().any()
        or raw.submission_id.nunique() != 46
        or not raw.search_query.eq("US tariffs OR Trump tariffs").all()
        or not raw.source_platform.eq("reddit").all()
        or not raw.time_filter.eq("month").all()
    ):
        raise ValueError("Unexpected source or sampling frame")
    if (utc(raw.created_utc) > utc(raw.retrieval_timestamp_utc)).any():
        raise ValueError("Comment timestamp after capture")
    posts = (
        raw[["submission_id", "submission_title", "subreddit"]].drop_duplicates().copy()
    )
    if posts.submission_id.duplicated().any():
        raise ValueError("Inconsistent post metadata")
    posts["key"] = posts.submission_title.map(key)
    hits = posts[posts.key.isin(news.key)]
    if (
        len(hits) != 11
        or hits.key.nunique() != 7
        or len(meta) != 11
        or meta.submission_id.duplicated().any()
        or set(hits.submission_id) != set(meta.submission_id)
    ):
        raise ValueError("Incomplete or unexpected title linkage")
    linked = hits.merge(
        meta, on=["submission_id", "subreddit"], how="left", validate="one_to_one"
    )
    if (
        not linked.status.eq("external_link").all()
        or not linked.permalink_source.eq("reddit").all()
    ):
        raise ValueError("Require the complete API metadata pair")
    articles = news[news.key.isin(hits.key)][["key", "publisher", "published", "url"]]
    linked = linked.merge(articles, on="key", validate="many_to_one")
    if not linked.candidate_google_news_url.eq(linked.url).all():
        raise ValueError("Headline and feed URL disagree")
    linked["posted"] = utc(linked.submission_created_utc)
    if (linked.posted > utc(linked.metadata_retrieved_utc)).any():
        raise ValueError("Submission after metadata retrieval")
    first = utc(raw.created_utc).groupby(raw.submission_id).min()
    if (linked.posted > linked.submission_id.map(first)).any():
        raise ValueError("Comment predates submission")
    hosts = []
    for r in linked.itertuples():
        perm = urlsplit(r.permalink)
        article = urlsplit(r.linked_url)
        if (
            perm.scheme != "https"
            or perm.hostname != "www.reddit.com"
            or not perm.path.startswith(f"/r/{r.subreddit}/comments/{r.submission_id}/")
            or article.scheme not in ("http", "https")
            or not article.hostname
            or article.username
            or r.publisher not in DOMAINS
        ):
            raise ValueError("Invalid source URL or unknown outlet")
        hosts.append(article.hostname.removeprefix("www."))
    linked["same_host"] = linked.publisher.map(DOMAINS).eq(hosts)
    linked["lag_days"] = (
        linked.posted.dt.normalize() - linked.published.dt.normalize()
    ).dt.days
    linked["feed_later"] = linked.posted < linked.published
    linked["tier"] = "other_outlet"
    linked.loc[linked.same_host, "tier"] = "same_outlet"
    linked.loc[linked.feed_later, "tier"] = "timing_flag"
    linked.loc[~linked.lag_days.between(0, 1), "tier"] = "outside_window"
    panels, _ = screen(news)
    linked["panel"] = linked.key.map(
        panels.drop_duplicates("key").set_index("key").event
    ).fillna("outside")
    if not linked.panel.eq("outside").eq(linked.tier.eq("outside_window")).all():
        raise ValueError("Revisit event eligibility for these links")
    return linked


def audit_links(news, base):
    base = Path(base)
    raw = read_pair(base / "raw" / "reddit_tariffs_raw_20261219", FIELDS)
    stem = base / "metadata" / META_FOLDER / "reddit_threads"
    if sha256(stem.with_suffix(".csv").read_bytes()).hexdigest() != META_DIGEST:
        raise ValueError("The reviewed article links changed. Recheck the publishers.")
    meta = read_pair(stem)
    links = check_links(news, raw, meta)
    rows = []
    for tier in TIERS:
        d = links[links.tier == tier]
        rows.append(
            dict(
                check=tier,
                threads=len(d),
                titles=d.key.nunique(),
                same_outlet=int(d.same_host.sum()),
                proposal=int(d.panel.eq("proposal").sum()),
                vietnam=int(d.panel.eq("vietnam").sum()),
            )
        )
    return pd.DataFrame(rows), links[
        [
            "submission_id",
            "url",
            "linked_url",
            "permalink",
            "published",
            "posted",
            "lag_days",
            "same_host",
            "feed_later",
            "panel",
            "tier",
        ]
    ].sort_values("posted", ignore_index=True)


def validate_counts(t):
    if (
        list(t.check) != list(TIERS)
        or (t.iloc[:, 1:] < 0).any().any()
        or t.threads.sum() != 11
        or t.titles.sum() != 7
        or t.same_outlet.sum() != 6
        or t.proposal.sum() != 5
        or t.vietnam.sum() != 3
        or not (t.titles <= t.threads).all()
        or not (t.same_outlet <= t.threads).all()
        or not (t.proposal + t.vietnam)
        .eq(t.threads.where(t.check != "outside_window", 0))
        .all()
    ):
        raise ValueError("Invalid metadata audit totals")
    return t
