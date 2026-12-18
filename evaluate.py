"""Measure simple grouping baselines on Inito's labelled JVM sample."""

import argparse
import re
from collections import Counter
from pathlib import Path


def read_sample(path):
    text = path.read_text(encoding="utf-8-sig")
    blocks = re.split(r"^=== report \S+ ===\n", text, flags=re.MULTILINE)
    if len(blocks) == 1 or blocks[0].strip():
        raise ValueError("Expected a labelled text sample with report headers")
    labels, traces = [], []
    for number, block in enumerate(blocks[1:], start=1):
        metadata, _, trace = block.partition("\n\n")
        label = re.search(r"^issue_id: *(\S+)$", metadata, re.MULTILINE)
        if not label or not trace.strip():
            raise ValueError(f"Missing label or trace in sample report {number}")
        labels.append(label.group(1))
        traces.append(trace.strip())
    return labels, traces


def fingerprint(trace, depth):
    exception = trace.splitlines()[0].partition(":")[0]
    frames = re.findall(r"^\s*at ([^\s(]+)", trace, re.MULTILINE)
    return exception, tuple(frames[:depth])


def pair_count(values):
    return sum(n * (n - 1) // 2 for n in Counter(values).values())


def percent(numerator, denominator):
    return f"{numerator / denominator:.2%}" if denominator else "n/a"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "sample", type=Path, nargs="?", default=Path("data/labelled-sample.txt")
    )
    args = parser.parse_args()
    try:
        labels, traces = read_sample(args.sample)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    from matcher import signature, Matcher

    engine = Matcher()
    actual = pair_count(labels)
    print(f"{len(labels)} reports, {len(set(labels))} issues, {actual} true pairs")
    print("Frames  Groups  Correct  Wrong  Missed  Precision  Recall      F1")
    for depth in (1, 3, 4, 8, 100, None, "model"):
        keys = (
            [] if depth == "model" else [fingerprint(trace, depth) for trace in traces]
        )
        if depth == "model":
            keys = [engine.assign(signature(t), i)[0] for i, t in enumerate(traces)]
        predicted = pair_count(keys)
        correct = pair_count(zip(labels, keys))
        print(
            f"{depth or 'all':>6}  {len(set(keys)):6}  {correct:7}  "
            f"{predicted - correct:5}  {actual - correct:6}  "
            f"{percent(correct, predicted):>9}  {percent(correct, actual):>6}  "
            f"{percent(2 * correct, predicted + actual):>6}"
        )

    small = [l for l, c in Counter(labels).items() if c <= 5]
    print(
        "Issues with at most five reports:",
        len(small),
        "• contaminated or split issues of any size follow",
    )
    for l, count in Counter(labels).items():
        groups = {k for k, y in zip(keys, labels) if y == l}
        if len(groups) > 1 or sum(k in groups for k in keys) != count:
            print(l, count, groups)


if __name__ == "__main__":
    main()
