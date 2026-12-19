# Trace Ledger

[![CI](https://github.com/sushanttiwari-14/trace-ledger/actions/workflows/ci.yml/badge.svg)](https://github.com/sushanttiwari-14/trace-ledger/actions/workflows/ci.yml)

Trace Ledger groups weekly crash reports and caught errors into issues, ranks them by how many people they affect this week, and keeps each issue’s ID stable across imports. Reports stay on your machine.

**[Watch the 2 min 29 sec demo in your browser](https://sushanttiwari-14.github.io/trace-ledger/)** · [Run locally](#reviewer-quick-start) · [Design decisions](DESIGN.md) · [Results](#results)

The four Inito exports produced **24,410 accepted reports across 42 predicted issues**. On the 500 labelled reports from week one, the matcher recovered all 6,922 matching pairs with no incorrect joins. Only those 500 reports have ground truth.

![Week three with ranked issues on the left and the selected issue’s impact, timeline and stack trace on the right](docs/dashboard.png)

## Reviewer quick start

### Download the desktop app

[Apple Silicon Mac](https://github.com/sushanttiwari-14/trace-ledger/releases/download/v1.1.1/Trace-Ledger-macOS-arm64.zip) · [Windows x64](https://github.com/sushanttiwari-14/trace-ledger/releases/download/v1.1.1/Trace-Ledger-Windows-x64.zip) · [Checksums](https://github.com/sushanttiwari-14/trace-ledger/releases/download/v1.1.1/SHA256SUMS.txt)

Extract the ZIP and open **Trace Ledger**. The launcher opens the app in your browser and includes Python. Choose **Quit** in the launcher to stop it.

The Mac build is ad hoc signed without notarization. The Windows build is unsigned. If launch is blocked, use the source instructions below. Before upgrading, check [history compatibility](docs/desktop.md#local-data).

### Run from source

On macOS or Linux, install Git and Python 3.9 or later with pip and SQLite. From a terminal, run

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

Developed on macOS 26.7 (Apple Silicon) with Python 3.9.6 and Chrome. CI covers Linux with Python 3.9, 3.12 and 3.14 and macOS with 3.14.

## Review the four weeks

1. **Get the reports.** Extract [Inito’s sample ZIP](https://github.com/Inito-Team/hiring-assignments/raw/main/crash-report-categoriser/sample-data.zip). For a smaller example, use [the included synthetic exports](tests/fixtures/field) in order from `w1.txt` to `w4.txt`.
2. **Import week one.** Drop `reports-week1.txt` onto the page and confirm. Expect 5,525 added, 54 duplicates and 19 invalid reports. Expand the receipt to see why records were skipped.
3. **Inspect an issue.** Compare weekly users with cumulative users. Choose a matched report and expand **Compare traces** to see which calls are shared or different. The first report in an issue has no earlier match.
4. **Follow the same ID.** Import weeks 2, 3 and 4 individually, in order. Press `/` to search by title or ID. In week three, filter by **Back** to find the issue that returned after a gap. Use the week selector to revisit earlier snapshots.
5. **Switch datasets.** Choose **Local Storage → Reset history** and confirm. This clears the current database. The ID sequence continues so old links cannot point to unrelated issues.

| Status | What it means for the selected week |
|---|---|
| New | First appearance |
| Ongoing | Present this week and last week |
| Back | Present again after at least one week away |
| Quiet | Seen previously and absent this week |

**Ranking.** The issue affecting the most distinct known users this week comes first. Ties use users who crashed, then report count, then issue ID. An issue’s rank can change while its ID stays the same.

## Results

### Official weekly imports

| Week | Added | Duplicate | Invalid | New | Ongoing | Back | Quiet | Disk import |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5525 | 54 | 19 | 37 | 0 | 0 | 0 | 1.283 s |
| 2 | 6275 | 71 | 19 | 4 | 36 | 0 | 1 | 1.831 s |
| 3 | 6272 | 52 | 19 | 1 | 37 | 1 | 3 | 1.647 s |
| 4 | 6338 | 76 | 19 | 0 | 36 | 0 | 6 | 2.290 s |

The issue counts and statuses are predictions. One local run peaked at 63.9 MiB RSS. The 95th percentile for 30 warm overview queries was 45.6 ms. Import times vary by machine. Inito’s private datasets were unavailable.

### Synthetic regression checks

| Fixture | Reports | First pairwise F1 | Current pairwise F1 |
|---|---:|---:|---:|
| [Field](tests/fixtures/field) | 88 | 86.90% | 100% |
| [Four exports](tests/fixtures/holdout) | 346 | 97.02% | 100% |
| [Expedition](tests/fixtures/expedition) | 116 | 75.60% | 98.40% |
| [Foundry](tests/fixtures/foundry) | 145 | 86.76% | 96.20% |

These fixtures informed development. The [identity evaluation](docs/identity.md) records the original scores, split and mixed groups, lifecycle accuracy and 100 within-week shuffles. The [engineering notes](docs/engineering.md) compare matching rules and parser coverage.

### External evaluation

| Dataset | Reports | Previous F1 | Version 1.1 F1 |
|---|---:|---:|---:|
| JetBrains SlowOps, original | 214 | 25.97% | 75.85% |
| JetBrains SlowOps, additional | 769 | 42.06% | 42.18% |
| Eclipse fingerprint agreement, original | 628 | 9.47% | 53.26% |
| Eclipse fingerprint agreement, additional | 640 | 9.50% | 39.70% |

The original cohorts informed development. On the additional SlowOps records, precision rose from 36.58% to 96.52% while recall fell from 49.48% to 26.99%. Expect fewer unrelated joins and more fragmented issues on similar workloads. Eclipse keys measure agreement with another grouping system. Neither desktop dataset estimates mobile accuracy. [Failure analysis](docs/deep-paths.md) · [Disjoint evaluation](docs/validation.md)

## How it works

```text
Browser → Waitress / Flask → ledger.py → SQLite
                              ├── reader.py   validate one record at a time
                              └── matcher.py  assign IDs from trace evidence
evaluate.py ───────────────────── matcher.py  score against separate labels
```

The browser receives a ranked list and one inspector. Changing issues fetches just the inspector HTML. Import receipts, reports, decisions and signature aliases commit together. The first launch after a matcher upgrade refreshes legacy signature keys without changing historical memberships. Use a fresh database to reproduce grouping from scratch.

The source installation stores history in `~/.trace-ledger/history.sqlite`. Desktop uses `~/.trace-ledger/desktop.sqlite`. Set `LEDGER_DB` to choose a different path. Traces are readable on disk and reset is logical deletion. If an import is interrupted, reload and check the receipt before retrying.

## Verify

Run from the repository root with the virtual environment active. Tests use disposable databases. Two official-data tests skip when the sample files are absent.

```sh
python -m unittest -v
python field_eval.py
python field_eval.py tests/fixtures/holdout/exports
python identity_eval.py tests/fixtures/foundry
python experiments.py
python stress.py
```

For the official evaluation, place all five extracted text files directly in `data/`. The labelled sample is for scoring only. The disk benchmark imports all four weeks into a temporary database on macOS or Linux.

```sh
python evaluate.py --sweep
python benchmark.py
```

<details>
<summary>Optional browser tests and accessibility checks</summary>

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

</details>

## Assumptions and boundaries

- Each confirmed import is a week, even across overlapping releases. A recognized export with no additions requires separate confirmation. Files without boundaries are rejected.
- Use UTF-8 text, a single-token ID, timezone-aware ISO time, release, device, yes/no crashed flag and a recognizable stack. JVM traces are the primary target. The fallback extracts symbols from some JavaScript, native and Python frames. Unresolved addresses, obfuscated functions and major rewrites can still fragment groups. Line endings are normalized. Requests including multipart overhead must fit 256 MiB.
- First valid report per exact ID wins. Unknown users add no people. Counts reflect observed IDs only. Quiet does not establish a fix.
- The matcher receives only traces. The labelled sample is for evaluation. See [DESIGN.md](DESIGN.md) for known grouping risks.

## AI assistance

OpenAI Codex used the supplied research, existing baselines and assignment to develop the matcher, implement the application, write and run tests, automate browser checks, record the demonstration and draft documentation. The labelled examples and authored regression cases informed rule selection. Codex also authored the separate synthetic holdout after the matcher was frozen. OpenAI image generation provided the decorative first-run artwork. The silent Chrome recording shows the version 1.1 inspector and evaluation results. No model runs during import or review.
