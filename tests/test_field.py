"""Validate persisted weekly views against the frozen synthetic truth."""

import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import ledger
from field_eval import ROOT
from reader import records


class WeeklyExports(unittest.TestCase):
    def test_reopened_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.db"
            for week in range(1, 5):
                source = ROOT / f"w{week}.txt"
                with closing(ledger.connect(path)) as db:
                    ledger.setup(db)
                    with db, source.open("rb") as stream:
                        ledger.ingest(db, stream, source.name)
            labels = json.loads((ROOT / "labels.json").read_text())
            with closing(ledger.connect(path)) as db:
                observed = dict(db.execute("select id,i from reports"))
                self.assertEqual(set(observed), set(labels))
                identities = {}
                for key, label in labels.items():
                    self.assertEqual(
                        identities.setdefault(label, observed[key]), observed[key]
                    )
                self.assertEqual(len(set(identities.values())), len(identities))
                history = {}
                for week in range(1, 5):
                    with (ROOT / f"w{week}.txt").open("rb") as stream:
                        for _, record in records(stream):
                            history.setdefault(labels[record[0]], {}).setdefault(
                                week, []
                            ).append(record)
                    view = ledger.overview(db, week)
                    self.assertEqual(set(view), {identities[k] for k in history})
                    for label, weekly in history.items():
                        current = weekly.get(week, [])
                        all_rows = sum(weekly.values(), [])
                        item = view[identities[label]]
                        if not current:
                            status = "Quiet"
                        elif len(weekly) == 1:
                            status = "New"
                        elif week - 1 in weekly:
                            status = "Ongoing"
                        else:
                            status = "Back"
                        self.assertEqual(item["status"], status)
                        for rows, total, reach in [
                            (current, "current", "reach"),
                            (all_rows, "total", "people"),
                        ]:
                            self.assertEqual(item[total], len(rows))
                            self.assertEqual(
                                item[reach], len({r[3] for r in rows if r[3]})
                            )
                        self.assertEqual(item["first"], min(r[1] for r in all_rows))
                        self.assertEqual(item["last"], max(r[1] for r in all_rows))
