import json
import random
import unittest
from pathlib import Path
from matcher import Matcher, signature
from evaluate import read_sample, pair_count


def transit():
    records = json.loads(
        Path(__file__).with_name("fixtures").joinpath("transit.json").read_text()
    )
    for i, (label, message, *calls) in enumerate(records):
        yield label, message + "".join(f"\n at {x}(Transit.kt:{i+1})" for x in calls)


def score(records):
    engine = Matcher()
    labels, traces = zip(*records)
    keys = [engine.assign(signature(t), k)[0] for k, t in enumerate(traces)]
    correct = pair_count(zip(labels, keys))
    return pair_count(keys) - correct, pair_count(labels) - correct


class Grouping(unittest.TestCase):
    def test_transit(self):
        self.assertEqual(score(transit()), (0, 0))

    def test_order(self):
        rows = list(transit())
        for seed in range(30):
            random.Random(seed).shuffle(rows)
            self.assertEqual(score(rows), (0, 0), seed)

    @unittest.skipUnless(
        Path("data/labelled-sample.txt").exists(), "optional labelled sample"
    )
    def test_assignment_pairs(self):
        rows = list(zip(*read_sample(Path("data/labelled-sample.txt"))))
        for seed in range(5):
            random.Random(seed).shuffle(rows)
            self.assertEqual(score(rows), (0, 0))

    def check_pair(self, i, j, same):
        rows = list(transit())
        m = Matcher()
        a, b = [m.assign(signature(rows[x][1]), x)[0] for x in (i, j)]
        self.assertEqual(a == b, same)

    def test_resource_conflict(self):
        self.check_pair(0, 1, False)

    def test_shared_check(self):
        self.check_pair(3, 4, False)

    def test_short_rename(self):
        self.check_pair(6, 7, True)

    def test_wrapper(self):
        self.check_pair(8, 9, True)

    def test_http_method(self):
        self.check_pair(12, 15, False)

    def test_http_status(self):
        self.check_pair(12, 14, False)

    def test_dynamic_ticket(self):
        self.check_pair(10, 11, True)

    def test_nested_wrapper(self):
        a = "Failure: unavailable\nat rail.Depot.lookup(Store.kt:10)"
        b = (
            "Outer\nat rail.Home.open(a)\nCaused by: Inner\nat rail.Timer.run(b)\nCaused by: "
            + a
        )
        self.assertEqual(signature(a), signature(b))

    def test_ambiguous_bridge(self):
        m = Matcher()

        def add(key, *calls):
            return m.assign(("Error", "failure", calls, ""), key)

        add(1, "pkg.A.a", "pkg.B.b", "pkg.C.c")
        add(2, "pkg.A.a", "pkg.D.d", "pkg.E.e")
        issue, exemplar, reason = add(3, "pkg.A.a", "pkg.B.b", "pkg.D.d")
        self.assertEqual((issue, exemplar, reason), (3, None, "Ambiguous candidates"))
