# Grouping experiments and input coverage

## What changed the result?

Run `python experiments.py` from the checkout. It uses the production importer with temporary policy substitutions on the two regression fixtures. The original commit b644b5f separately scored 97.02% on the 346 reports. Every policy below recovered all 141 pairs on the smaller fixture and made zero incorrect joins on both. The first five disable the new alignment rule. Input order here means the first appearance of each distinct signature. Historical exact matches and the original ordered similarity rule remain active.

| Weekly policy | Missed pairs on 346 | F1 |
|---|---:|---:|
| Input order | 71 | 97.02% |
| Lexical signature | 60 | 97.49% |
| Central path first | 40 | 98.34% |
| Longest distinct path first | 109 | 95.35% |
| Longest plus weighted frame overlap | 109 | 95.35% |
| Longest plus aligned callers | 0 | 100% |
| Alignment and weights | 0 | 100% |

Centrality averages frame support within an exception, message and operation bucket. It approximates a representative path without computing a pairwise distance matrix. The intermediate frequency tie-break at 846edd9 also missed 109 pairs. Long traces can contain extra infrastructure, so length alone was a poor predictor. Alignment skips dispatch methods and checks the first remaining caller with the failing class and compatible operation. A stable ID tie-break makes replay reproducible. Labels never enter the importer.

[TraceSim](https://arxiv.org/abs/2009.12590) combines term weighting, edit distance and learning. Our simpler experiment used weighted Dice overlap, requiring two shared calls. Each distinct weekly signature votes once per frame, with weight log((N+1)/(df+1))+1. Historical-only frames retain prior weekly weights in the experimental process. Weighting brought no additional recall here. Avoiding an extra threshold and a changing corpus also makes old decisions easier to reproduce. [Sentry fingerprints](https://docs.sentry.io/concepts/data-management/event-grouping/) informed the exact key. [Crashlytics](https://firebase.google.com/docs/crashlytics/) groups related paths into issues and variants. The inspector already compares occurrences with exemplars, so a separate variants browser would duplicate part of that workflow.

See [identity evaluation](identity.md) for strict snapshot scoring and the blind synthetic evaluations. Repeatable assignments can still be wrong. Permuting conflicting valid records with one ID changes the accepted data by design. Reordering whole weeks changes history.

## Parser compatibility

| Input | Treatment and limits |
|---|---|
| Java and Kotlin | Symbolic calls, Native Method, Unknown Source and explicit cause chains. Ignore indented suppressed branches for matching. Coroutine symbols remain visible. |
| JavaScript | Named V8 calls including async and aliases, URL positions and function@location. No source map resolution. |
| Dart | Numbered functions with a Dart source location. |
| iOS and native | Indexed symbolicated calls and Android PC frames. Raw PCs can fragment across builds. |
| Python | File and line records. Standard traceback header with trailing exception reverses caller order. Nested Python exception chains have limited support. |
| Partial input | Require at least one recognizable frame. Keep available calls, reject prose and incomplete call parentheses. Unknown formats can fail validation. |
| Metadata | UTF-8 including initial BOM, mixed CR/LF, optional users, extra keys, Unicode, fractional times and explicit offsets. Reject conflicting fields, damaged headers and missing required values. |

## Cost of reproducibility

Local macOS runs of `python benchmark.py` on the same official files, each in a temporary disk database. Timing varied under concurrent test load. These are observations from single runs, not controlled speedup estimates.

| Measurement | b644b5f | 8f6b57c |
|---|---:|---:|
| Four imports | 4.804 s | 7.051 s |
| Peak process RSS | 43.9 MiB | 63.9 MiB |
| Overview p95, 30 uncached queries | 85.8 ms | 45.6 ms |
| Reset | 265 ms | 220 ms |

Temporary staging costs writes and memory. It keeps raw reports out of Python collections, with one dictionary entry per signature. Explicit issue selection can reuse one overview keyed by database path, transactional revision and week. A token change invalidates reuse. Concurrent misses may compute twice. Title disambiguation uses one founder query instead of one query per collision. Distinct-user aggregation still scans history on a miss, and the chart loads the selected week's timestamps.

Matcher-only stress runs before and after the alignment change, in seconds, were 0.128/0.199 for 10,000 changing IDs, 0.073/0.109 for 5,000 unrelated packages, 0.017/0.025 for 1,000 shared-validator paths and 0.720/0.799 for 50 traces with 10,000 recursive calls each. Richer parsing adds cost. These tests do not simulate 1,000× production volume.
