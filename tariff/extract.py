"""Read numbered, saved stdout only. No cell evaluation or network access."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

ARCHIVE_DIGEST = "8336db66ecbe210a676508483ff4e2fc37dafc78566a723a5edd6e266378a7aa"
MEMBER = "project-group-21-main/dwproject.ipynb"


def parse_stream(text, count=100):
    """Allow a nested list inside a comment without turning it into extra rows."""
    lines = text.splitlines()
    if not lines or not re.search(rf"\bFetched {count}\b", lines[0]):
        raise ValueError("Unexpected saved-output heading")
    rows = []
    for line in lines[1:]:
        match = re.fullmatch(r"(\d+)\. (.*)", line)
        if match and int(match[1]) == len(rows) + 1:
            rows.append([match[2]])
        elif rows:
            rows[-1].append(line)
        elif line.strip():
            raise ValueError("Malformed first record")
    values = ["\n".join(row).strip() for row in rows]
    if len(values) != count or not all(values):
        raise ValueError("Missing or blank numbered records")
    return values


def read_archive(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ARCHIVE_DIGEST:
        raise ValueError("Archive differs from the reviewed Group 21 export")
    with ZipFile(path) as z:
        cells = json.loads(z.read(MEMBER))["cells"]
    frames = {}
    for number, cohort, heading in [
        (4, "history_news", "news articles"),
        (5, "history_reddit", "Reddit comments"),
    ]:
        out = cells[number]["outputs"][0]
        stream = "".join(out["text"])
        if out["output_type"] != "stream" or heading not in stream.splitlines()[0]:
            raise ValueError("Unexpected saved-output cell")
        values = parse_stream(stream)
        frames[cohort] = pd.DataFrame(
            {
                "record_id": [f"{heading[0].upper()}{i:03}" for i in range(1, 101)],
                "text": values,
                "date": "",
                "cohort": cohort,
            }
        )
    return frames


PACK_DIGEST = "f13d320ac84738eea18b24838e8b6a63de3e0d77233e9398a6595aa4bedd91f6"
PBS_URL = "https://www.pbs.org/video/tariffs-struckdown-1771627683/"


def read_pilots(root):
    """Read only the reviewed data members. Publisher transcript stays local."""
    pack = root / "Rutgers_Capstone_Evidence_With_Broadcast.zip"
    if hashlib.sha256(pack.read_bytes()).hexdigest() != PACK_DIGEST:
        raise ValueError("Evidence pack differs from reviewed version")
    with ZipFile(pack) as z:
        news = pd.read_csv(z.open("news.csv"), keep_default_na=False)
        speech = pd.DataFrame(json.loads(z.read("video_pilot.json")))
    if len(news) != 7 or news.url.nunique() != 7 or news.headline.nunique() != 7:
        raise ValueError("Invalid pilot headline count or uniqueness")
    news = news.rename(columns={"headline": "text"}).assign(
        record_id=[f"H{i}" for i in range(1, 8)],
        cohort="pilot_news",
        retrieved="unknown",
    )
    if speech[["start", "end"]].values.tolist() != [
        [189, 198],
        [199, 200],
        [201, 207],
        [208, 213],
        [214, 221],
    ]:
        raise ValueError("Unexpected speaker turn boundaries")
    turns = json.loads((root / "pbs_turns.json").read_text())
    if len(turns) != 5 or len(set(turns)) != 5:
        raise ValueError("Expected five distinct turns")
    broadcast = speech[["start", "end", "speaker", "theme"]].assign(
        text=turns,
        cohort="pilot_pbs",
        record_id=[f"B{i}" for i in range(1, 6)],
        date="2026-02-20",
        retrieved="2026-12-18",
        url=PBS_URL,
        outlet="PBS News Hour",
    )
    for d in (news, broadcast):
        name = d.cohort.iloc[0]
        d.to_csv(root / f"{name}.csv", index=False)
        d.to_parquet(root / f"{name}.parquet", index=False)
    return pd.concat([news, broadcast], ignore_index=True)[
        ["cohort", "record_id", "date", "retrieved", "outlet", "url"]
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "archive", type=Path, nargs="?", default=Path("local/inputs/group21.zip")
    )
    args = parser.parse_args()
    root = Path("local/inputs")
    root.mkdir(parents=True, exist_ok=True)
    for name, records in read_archive(args.archive).items():
        records.to_csv(root / f"{name}.csv", index=False)
        records.to_parquet(root / f"{name}.parquet", index=False)
        print(f"{name}: {len(records)} saved records")
    if (root / "pbs_turns.json").exists():
        sources = read_pilots(root)
        Path("results").mkdir(exist_ok=True)
        sources.to_csv("results/sources.csv", index=False)
        print("Loaded 7 publisher headlines and 5 PBS broadcast turns")
