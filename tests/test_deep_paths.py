"""Adversarial deep stacks independent of any evaluation exports."""

from contextlib import closing
from io import BytesIO
from unittest import TestCase

import ledger
from matcher import Matcher, signature
from test_ledger import report


def path(names, typed=True):
    prefix = "Exception\n" if typed else ""
    return prefix + "\n".join(f"at {call}(Demo.kt:7)" for call in names)


SINK = ["core.Reporter.capture", "core.Rules.assertSafe"]
CALLS = [f"feature.Stage{i}.apply" for i in range(16)]


class DeepPaths(TestCase):
    def test_no_exception_preserves_symbols_and_order(self):
        for extension in [["java.util.Queue.poll"], [CALLS[-1]], ["app.Shop.buy"]]:
            a = signature(path(CALLS, False))
            b = signature(path(CALLS + extension, False))
            m = Matcher()
            self.assertNotEqual(a, b)
            self.assertNotEqual(m.assign(a, 1)[0], m.assign(b, 2)[0])

    def test_order_and_rarity(self):
        first = signature(path(SINK + CALLS))
        longer = signature(path(SINK + CALLS[:8] + ["app.Router.next"] + CALLS[8:]))
        reverse = signature(path(SINK + CALLS[::-1]))
        different = signature(
            path(SINK + CALLS[:8] + [f"other.Step{i}.enter" for i in range(10)])
        )
        m = Matcher()
        m.prepare_week([first, longer, reverse, different])
        self.assertGreater(
            m.diagnostics.weight["app.Router.next"], m.diagnostics.weight[SINK[0]]
        )
        self.assertEqual(
            [
                m.assign(s, i)[0]
                for i, s in enumerate([first, longer, reverse, different])
            ],
            [1, 1, 2, 3],
        )

    def test_upgrade_recovers_paths_hidden_by_old_prefix(self):
        def event(i, tail):
            return (
                report(i).split(b"Error:")[0]
                + path(CALLS + [tail], False).encode()
                + b"\n"
            )

        with closing(ledger.connect(":memory:")) as db:
            ledger.setup(db)
            with db:
                ledger.ingest(db, BytesIO(event(1, "a.x") + event(2, "a.x")), "old")
                db.execute(
                    "update traces set trace=? where k=2",
                    (path(CALLS + ["b.y"], False),),
                )
                db.execute("pragma user_version=4")
            before = ledger.overview(db, 1)
            ledger.setup(db)
            self.assertEqual(ledger.overview(db, 1), before)
            self.assertEqual(
                db.execute("select count(*) from signatures").fetchone()[0], 2
            )
            with db:
                ledger.ingest(db, BytesIO(event(3, "b.y") + event(4, "c.z")), "new")
            self.assertEqual(
                dict(db.execute("select id,i from reports")),
                {"1": 1, "2": 1, "3": 1, "4": 2},
            )
