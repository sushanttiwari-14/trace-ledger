"""Score frozen synthetic exports via the actual weekly importer."""

import json
from pathlib import Path
from contextlib import closing
from collections import Counter

import ledger
from evaluate import pair_count, percent

ROOT = Path(__file__).parent / "tests" / "fixtures" / "field"


def run(root=ROOT):
    with closing(ledger.connect(":memory:")) as db:
        ledger.setup(db)
        for week in range(1, 5):
            path = root / f"w{week}.txt"
            with db, path.open("rb") as stream:
                ledger.ingest(db, stream, path.name)
        observed = dict(db.execute("select id,i from reports"))
    # Labels are read only after the final commit.
    truth = json.loads((root / "labels.json").read_text())
    if observed.keys() != truth.keys():
        raise ValueError(f"Coverage mismatch: {observed.keys() ^ truth.keys()}")
    groups = [observed[key] for key in truth]
    actual = pair_count(truth.values())
    predicted = pair_count(groups)
    correct = pair_count(zip(truth.values(), groups))
    print(
        f"{len(groups)} reports, {len(set(truth.values()))} labels, {len(set(groups))} predicted issues"
    )
    print(
        f"{correct} correct pairs, {predicted-correct} wrong, {actual-correct} missed"
    )
    print(
        "Precision",
        percent(correct, predicted),
        "Recall",
        percent(correct, actual),
        "F1",
        percent(2 * correct, predicted + actual),
    )
    sizes = Counter(groups)
    for label, n in Counter(truth.values()).items():
        ids = {observed[k] for k, v in truth.items() if v == label}
        if len(ids) != 1 or sum(sizes[i] for i in ids) != n:
            print(label, sorted(ids))
    return predicted - correct, actual - correct


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=ROOT)
    run(parser.parse_args().directory)
