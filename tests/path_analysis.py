"""Compare deep trace policies on an existing four-file evaluation directory."""

import argparse
import json
from pathlib import Path
from unittest.mock import patch

import matcher
from identity_eval import score, trial
from reader import records


def analyze(root):
    files = [(root / f"w{n}.txt").read_bytes() for n in range(1, 5)]
    paths = {}
    for data in files:
        for _, report in records(data.splitlines(keepends=True)):
            if isinstance(report, tuple):
                paths.setdefault(report[0], matcher.signature(report[-1]))
    results = {
        "ten distinct calls": {
            r: (
                s[0],
                tuple(dict.fromkeys(x for x in s[2] if not x.startswith(matcher.LIB)))[
                    :10
                ],
            )
            for r, s in paths.items()
        },
        "complete signature": paths,
    }

    def no_weighting(self, f, g):
        if f[:2] != g[:2]:
            return
        left, right = set(f), set(g)
        if 2 * len(left & right) >= matcher.DIAGNOSTIC_DICE * (len(left) + len(right)):
            return "unweighted overlap"

    for label, policy in [
        ("unweighted sets", no_weighting),
        ("release", matcher.DiagnosticWeights.match),
    ]:
        with patch.object(matcher.DiagnosticWeights, "match", policy):
            rows, _, _ = trial(files)
            results[label] = {r: i for r, i, *_ in rows}
    truth = json.loads((root / "labels.json").read_text())
    for name, keys in results.items():
        stats = score(truth, keys)
        print(
            name,
            stats["issues"],
            stats["correct"],
            stats["wrong"],
            stats["missed"],
            f"{stats['f1']:.2%}",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    analyze(parser.parse_args().root)
