"""Disjoint continuation cohorts. No application imports or redistributed data."""

import hashlib
import csv
import io
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen

from tests import aeri, slowops
from tests.slowops import members


def continuation(url, offset, digests):
    blocks = []
    for expected in digests:
        end = offset + 1048575
        with urlopen(
            Request(url, headers={"Range": f"bytes={offset}-{end}"}), timeout=90
        ) as response:
            block = response.read(1048577)
        if hashlib.sha256(block).hexdigest() != expected:
            raise ValueError("Unexpected archive range")
        blocks.append(block)
        offset = end + 1
    original = list(slowops.members(blocks[0]))
    complete = list(slowops.members(b"".join(blocks)))
    if original != complete[: len(original)]:
        raise ValueError("Archive changed")
    old = set(original)
    return [
        json.loads(row) for row in complete[len(original) :] if row not in old
    ], original


def prepare(root):
    events, previous = continuation(
        slowops.URL,
        0,
        [
            slowops.PARTS["0-1048575"],
            "dda63f605b7aaf75bb0b866d6c3f1857e89267d07b1f431e821634a9d7f81d91",
        ],
    )
    old_ids = {str(json.loads(row)["id"]) for row in previous}
    state = slowops.fetch("1387333812-1394192193")
    out = root / "slowops"
    weeks = [[] for _ in range(4)]
    ids = set()
    for event in events:
        time = datetime.fromtimestamp(int(event["timestamp"]) / 1000, timezone.utc)
        week = (time.date() - datetime(2022, 8, 8).date()).days // 7
        if week not in range(4):
            continue
        rid = str(event["id"])
        if rid in old_ids:
            continue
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

    events, previous = continuation(
        aeri.URL,
        236487168,
        [
            aeri.DIGEST,
            "279025dccdc9c0a992c860f221f4d677517efc498ed275575b55b156eb94e3eb",
        ],
    )
    events.sort(key=lambda d: d["timestamp"])
    out = root / "eclipse"
    print(len(events), len({e["fingerprint"] for e in events}))
    out.mkdir(parents=True, exist_ok=False)
    weeks = [[] for _ in range(4)]
    labels = {}
    alternate = {}
    for index, event in enumerate(events):
        rid = str(index + len(previous))
        labels[rid] = event["fingerprint"]
        alternate[rid] = event["fingerprint2"]
        lines = [
            f"=== report {rid} ===",
            "time: " + event["timestamp"],
            "release: " + event["eclipseBuildId"],
            "device: unknown",
            "crashed: no",
            "",
        ]
        for call in event["stacktraces"][0]:
            lines.append(f"    at {call['cN']}.{call['mN']}(Unknown Source)")
        weeks[index * 4 // len(events)].append("\n".join(lines) + "\n\n")
    for i, week in enumerate(weeks, 1):
        (out / f"w{i}.txt").write_bytes("".join(week).encode())
    for name, mapping in [("labels", labels), ("alternate", alternate)]:
        (out / f"{name}.json").write_text(json.dumps(mapping, sort_keys=True))


if __name__ == "__main__":
    import sys

    prepare(Path(sys.argv[1]))
