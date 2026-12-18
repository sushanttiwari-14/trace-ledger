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
