"""Compare weekly policies on regression exports only. Never reads fresh data."""

from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from math import log
from unittest.mock import patch

import ledger
import matcher
from field_eval import ROOT, run
from evaluate import pair_count
import json

original = matcher.related
canonical = ledger.weekly_order


def experiment(root, mode):
    weights = {}

    def order(ids):
        # Every distinct weekly signature is one document.
        freq = Counter(frame for sig in ids for frame in sig[2])
        weights.update({f: 1 + log((1 + len(ids)) / (1 + n)) for f, n in freq.items()})
        if mode == "input":
            return list(ids)
        if mode == "lexical":
            return sorted(ids)
        if mode == "central":
            paths = defaultdict(Counter)
            for cause, message, frames, op in ids:
                paths[cause, message, op].update(frames)

            def support(s):
                c, m, frames, op = s
                return sum(paths[c, m, op][x] for x in frames) / len(frames)

            return sorted(ids, key=lambda s: (-support(s), s))
        return canonical(ids)

    def weighted(a, b, threshold):
        why = original(a, b, threshold)
        if why or a[1] != b[1] or not a[1]:
            return why
        x, y = map(set, (a[2], b[2]))

        def total(frames):
            return sum(weights.get(f, 1) for f in sorted(frames))

        if len(x & y) >= 2 and 2 * total(x & y) >= threshold * (total(x) + total(y)):
            return "weighted overlap"

    with (
        patch.object(ledger, "weekly_order", order),
        patch.object(
            matcher, "related", weighted if mode in ("idf", "combined") else original
        ),
        patch.object(
            matcher,
            "aligned",
            matcher.aligned if mode in ("aligned", "combined") else lambda *_: False,
        ),
        redirect_stdout(StringIO()),
    ):
        wrong, missed = run(root)
    actual = pair_count(json.loads((root / "labels.json").read_text()).values())
    print(
        mode,
        wrong,
        missed,
        f"{2 * (actual - missed) / (2 * actual - missed + wrong):.2%}",
    )


if __name__ == "__main__":
    for root in [ROOT, ROOT.parent / "holdout" / "exports"]:
        print(root.name, "wrong missed F1")
        for mode in [
            "input",
            "lexical",
            "central",
            "complete",
            "idf",
            "aligned",
            "combined",
        ]:
            experiment(root, mode)
