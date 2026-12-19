import unittest
from io import BytesIO
from reader import records
from test_ledger import report


def parse(raw):
    return next(records(BytesIO(raw)))[1]


class Parser(unittest.TestCase):
    def test_prose(self):
        self.assertEqual(
            parse(report(1).split(b" at ")[0] + b" at noon\n"), "Missing stack"
        )

    def test_truncated_frame(self):
        self.assertEqual(parse(report(1).split(b"Bank.kt")[0]), "Missing stack")

    def test_native(self):
        r = parse(report(1).split(b" at ")[0] + b" #00 pc 001123ac libfoo.so")
        self.assertEqual(r[0], "1")

    def test_absent_user(self):
        self.assertIsNone(parse(report(1).replace(b"user: Ada\n", b""))[3])

    def test_no_timezone(self):
        self.assertEqual(parse(report(1).replace(b"+02:00", b"")), "Missing timezone")

    def test_bad_date(self):
        self.assertEqual(parse(report(1).replace(b"01-02", b"02-31")), "Invalid time")

    def test_conflicting_fields(self):
        self.assertEqual(
            parse(report(1).replace(b"device:", b"release: second\ndevice:")),
            "Conflicting fields",
        )

    def test_long_message(self):
        self.assertEqual(
            len(parse(report(1).replace(b"failed", b"x" * 100000))[-1].splitlines()[0]),
            100010,
        )

    def test_mixed_eof(self):
        rows = list(
            records(BytesIO(report(1) + b"=== report ===\n" + report(2).rstrip()))
        )
        self.assertEqual(
            [x[0] if isinstance(x, tuple) else x for _, x in rows],
            ["1", "Invalid header", "2"],
        )

    def test_empty(self):
        self.assertEqual(list(records(BytesIO(b""))), [])

    def test_mixed_line_endings(self):
        data = report(1).replace(b"\n", b"\r") + report(2).replace(b"\n", b"\r\n")
        rows = list(records(BytesIO(data)))
        self.assertEqual([(n, row[0]) for n, row in rows], [(1, "1"), (10, "2")])

    def test_damaged_boundary_cannot_supply_missing_stack(self):
        data = report(1).split(b" at ")[0] + report(2)[1:] + b"  " + report(3)
        rows = [r for _, r in records(BytesIO(data))]
        self.assertEqual(rows[:2], ["Missing stack", "Invalid header"])
        self.assertEqual(rows[2][0], "3")
