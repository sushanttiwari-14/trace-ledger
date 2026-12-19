# Measuring identity recovery

Run `python identity_eval.py tests/fixtures/holdout/exports` from the repository root. The baseline uses the same script copied into an archive of b644b5f. Use LF exports with newline-terminated blocks and identical copies for duplicates. A conflicting valid duplicate intentionally depends on which payload appears first.

Each trial imports four files into fresh in-memory SQLite and compares every saved overview with its historical projection after week four. Receipt triples are accepted, duplicate and invalid counts. Missing or unexpected accepted IDs fail evaluation. The labels file maps accepted report IDs to underlying faults. Gold week and release membership use the accepted rows, so separately verify receipts and parsing. The unshuffled trial measures elapsed import and snapshot-check time with allocation tracing enabled and peak traced Python allocations, excluding fixture loading, SQLite native memory and scoring.

Pair metrics count unordered report pairs. Cross-release is recovered versus possible same-fault pairs with different releases. A fragmented fault spans multiple issues and a contaminated issue contains multiple faults. For each weekly prefix, map predicted to gold only by identical cumulative report sets. An exact set with correct status earns one hit. All remaining predicted statuses count as false and remaining expected statuses as missed, even for pure fragments. Divide pooled hits separately by gold and predicted totals. This deliberately strict identity metric can penalize an early split for every subsequent week. Aggregate status differences alone can mask offsetting errors.

Seeds 0–99 independently shuffle blocks within each week using one Python Random stream per trial. Ranges give minimum, median and maximum. Stable partitions count trials matching the entire original partition regardless of issue numbering. Stable IDs additionally require identical report-to-ID mappings. Since each report has one fixed arrival week and persists, these mappings also determine all historical prefixes.

## Results

The [archived baseline](identity-before.json) recovered 41/48 faults, with 7 fragmented faults, no contamination and 839/903 recovered cross-release pairs. Only 7/100 shuffled trials reproduced the partition, and none reproduced all IDs. Pair F1 ranged from 93.44% through a median 96.98% to 98.34%. The [revised regression run](identity-after.json) recovered all 48, including 903/903 cross-release pairs, with identical partitions and IDs in all trials. Strict lifecycle hits rose from 167/180 gold and 167/200 predicted to 180/180 on both sides.

### Expedition

After matcher freeze 5839708 and methodology freeze c9e8087, a separate synthetic scenario was authored and committed at 43d9655 before evaluation. Each scripted fault has a fixed schedule and preassigned identity independent of matching. Examples include distinct raster operations reaching one Python lookup, a renamed Dart berth allocator, symbolicated sensor failures, asynchronous chart requests and wrapped permit errors. The four weeks each include one identical duplicate and one invalid record. Some traces lose callers and some users are unknown.

The [first score](expedition-first.json) on 116 accepted reports gave 18 issues for 13 faults. Six were exact, six fragmented and one predicted group contaminated. Of 508 gold pairs, 364 were recovered and 144 missed, with 91 incorrect joins. Precision was 80%, recall 71.65% and F1 75.60%. Only 236/380 cross-release pairs survived. Strict lifecycle hits were 31/48 gold and 31/54 predicted. All 100 shuffles preserved partitions, IDs and accuracy. The original trial took 62 ms and peaked at 200,628 traced bytes.

The sample is small, deliberately challenging and repetitive. Its designer knew the project requirements. It is neither independently collected telemetry nor a prediction of private benchmark performance. The first run was preserved without tuning. To reproduce separately, run `python identity_eval.py tests/fixtures/expedition`.

### Foundry, final freeze

An independent package-move regression test exposed a candidate lookup defect after Expedition was scored. Its first score above remains tied to 5839708. After the fix and freeze at 8f6b57c, a new synthetic factory scenario was authored and sealed at 7519ef0 before scoring. The same evaluator was used. The two samples differ, so their score difference cannot measure the effect of the fix.

The new labels distinguish machine-specific start failures behind a shared guard, database operations and two print producers. Some reports lose the very caller that distinguishes the machine, making those individual labels ambiguous from trace evidence alone. Other cases include recursive Dart scheduling, JavaScript rack operations, native painting and Python shift parsing. Each week adds one identical duplicate and one malformed block. The author knew earlier results, but generated labels from scenarios before running Foundry. These are synthetic tests with repeated templates and few independent faults.

[First Foundry result](foundry-first.json) for 145 accepted reports and 14 faults yielded 22 issues, seven exact recoveries, seven fragmented faults and one contaminated issue. Of 709 gold pairs, 544 were recovered, 165 missed and one unrelated pair joined. Precision was 99.82%, recall 76.73% and F1 86.76%. Cross-release recovery was 365/509. Strict lifecycle hits were 39/53 gold and 39/68 predicted. All 100 permutations agreed on IDs and partitions. The unshuffled trial took 74 ms with 231,611 traced peak bytes. Reproduce with `python identity_eval.py tests/fixtures/foundry`.

## Desktop release regression checks

Matcher 37b023b was frozen before the external evaluation. Expedition and Foundry informed development in this round. Keep their first scores above for historical context. The current scores below measure regression coverage only.

| Fixture | First F1 | Current F1 | Correct / wrong / missed pairs | Exact faults | Cross-release pairs | Strict hits / gold / predicted |
|---|---:|---:|---|---|---|---|
| [Expedition](expedition-regression.json) | 75.60% | 98.40% | 492 / 0 / 16 | 11/13 | 364/380 | 45 / 48 / 51 |
| [Foundry](foundry-regression.json) | 86.76% | 96.20% | 658 / 1 / 51 | 10/14 | 479/509 | 45 / 53 / 61 |

Both preserved the entire partition and numeric IDs in 100/100 permutations. Run the commands above from the current checkout for these results. Use 5839708 for the original Expedition matcher and 8f6b57c for the original Foundry matcher, with the respective fixtures and evaluator from this checkout.

The first attempt to recognize Python source-file moves raised Expedition incorrect joins from 91 to 130. The JVM same-class rule was treating distinct Python functions in a module as renames. The revised matcher requires the same Python function when comparing two Python failure sites. A file move still needs a shared caller and descriptive message. Single-caller matches with completely renamed operations remain unsafe. Missing callers can make separate faults indistinguishable.

Other changes require matching method, route, status and leading calls for shortened HTTP stacks. For a relocated helper, require the same local helper symbol and a non-generic caller with a descriptive message. For a rewritten failure site, two distinct ordered class and method symbols must survive relocation and the descriptive message must match without numeric placeholders. Generic dispatchers do not count toward this pair. These rules retain the cause and operation gates and the ambiguity policy.
