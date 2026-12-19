"""Convert real Eclipse incidents to four chronological batches for proxy evaluation."""

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from tests.slowops import members

URL = "https://zenodo.org/records/3610822/files/unit-crash-replication.tar"
DIGEST = "bf095c7addcd34ca2fbe0730fa82401351898f46c409310606f8d8d66f16e009"


def prepare(out):
    request = Request(URL, headers={"Range": "bytes=236487168-237535743"})
    with urlopen(request, timeout=90) as response:
        data = response.read(1048577)
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected Eclipse archive range")
    events = sorted(map(json.loads, members(data)), key=lambda d: d["timestamp"])
    out.mkdir(parents=True, exist_ok=False)
    weeks = [[] for _ in range(4)]
    labels = {}
    alternate = {}
    for index, event in enumerate(events):
        rid = str(index)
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
    # Verify both fields imply exactly the same partition before scoring once.
    if len(set(zip(labels.values(), alternate.values()))) != len(
        set(labels.values())
    ) or len(set(labels.values())) != len(set(alternate.values())):
        raise ValueError("Evaluate alternate grouping separately")


if __name__ == "__main__":
    import sys

    prepare(Path(sys.argv[1]))
