import tempfile, unittest
from pathlib import Path
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from app import app, HOST
import ledger
from reader import records
from matcher import signature, Matcher


def report(key, fn="pay", user="Ada"):
    return f"""=== report {key} ===
time: 2025-01-02T00:00:00+02:00
release: alpha
user: {user}
device: <test>
crashed: yes

Error: failed 42
 at org.sample.Bank.{fn}(Bank.kt:1)
""".encode()


class Ledger(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app.config.update(TESTING=True, DB=Path(tmp.name) / "test.db")
        self.db = ledger.connect(app.config["DB"])
        self.addCleanup(self.db.close)
        ledger.setup(self.db)
        self.token = ledger.token(self.db)

    def post(self, body):
        return app.test_client().post(
            "/api/import",
            base_url="http://" + HOST,
            headers={"Origin": "http://" + HOST, "X-Revision": self.token},
            data={"file": (BytesIO(body), "week.txt")},
        )

    def test_concurrent_retry(self):
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(
                sorted(x.status_code for x in pool.map(self.post, [report(1)] * 2)),
                [200, 409],
            )
        self.token = ledger.token(self.db)
        self.assertEqual(self.post(report(1)).status_code, 202)
        self.assertEqual(ledger.token(self.db), self.token)

    def test_rollback(self):
        with patch(
            "ledger.signature",
            side_effect=[signature("Error\nat a.b(x)"), RuntimeError()],
        ):
            with self.assertRaises(RuntimeError):
                self.post(report(1) + report(2))
        self.assertEqual(
            self.db.execute("select count(*) from reports").fetchone()[0], 0
        )
        self.assertEqual(self.post(report(1)).status_code, 200)

    def test_lifecycle(self):
        for week, (body, state) in enumerate(
            [
                (report(1) + report(2) + report(3, user="") + report(4, "send"), "New"),
                (
                    report(5)
                    + report(6, user="Ben")
                    + report(4)
                    + report(7, "open", ""),
                    "Ongoing",
                ),
                (report(8, "send"), "Quiet"),
                (report(9, user="Cy"), "Back"),
            ],
            1,
        ):
            with self.db:
                r = ledger.ingest(self.db, BytesIO(body), "week")
            a = ledger.overview(self.db, week)
            self.assertEqual(a[1]["status"], state)
            if week == 2:
                self.assertEqual(list(a), [1, 3, 2])
                self.assertEqual(
                    (r["duplicates"], a[1]["people"], a[1]["total"]), (1, 2, 5)
                )
        self.assertEqual(a[1]["people"], 3)
        self.assertIn(b"&lt;test&gt;", app.test_client().get("/issues/1").data)
        with self.db:
            ledger.reset(self.db)
        self.assertFalse(ledger.overview(self.db, 0))
        self.assertEqual(self.post(report(1)).status_code, 409)

    def test_parse(self):
        raw = (
            b"\xef\xbb\xbf"
            + report(1).replace(b"yes", b"bad")
            + report(1)
            + b" at a.b(c)\n" * 10000
            + report(2).replace(b"Ada", b"\xff")
        )
        rows = [r for _, r in records(BytesIO(raw.replace(b"\n", b"\r\n")))]
        self.assertEqual(rows[0], "Invalid crash flag")
        self.assertGreater(len(rows[1][-1]), 90000)
        self.assertTrue(rows[1][1].startswith("2025-01-01T22"))
        self.assertEqual(rows[2], "Invalid UTF-8")

    def test_variants(self):
        m = Matcher()
        t = "Error: invalid 123\nat xyz.A.pay(a:2)\nat xyz.B.click(b:4)\nat xyz.C.submit(c:5)"
        samples = [
            t,
            "Wrapper\nCaused by: " + t.replace("pay", "charge").replace(":2", ":90"),
            t.replace("xyz", "other"),
            t.replace("invalid 123", "HTTP 401"),
            t.replace("invalid 123", "HTTP 403"),
        ]
        self.assertEqual(
            [m.assign(signature(x), i)[0] for i, x in enumerate(samples)],
            [1, 1, 2, 3, 4],
        )

    @unittest.skipUnless(
        Path("data/reports-week4.txt").exists(), "optional assignment exports"
    )
    def test_exports(self):
        for w, counts in enumerate(
            [(5525, 54, 19), (6275, 71, 19), (6272, 52, 19), (6338, 76, 19)], 1
        ):
            with self.db, open(f"data/reports-week{w}.txt", "rb") as f:
                r = ledger.ingest(self.db, f, "weekly")
            self.assertEqual((r["added"], r["duplicates"], r["invalid"]), counts)
        with self.db:
            ledger.reset(self.db)
        self.token = ledger.token(self.db)
        self.assertEqual(self.post(report(1)).status_code, 200)

    def test_historical_inspector(self):
        with self.db:
            ledger.ingest(self.db, BytesIO(report(1)), "one.txt")
            ledger.ingest(
                self.db,
                BytesIO((report(2) + report(3, "later")).replace(b"alpha", b"beta")),
                "two.txt",
            )
        client = app.test_client()
        first = client.get("/issues/1?asof=1").data
        self.assertIn(b"one.txt", first)
        self.assertNotIn(b"beta", first)
        self.assertNotIn(b"Bank.later", first)
        self.assertEqual(client.get("/issues/1?asof=1&key=2").status_code, 404)
        self.assertEqual(client.get("/issues/2?asof=1").status_code, 404)
        self.assertIn(b"beta", client.get("/issues/1").data)
        panel = client.get("/issues/1?key=2", headers={"X-Panel": "1"}).data
        self.assertIn(b"Compare traces", panel)
        self.assertNotIn(b"<header>", panel)

    def test_frequency(self):
        from app import timeline

        self.assertIsNone(timeline([]))
        chart = timeline(["2025-01-01T01:15:00Z"] * 2 + ["2025-01-01T03:00:00Z"])
        self.assertEqual(chart["bins"], [2, 0, 1])
        self.assertEqual(chart["peak"], 2)

    def test_first_valid_wins(self):
        good = report(1)
        result = self.post(
            good.replace(b"yes", b"bad") + good + report(1, "other")
        ).json
        self.assertEqual(
            [result[k] for k in ("added", "duplicates", "invalid")], [1, 1, 1]
        )
        self.assertEqual(ledger.overview(self.db, 1)[1]["title"], "Bank.pay")

    def test_empty_confirmation(self):
        self.post(report(1))
        self.token = ledger.token(self.db)
        invalid = report(2).replace(b"yes", b"unknown")
        self.assertEqual(self.post(invalid).status_code, 202)
        self.assertEqual(ledger.token(self.db), self.token)
        self.assertEqual(self.post(b"unreadable").status_code, 400)

    def test_sort_precedence(self):
        def caught(key, method, user):
            return report(key, method, user).replace(b"yes", b"no")

        data = (
            caught(1, "caught", "a")
            + caught(2, "caught", "a")
            + report(3, "fatal")
            + report(4, "repeat")
            + report(5, "repeat")
            + caught(6, "wide", "a")
            + caught(7, "wide", "b")
            + report(8, "anonymous", "")
            + report(9, "tied")
        )
        self.post(data)
        self.assertEqual(list(ledger.overview(self.db, 1)), [4, 3, 2, 6, 1, 5])

    def test_legacy_reopen(self):
        self.post(report(1))
        with self.db:
            self.db.execute("pragma user_version=0")
            self.db.execute("update signatures set s='[]'")
        ledger.setup(self.db)
        with self.db:
            ledger.ingest(self.db, BytesIO(report(2)), "new")
        self.assertEqual(ledger.overview(self.db, 2)[1]["status"], "Ongoing")

    def test_upgrade_discriminators_without_reassigning_history(self):
        def coded(key, code):
            return report(key).replace(b"failed 42", b"Error code " + code)

        self.post(coded(1, b"1001"))
        with self.db:
            self.db.execute("pragma user_version=2")
            self.db.execute("update signatures set s='[]'")
        ledger.setup(self.db)
        with self.db:
            ledger.ingest(self.db, BytesIO(coded(2, b"1001") + coded(3, b"2002")), "next")
        self.assertEqual(dict(self.db.execute("select id,i from reports")),
                         {"1": 1, "2": 1, "3": 2})

    def test_reject_foreign_origin(self):
        self.assertEqual(
            app.test_client()
            .post(
                "/api/reset",
                base_url="http://" + HOST,
                headers={"Origin": "http://example.org", "X-Revision": self.token},
            )
            .status_code,
            403,
        )

    def test_distinct_caller_titles(self):
        data = b"".join(
            report(key).replace(
                b"at org.sample.Bank.pay",
                b"at org.sample.Util.check(U.kt:4)\n at org.sample." + caller,
            )
            for key, caller in [(1, b"Login.submit"), (2, b"Cart.pay")]
        )
        self.post(data)
        issues = ledger.overview(self.db, 1)
        self.assertIn("Login.submit", issues[1]["title"])
        self.assertIn("Cart.pay", issues[2]["title"])

    def test_impact_scopes(self):
        with self.db:
            ledger.ingest(self.db, BytesIO(report(1)), "a")
            ledger.ingest(
                self.db,
                BytesIO(report(2).replace(b"yes", b"no") + report(3, user="")),
                "b",
            )
        item = ledger.overview(self.db, 2)[1]
        self.assertEqual(
            [
                item[k]
                for k in (
                    "reach",
                    "people",
                    "severe",
                    "crashes",
                    "lifetime_crashes",
                    "total",
                    "rank",
                )
            ],
            [1, 1, 0, 1, 2, 3, 1],
        )
