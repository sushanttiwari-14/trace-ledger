"""Exercise production ingestion in a disposable database."""

import re
import resource
import tempfile
from collections import Counter
from pathlib import Path
from time import perf_counter

import ledger
from evaluate import read_sample, pair_count, percent


def run(db):
    ledger.setup(db)
    for w in range(1, 5):
        path = Path(f"data/reports-week{w}.txt")
        start = perf_counter()
        with db, path.open("rb") as stream:
            r = ledger.ingest(db, stream, path.name)
        print(
            w, r["added"], r["duplicates"], r["invalid"], f"{perf_counter()-start:.3f}s"
        )
        print(Counter(a["status"] for a in ledger.overview(db, w).values()))
        if w == 1:
            sample = Path("data/labelled-sample.txt")
            labels, _ = read_sample(sample)
            ids = re.findall(
                r"^=== report (\S+) ===", sample.read_text(encoding="utf-8-sig"), re.M
            )
            assigned = dict(db.execute("select id,i from reports"))
            pairs = [
                (label, assigned[k]) for label, k in zip(labels, ids) if k in assigned
            ]
            print("Week one labelled coverage", len(pairs), "/", len(labels))
            print(
                "Context F1",
                percent(2 * pair_count(pairs), sum(pair_count(c) for c in zip(*pairs))),
            )
    times = []
    for _ in range(30):
        start = perf_counter()
        ledger.overview(db, 4)
        times.append(perf_counter() - start)
    print("Warm overview p95", round(sorted(times)[28] * 1000, 1), "ms")
    start = perf_counter()
    with db:
        ledger.reset(db)
    print("Reset", round(perf_counter() - start, 3), "s")
    print(
        "Peak RSS (bytes on macOS)", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        connection = ledger.connect(Path(tmp) / "test.sqlite")
        try:
            run(connection)
        finally:
            connection.close()
