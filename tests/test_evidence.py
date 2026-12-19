from unittest import TestCase
from evidence import compare_paths


class PathEvidence(TestCase):
    def test_changed_path(self):
        self.assertEqual(
            compare_paths(
                ("Cache.get", "Sync.run"), ("Cache.read", "Pool.run", "Sync.run")
            ),
            [
                ("Earlier", "Cache.get"),
                ("Selected", "Cache.read"),
                ("Selected", "Pool.run"),
                ("Shared", "Sync.run"),
            ],
        )

    def test_truncated(self):
        self.assertEqual(
            compare_paths(("f", "g"), ("f",)), [("Shared", "f"), ("Earlier", "g")]
        )

    def test_reordered(self):
        rows = compare_paths(("a", "b", "c"), ("b", "a", "c"))
        for side, expected in [("Earlier", "abc"), ("Selected", "bac")]:
            self.assertEqual(
                "".join(call for label, call in rows if label in {side, "Shared"}),
                expected,
            )
