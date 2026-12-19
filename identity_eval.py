"""Exercise real weekly transactions and compare partitions independently of IDs."""

import argparse
import io
import json
import random
import re
import statistics
import time
import tracemalloc
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

import ledger
from evaluate import pair_count


def partition(mapping):
    groups = defaultdict(set)
    for report, label in mapping.items():
        groups[label].add(report)
    return {frozenset(group): label for label, group in groups.items()}


def score(actual, predicted):
    if actual.keys() != predicted.keys():
        raise ValueError(actual.keys() ^ predicted.keys())
    truth, found = partition(actual), partition(predicted)
    common = pair_count((actual[r], predicted[r]) for r in actual)
    expected, proposed = pair_count(actual.values()), pair_count(predicted.values())
    return dict(
        issues=len(found),
        exact=len(truth.keys() & found.keys()),
        fragmented=sum(len({predicted[r] for r in g}) > 1 for g in truth),
        contaminated=sum(len({actual[r] for r in g}) > 1 for g in found),
        correct=common,
        wrong=proposed - common,
        missed=expected - common,
        precision=common / proposed if proposed else None,
        recall=common / expected if expected else None,
        f1=2 * common / (expected + proposed) if expected + proposed else 1,
    )


def trial(files, seed=None):
    rng = random.Random(seed)
    views = []
    receipts = []
    with closing(ledger.connect(":memory:")) as db:
        ledger.setup(db)
        for w, data in enumerate(files, 1):
            if seed is not None:
                chunks = re.split(rb"(?m)(?=^=== report )", data)
                prefix = chunks.pop(0)
                rng.shuffle(chunks)
                data = prefix + b"".join(chunks)
            with db:
                receipt = ledger.ingest(db, io.BytesIO(data), f"w{w}.txt")
                receipts.append(
                    [receipt[k] for k in ("added", "duplicates", "invalid")]
                )
            views.append(ledger.overview(db, w))
        for w, view in enumerate(views, 1):
            if view != ledger.overview(db, w):
                raise AssertionError(f"Snapshot drift at week {w}")
        return list(db.execute("select id,i,w,release from reports")), views, receipts


def lifecycle(rows, views, labels):
    results = []
    for week, view in enumerate(views, 1):
        weeks = defaultdict(set)
        predicted = {}
        for r, i, w, _ in rows:
            if w <= week:
                predicted[r] = i
                weeks[labels[r]].add(w)
        truth = partition({r: labels[r] for r in predicted})
        found = partition(predicted)
        expected = {
            group: (
                "Quiet"
                if week not in weeks[l]
                else (
                    "New"
                    if min(weeks[l]) == week
                    else "Ongoing" if week - 1 in weeks[l] else "Back"
                )
            )
            for group, l in truth.items()
        }
        actual = {group: view[i]["status"] for group, i in found.items()}
        matched = Counter(s for g, s in expected.items() if actual.get(g) == s)
        results.append(
            dict(
                expected=Counter(expected.values()),
                actual=Counter(actual.values()),
                false=Counter(actual.values()) - matched,
                missed=Counter(expected.values()) - matched,
                correct=sum(matched.values()),
            )
        )
    return results


def run(root, n):
    files = [(root / f"w{w}.txt").read_bytes() for w in range(1, 5)]
    tracemalloc.start()
    start = time.perf_counter()
    rows, views, receipts = trial(files)
    elapsed = time.perf_counter() - start
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    labels = json.loads((root / "labels.json").read_text())
    original = {r: i for r, i, _, _ in rows}
    results = score(labels, original)
    weekly = lifecycle(rows, views, labels)
    cross = [
        (i == j)
        for r, i, _, a in rows
        for t, j, _, b in rows
        if r < t and a != b and labels[r] == labels[t]
    ]
    results.update(
        receipts=receipts,
        weekly=weekly,
        cross_release=[sum(cross), len(cross)],
        seconds=elapsed,
        peak_python_bytes=peak,
    )
    for key in ("expected", "actual"):
        results[key + "_status_accuracy"] = sum(w["correct"] for w in weekly) / sum(
            sum(w[key].values()) for w in weekly
        )
    trials = []
    stable_ids = stable_groups = 0
    for seed in range(n):
        shuffled, _, counts = trial(files, seed)
        if counts != receipts:
            raise AssertionError(seed)
        mapping = {r: i for r, i, _, _ in shuffled}
        stable_ids += mapping == original
        stable_groups += partition(mapping).keys() == partition(original).keys()
        trials.append(score(labels, mapping))
    if trials:
        results.update(trials=n, stable_ids=stable_ids, stable_partitions=stable_groups)
        for key in ("issues", "f1"):
            values = [t[key] for t in trials]
            results[key + "_range"] = [
                min(values),
                statistics.median(values),
                max(values),
            ]
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--trials", type=int, default=100)
    args = parser.parse_args()
    print(json.dumps(run(args.directory, args.trials), indent=2))
