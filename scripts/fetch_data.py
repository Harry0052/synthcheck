"""Extract only public state-level CMS Medicare enrollment totals.

Run with --source if you already downloaded the immutable linked distribution.
The 207-MiB source is streamed to a temporary file, checked, and never committed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import tempfile
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    "https://data.cms.gov/sites/default/files/2026-11/"
    "8c142282-f324-449e-8002-cd9ee6fadc95/Medicare%20Monthly%20Enrollment%20Data_August%202026.csv"
)
SOURCE_SHA256 = "d838710e40aae5a56d8de9c831a53bc9f619104f3db1eb1a5a00389329374689"
SOURCE_BYTES = 217145420
STATES = set(
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO "
    "MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
)
PERIODS = {"2016-03", "2025-03", "2026-03"}
HEADER = ["period", "state", "total", "medicare_advantage_and_other"]
INTEGER = re.compile(r"[0-9]+(?:\.0+)?")


def verify(path: Path) -> None:
    if path.stat().st_size != SOURCE_BYTES:
        raise ValueError("CMS source size mismatch")
    with path.open("rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != SOURCE_SHA256:
            raise ValueError("CMS source checksum mismatch")


def count(raw: str) -> int:
    if not INTEGER.fullmatch(raw):
        raise ValueError(f"Required state total missing, suppressed or not integral: {raw!r}")
    return int(Decimal(raw))


def extract(source: Path, output: Path) -> None:
    verify(source)
    results: dict[tuple[str, str], tuple[int, int]] = {}
    with source.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            if row["MONTH"] != "March" or row["BENE_GEO_LVL"] != "State":
                continue
            period, state = f"{row['YEAR']}-03", row["BENE_STATE_ABRVTN"]
            if period not in PERIODS or state not in STATES:
                continue
            key = (period, state)
            total = count(row["TOT_BENES"])
            enrolled = count(row["MA_AND_OTH_BENES"])
            if key in results or not 0 <= enrolled <= total or not total:
                raise ValueError(f"Unexpected aggregate: {key}")
            results[key] = (total, enrolled)
    if set(results) != {(period, state) for period in PERIODS for state in STATES}:
        raise ValueError("Missing required state/period aggregates")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows((*key, *counts) for key, counts in sorted(results.items()))


def download(output: Path) -> None:
    with tempfile.TemporaryDirectory() as temp:
        source = Path(temp) / "cms.csv"
        with urlopen(SOURCE, timeout=60) as response, source.open("wb") as handle:
            while block := response.read(1024 * 1024):
                if handle.tell() + len(block) > SOURCE_BYTES:
                    raise ValueError("CMS source exceeded its pinned size")
                handle.write(block)
        extract(source, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "demo/data/cms-state-enrollment.csv")
    args = parser.parse_args()
    if args.source:
        extract(args.source, args.output)
    else:
        download(args.output)
