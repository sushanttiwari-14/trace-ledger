# Trace Ledger

[![CI](https://github.com/sushanttiwari-14/trace-ledger/actions/workflows/ci.yml/badge.svg)](https://github.com/sushanttiwari-14/trace-ledger/actions/workflows/ci.yml)

Review weekly mobile crash exports on your own machine. Trace Ledger ranks issues by current reach and lets you follow a stable ID from the weekly totals to the reports and matching evidence behind it.

[Watch the Chrome walkthrough](demo.mp4) · [Read the design decisions](DESIGN.md)

![Week three ranked issues and selected report evidence](docs/dashboard.png)

- Review current reach beside cumulative users, crashes and caught errors.
- Inspect the report that justified a match, compare call paths and browse every occurrence.
- Revisit any import without rolling back later history.

## Desktop download

[Apple Silicon Mac](https://github.com/sushanttiwari-14/trace-ledger/releases/download/v1.1.1/Trace-Ledger-macOS-arm64.zip) · [Windows x64](https://github.com/sushanttiwari-14/trace-ledger/releases/download/v1.1.1/Trace-Ledger-Windows-x64.zip) · [Checksums](https://github.com/sushanttiwari-14/trace-ledger/releases/download/v1.1.1/SHA256SUMS.txt)

For upgrades, read the [history compatibility note](docs/desktop.md#local-data) first. Extract the ZIP and open Trace Ledger. The included local server opens the workspace in your browser. Quit from the launcher. No separate Python installation is needed. Desktop history is separate from the source installation by default. The Mac build is ad hoc signed without notarization and Windows has no publisher signature. If your system blocks startup, use the source instructions below. [Desktop guide](docs/desktop.md)

The four official weeks yielded **24,410 accepted reports and 42 predicted issues**. Pairwise F1 was 100% on the 500 labelled reports. The separate [SlowOps evaluation](docs/slowops.md) exposed a weakness on deep, shared reporting paths. [Identity results](docs/identity.md) · [Experiments and parser coverage](docs/engineering.md)

## Reviewer quick start

CI covers Linux with Python 3.9, 3.12 and 3.14 and macOS with 3.14. Tested on macOS 26.7 (Apple Silicon), Python 3.9.6 and Chrome. Responsive checks also ran in desktop Safari 27, Playwright Firefox and WebKit. Install Python 3.9 or later with pip and SQLite, and Git. Use a current supported Python for a new environment. In Terminal, with access to this repository, run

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

For a quick walkthrough, drop [w1.txt](tests/fixtures/field/w1.txt) from the checkout onto the page and confirm. Import w2, w3 and w4 from the same folder in order. Use **Local Storage → Reset history** before switching datasets. For the official exports, start with the instructions below instead.

## Review an export

1. Extract the [assignment ZIP](https://github.com/Inito-Team/hiring-assignments/raw/main/crash-report-categoriser/sample-data.zip). Place all five text files directly inside `data/` for the optional measurements below.
2. Choose or drop `reports-week1.txt` and confirm. Review accepted, duplicate and invalid counts. Expand skipped reports for reasons and example line numbers.
3. Open an issue. Select a week or browse all reports in pages of 50. Expand **Compare traces** to see ordered shared calls and calls unique to each side of the alignment. The saved decision reflects import time. The comparison uses current normalization. A founder has no earlier match.
4. Select a row or use the up and down arrows to update the inspector. On narrow screens use the Issues button to return. Import weeks 2, 3 and 4 individually in order. Review a historical week using the week selector. Press `/` to search by ID or title and filter by status or exception. Copy ID and Copy trace use the clipboard. The highlighted occurrence identifies the selected report. The chart groups that import’s reports into equal UTC intervals. Hover a bar to see its count. New means first appearance, Ongoing means present in consecutive imports, Back means returning after a gap, and Quiet means absent now.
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
python field_eval.py
python field_eval.py tests/fixtures/holdout/exports
python evaluate.py --sweep
python stress.py
python experiments.py
python identity_eval.py tests/fixtures/foundry
python benchmark.py
```

Unit tests use temporary databases. Two sample-dependent tests skip if their files are absent. The included [transit fixture](tests/fixtures/transit.json) exercises 18 synthetic reports across 11 issues and 30 orderings. The transit and official sample tests require zero wrong or missed pairs. Separate regression checks limit incorrect and missed pairs on each larger synthetic set. The stress command exercises high diversity, changing IDs and recursion without downloads. `evaluate.py` needs the supplied labelled sample. The macOS/Linux benchmark needs all five files and measures storage and matching separately from the browser.

| Week | Added | Duplicate | Invalid | New | Ongoing | Back | Quiet | Disk import |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5525 | 54 | 19 | 37 | 0 | 0 | 0 | 1.283 s |
| 2 | 6275 | 71 | 19 | 4 | 36 | 0 | 1 | 1.831 s |
| 3 | 6272 | 52 | 19 | 1 | 37 | 1 | 3 | 1.647 s |
| 4 | 6338 | 76 | 19 | 0 | 36 | 0 | 6 | 2.290 s |

One local run peaked at 63.9 MiB RSS with 45.6 ms warm overview p95 across 30 queries. These statuses are predictions. Only 500 of the supplied reports have labels. Pairwise F1 rose from 90.21% to 100% on those reports, including when evaluated in the full week-one context. The hidden app datasets have no available scores.

### Additional evaluation without downloads

`python field_eval.py` imports [four fictional exports](tests/fixtures/field) into an empty SQLite database, checks coverage and reads the separate label file after all assignments. The 88 reports cover 23 faults across retail, finance, health and navigation. They include nested wrappers, repeated and unknown users, missing weeks, partial stacks, renamed calls, URL queries and several stack formats.

| Matcher | Correct pairs | Wrong joins | Missed pairs | Pairwise F1 |
|---|---:|---:|---:|---:|
| Before revision | 136 | 36 | 5 | 86.90% |
| Revised | 141 | 0 | 0 | 100% |

The fixture and labels were frozen in `452c5c4` before the matcher changes in `c9c8c9a`. To reproduce the first row, run the current field evaluator with the code from the fixture commit in a separate directory. The same author designed both the tests and matcher around known risks. Treat this result as regression evidence, not an unbiased estimate for new apps.

### First evaluation on held-out reports

After freezing the matcher in `eb574f4`, I generated and committed [four new synthetic exports](tests/fixtures/holdout) before scoring. The first run grouped 346 reports from 48 simulated faults into 60 issues. It correctly joined 1,156 pairs, wrongly joined none and missed 71 (97.02% pairwise F1). Seven faults split. This set subsequently became a regression fixture. Ordered caller alignment now recovers all 1,227 pairs. The generator and matcher share an author, and the sample covers only three defect families.

### Historical synthetic evaluations

Expedition scored 75.60% F1 at 5839708. A separate unit test exposed a candidate lookup gap for simultaneous package and method changes. After that fix, Foundry was authored and committed before scoring the second matcher. It recovered 544 of 709 pairs with one incorrect join. Seven of 14 faults fragmented. All 100 within-week shuffles preserved both membership and IDs. See [the first results and limitations](docs/identity.md). Neither fixture measures performance on private apps.

Both sets now serve as regression checks. Version 1.1 scored 98.40% on Expedition and 96.20% on Foundry.

### External evaluation

| Dataset | Reports | Previous F1 | Version 1.1 F1 |
|---|---:|---:|---:|
| JetBrains SlowOps, original | 214 | 25.97% | 75.85% |
| JetBrains SlowOps, additional | 769 | 42.06% | 42.18% |
| Eclipse fingerprint agreement, original | 628 | 9.47% | 53.26% |
| Eclipse fingerprint agreement, additional | 640 | 9.50% | 39.70% |

The original cohorts informed development. On the additional SlowOps records, precision rose from 36.58% to 96.52% while recall fell from 49.48% to 26.99%. Expect fewer unrelated joins and more fragmented issues on similar workloads. Eclipse keys measure agreement with another grouping system. Neither desktop dataset estimates mobile accuracy. [Failure analysis](docs/deep-paths.md) · [Disjoint evaluation](docs/validation.md)

### Optional browser regression suite

Install Chrome and Node.js 22 or later, activate the Python environment and put the four exports in `data/`. Run these commands from the repository root.

```sh
npm install --prefix tests --no-save playwright@1.66.1 axe-core@4.14.1
python -m tests.browser
```

Chrome is the default. To repeat the suite with Playwright’s Firefox and WebKit builds, run each separately.

```sh
tests/node_modules/.bin/playwright install firefox webkit
BROWSER_ENGINE=firefox python -m tests.browser
BROWSER_ENGINE=webkit python -m tests.browser
```

WebKit runs separately from the Safari app. The copy tests overwrite the clipboard with a test issue ID and trace. Chrome checks the clipboard contents directly. Firefox and WebKit verify the text passed to a successful clipboard write.

The suite starts a temporary local server on an allocated port and uses a disposable database. It checks imports, ranking details, filters, tooltips, comparisons, pagination, keyboard navigation, accessibility, responsive layouts, historical snapshots, reset and re-import. It checks the first import, issue list, detail, comparison, reset and upload views at 37 viewport sizes from 280 to 3440 pixels wide, including landscape phones. The normal app needs no Node.js installation.

## Assumptions and boundaries

- Each confirmed import is a week, even across overlapping releases. A recognized export with no additions requires separate confirmation. Files without boundaries are rejected.
- Use UTF-8 text, a single-token ID, timezone-aware ISO time, release, device, yes/no crashed flag and a recognizable stack. JVM traces are the primary target. The fallback extracts symbols from some JavaScript, native and Python frames. Unresolved addresses, obfuscated functions and major rewrites can still fragment groups. Line endings are normalized. Requests including multipart overhead must fit 256 MiB.
- First valid report per exact ID wins. Unknown users add no people. Counts reflect observed IDs only. Quiet does not establish a fix.
- The matcher receives only traces. The labelled sample is for evaluation. See [DESIGN.md](DESIGN.md) for known grouping risks.

## AI assistance

OpenAI Codex used the supplied research, existing baselines and assignment to develop the matcher, implement the application, write and run tests, automate browser checks, record the demonstration and draft documentation. The labelled examples and authored regression cases informed rule selection. Codex also authored the separate synthetic holdout after the matcher was frozen. OpenAI image generation provided the decorative first-run artwork. The silent Chrome recording shows the version 1.1 inspector and evaluation results. No model runs during import or review.
