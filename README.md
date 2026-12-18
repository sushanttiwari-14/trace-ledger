# Trace Ledger

Review weekly mobile crash exports on your own machine. Trace Ledger ranks issues by current reach and lets you follow a stable ID from the weekly totals to the reports and matching evidence behind it.

[Watch the Chrome walkthrough](demo.mp4) · [Read the design decisions](DESIGN.md)

![Week three ranked issues and selected report evidence](docs/dashboard.png)

- Review current reach beside cumulative users, crashes and caught errors.
- Inspect the report that justified a match, compare call paths and browse every occurrence.
- Revisit any import without rolling back later history.

## Run locally

Tested on macOS 26.7 (Apple Silicon), Python 3.9.6 and Chrome. Install Python 3.9 or later with pip and SQLite, and Git. Use a current supported Python for a new environment. In Terminal, with access to this repository, run

```sh
git clone https://github.com/sushanttiwari-14/trace-ledger.git
cd trace-ledger
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open [Trace Ledger](http://127.0.0.1:8765). Flask renders HTML and Waitress serves it on loopback. No frontend build, cloud account or external database is needed. Stop with Ctrl+C. Restart from the checkout with `.venv/bin/python app.py`.

If the port is busy, run `LEDGER_PORT=8767 python app.py` and open the printed address. Use the exact 127.0.0.1 address so the write origin check succeeds.

## Review an export

1. Extract the [assignment ZIP](https://github.com/Inito-Team/hiring-assignments/raw/main/crash-report-categoriser/sample-data.zip). Place all five text files directly inside `data/` for the optional measurements below.
2. Choose or drop `reports-week1.txt` and confirm. Review accepted, duplicate and invalid counts. Expand skipped reports for reasons and example line numbers.
3. Open an issue. Select a week or browse all reports in pages of 50. Compare a matched report with its stored exemplar. A founder has no earlier match.
4. Select a row or use the up and down arrows to update the inspector. On narrow screens use the Issues button to return. Import weeks 2, 3 and 4 individually in order. Review a historical week using the week selector. Search by ID or title and filter by status or exception. The chart groups that import’s reports into equal UTC intervals. Hover a bar to see its count. New means first appearance, Ongoing means present in consecutive imports, Back means returning after a gap, and Quiet means absent now.
5. Use Local Storage in the header to reset and confirm before testing another app. This clears all history but leaves the ID sequence advancing so an old link cannot point to a different issue.

Data stays in `~/.trace-ledger/history.sqlite` unless LEDGER_DB overrides the path. Protect the local account. The database contains readable traces and reset is logical deletion. If a connection drops, reload and check the latest receipt before retrying. To correct an earlier import, reset and replay.

## Architecture

```text
Browser → Waitress / Flask → ledger.py → SQLite
                              ├── reader.py   validate one record at a time
                              └── matcher.py  assign IDs from trace evidence
evaluate.py ───────────────────── matcher.py  score against separate labels
```

The browser receives a ranked list and one inspector. Changing issues fetches just the inspector HTML. Import receipts, reports, decisions and signature aliases commit together. The first launch after a matcher upgrade refreshes legacy signature keys without changing historical memberships. Use a fresh database to reproduce grouping from scratch.

## Verify

From the activated environment run

```sh
python -m unittest -v
python evaluate.py --sweep
python stress.py
python benchmark.py
```

Unit tests use temporary databases. Two sample-dependent tests skip if their files are absent. The included [transit fixture](tests/fixtures/transit.json) exercises 18 synthetic reports across 11 issues and 30 orderings. The matcher tests require zero wrong or missed pairs. The stress command exercises high diversity, changing IDs and recursion without downloads. Evaluation needs the labelled sample. The macOS/Linux benchmark needs all five files and measures storage and matching separately from the browser.

| Week | Added | Duplicate | Invalid | New | Ongoing | Back | Quiet | Disk import |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5525 | 54 | 19 | 37 | 0 | 0 | 0 | 0.393 s |
| 2 | 6275 | 71 | 19 | 4 | 36 | 0 | 1 | 0.454 s |
| 3 | 6272 | 52 | 19 | 1 | 37 | 1 | 3 | 0.461 s |
| 4 | 6338 | 76 | 19 | 0 | 36 | 0 | 6 | 0.500 s |

One local run peaked at 42.6 MiB RSS with 17.2 ms warm overview p95 across 30 queries. These statuses are predictions. Only the 500 development reports have labels. Pairwise F1 rose from 90.21% to 100% on those reports, including when evaluated in the full week-one context. No independent accuracy estimate is available.

### Optional Chrome regression suite

Install Chrome and Node.js 22 or later, activate the Python environment and put the four exports in `data/`. Run these commands from the repository root.

```sh
npm install --prefix tests --no-save playwright@1.66.1 axe-core@4.14.1
python -m tests.browser
```

The suite starts a temporary local server on an allocated port and uses a disposable database. It checks imports, ranking details, filters, tooltips, comparisons, pagination, keyboard navigation, accessibility, responsive layouts, historical snapshots, reset and re-import. The normal app needs no Node.js installation.

## Assumptions and boundaries

- Each confirmed import is a week, even across overlapping releases. A recognized export with no additions requires separate confirmation. Files without boundaries are rejected.
- Use UTF-8 text, a single-token ID, timezone-aware ISO time, release, device, yes/no crashed flag and a recognizable stack. JVM traces are the primary target. Some native formats have limited matching. Line endings are normalized. Requests including multipart overhead must fit 256 MiB.
- First valid report per exact ID wins. Unknown users add no people. Counts reflect observed IDs only. Quiet does not establish a fix.
- The matcher receives only traces. The labelled sample is for evaluation. See [DESIGN.md](DESIGN.md) for known grouping risks.

## AI assistance

OpenAI Codex used the supplied research, existing baselines and assignment to develop the matcher, implement the application, write and run tests, automate Chrome checks, record the demonstration and draft documentation. The labelled examples and authored regression cases informed rule selection. OpenAI image generation provided the decorative first-run artwork. The silent Chrome recording ends with actual evaluator output. No model runs during import or review.
