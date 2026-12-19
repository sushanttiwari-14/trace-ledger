from contextlib import closing
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
import random

import ledger
from app import app, current_view, g
from matcher import signature, Matcher
from reader import records
from test_ledger import report


class Weekly(TestCase):
    def test_conflicts(self):
        for template in (
            "GET /routes HTTP 400 Error code {}",
            "Connection refused: {}",
            "operation={}",
            "reason={}",
        ):
            m = Matcher()
            for i, value in enumerate(
                ("1001", "2002") if "HTTP" in template else ("billing", "profile"), 1
            ):
                trace = "Failure: " + template.format(value) + "\nat api.Fetch.send(x)"
                self.assertEqual(m.assign(signature(trace), i)[0], i)

    def test_package_and_operation_change(self):
        m = Matcher()
        for i, (pkg, fn) in enumerate([("v1", "get"), ("v2", "read")]):
            trace = f"Error: stale entry\nat org.{pkg}.FileCache.{fn}(x)\nat org.{pkg}.List.reload(x)"
            self.assertEqual(m.assign(signature(trace), i)[0], 1)

    def test_shared_symbols(self):
        for frame, name in [
            ("at async dépôt.load [as read] (index.js:8:2)", "dépôt.load"),
            ("#0   Feed.show (package:a/feed.dart:9:1)", "Feed.show"),
            ("at α.Loader.fetch(Unknown Source)", "α.Loader.fetch"),
            ("at α.Loader.fetch(Native Method)", "α.Loader.fetch"),
        ]:
            data = b"\xef\xbb\xbf" + report(1).split(b" at ")[0] + frame.encode()
            row = next(records(BytesIO(data)))[1]
            self.assertEqual(signature(row[-1])[2], (name,))

    def test_suppressed_branch(self):
        base = "Failure: lost\nat demo.Map.draw(x)"
        self.assertEqual(
            signature(base),
            signature(base + "\n  Suppressed: Other\n    at io.Close.run(y)"),
        )

    def test_python_innermost(self):
        trace = 'Traceback (most recent call last):\n File "run.py", line 1, in main\n File "map.py", line 4, in draw\nValueError: lost'
        self.assertEqual(
            signature(trace)[:3], ("ValueError", "lost", ("map.py.draw", "run.py.main"))
        )

    def test_order_and_noise(self):
        expected = None
        for seed in range(12):
            rows = [report(i, "open" if i % 2 else "close") for i in range(9)]
            random.Random(seed).shuffle(rows)
            with closing(ledger.connect(":memory:")) as db:
                ledger.setup(db)
                with db:
                    ledger.ingest(
                        db,
                        BytesIO(b"=== report broken ===\n" + b"".join(rows) + rows[0]),
                        "week",
                    )
                actual = list(
                    map(
                        tuple, db.execute("select id,i,example from reports order by k")
                    )
                )
                self.assertEqual(actual, expected or actual)
                expected = actual

    def test_failed_upgrade(self):
        with closing(ledger.connect(":memory:")) as db:
            ledger.setup(db)
            with db:
                ledger.ingest(db, BytesIO(report(1) + report(2, "read")), "week")
                db.execute("pragma user_version=3")
            with patch(
                "ledger.signature", side_effect=[("new", "", (), " "), ValueError()]
            ):
                with self.assertRaises(ValueError):
                    ledger.setup(db)
            self.assertEqual(db.execute("pragma user_version").fetchone()[0], 3)
            self.assertEqual(
                db.execute(
                    "select count(*) from signatures where s like '%Bank%'"
                ).fetchone()[0],
                2,
            )

    def test_cached_snapshot(self):
        with closing(ledger.connect(":memory:")) as db, app.app_context():
            ledger.setup(db)
            with patch("ledger.overview", wraps=ledger.overview) as query:
                for _ in range(2):
                    g.token = ledger.token(db)
                    current_view(db, 1)
                    current_view(db, 1)
                    with db:
                        ledger.reset(db)
                self.assertEqual(query.call_count, 2)
