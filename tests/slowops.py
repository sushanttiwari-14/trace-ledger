"""Prepare an external benchmark without importing any application code."""

import argparse
import csv
import hashlib
import io
import json
import struct
import zlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

URL = "https://zenodo.org/records/14364858/files/SlowOps.zip"
PARTS = {
    "0-1048575": "cbbec289a5d0f0d91beb05ca13b153771b3c68eb4b7e9fa89b44754957cff9bb",
    "1387333812-1394192193": "62d33259cf355a61cba25d41498fdcc5e88295b0936d9a9b48b9095f047dcfce",
}


def fetch(interval):
    with urlopen(
        Request(URL, headers={"Range": "bytes=" + interval}), timeout=90
    ) as response:
        if response.status != 206:
            raise ValueError("Expected a ZIP range")
        data = response.read(7000000)
    if hashlib.sha256(data).hexdigest() != PARTS[interval]:
        raise ValueError("Unexpected SlowOps archive version")
    return data


def members(data):
    # Pinned ZIP local records, excluding directory entries and partial tails.
    remaining = memoryview(data)
    while len(remaining) >= 30:
        header = struct.unpack_from("<I5H3I2H", remaining)
        if header[0] != 0x04034B50 or header[2]:
            raise ValueError("Unsupported local record")
        size = header[7]
        remaining = remaining[30 + header[-2] + header[-1] :]
        if size > len(remaining):
            break
        if size:
            yield zlib.decompress(remaining[:size], -15)
        remaining = remaining[size:]


def prepare(out):
    archive, state = map(fetch, PARTS)
    weeks = [[] for _ in range(4)]
    ids = set()
    for raw in members(archive):
        event = json.loads(raw)
        time = datetime.fromtimestamp(int(event["timestamp"]) / 1000, timezone.utc)
        week = (time.date() - datetime(2022, 6, 20).date()).days // 7
        if week not in range(4):
            continue
        rid = str(event["id"])
        ids.add(rid)
        lines = [
            f"=== report {rid} ===",
            f"time: {time.isoformat()}",
            "release: unknown",
            "device: unknown",
            "crashed: no",
            "",
            *event["errors"],
        ]
        lines.extend(
            f"    at {frame['name']}(Unknown Source)" for frame in event["elements"]
        )
        weeks[week].append((time, rid, "\n".join(lines) + "\n\n"))
    labels = {
        row["rid"]: row["iid"]
        for row in csv.DictReader(io.StringIO(next(members(state)).decode()))
        if row["rid"] in ids
    }
    if labels.keys() != ids or sum(map(len, weeks)) != len(ids):
        raise ValueError("Missing or duplicate report IDs")
    out.mkdir(parents=True, exist_ok=False)
    for index, events in enumerate(weeks, 1):
        (out / f"w{index}.txt").write_bytes(
            "".join(text for _, _, text in sorted(events)).encode()
        )
    (out / "labels.json").write_text(json.dumps(labels, sort_keys=True))
    print(len(ids), len(set(labels.values())), list(map(len, weeks)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    prepare(cli.parse_args().out)
