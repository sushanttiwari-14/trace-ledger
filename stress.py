"""Deterministic synthetic matcher workloads, no database or assignment files."""

from time import perf_counter
from matcher import Matcher, signature


def run(name, count, make_trace, expected):
    start = perf_counter()
    engine = Matcher()
    for n in range(count):
        engine.assign(signature(make_trace(n)), n)
    print(
        f"{name:20} {count:6} reports {engine.count:6} issues {perf_counter()-start:.3f}s"
    )
    if engine.count != expected:
        raise AssertionError(f"{name}: expected {expected} issues")


if __name__ == "__main__":
    run(
        "changing IDs",
        10000,
        lambda n: f"Error: ticket {n}\nat metro.Fare.read(a:{n})",
        1,
    )
    run(
        "unrelated packages",
        5000,
        lambda n: f"Error: failed\nat app{n}.Screen.show(x)",
        5000,
    )
    run(
        "shared validator",
        1000,
        lambda n: f"Error\nat metro.Util.check(x)\nat metro.Screen{n}.open(x)",
        1000,
    )
    run(
        "deep recursion",
        50,
        lambda n: "StackOverflowError\n" + " at rail.Tree.walk(x)\n" * 10000,
        1,
    )
