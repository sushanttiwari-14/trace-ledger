# Disjoint archive continuation

Protocol fixed before scoring. Use the next contiguous MiB of the original [SlowOps](slowops.md) and [Eclipse](final-evaluation.md) archives. The adapter pins byte ranges, reassembles the record spanning the first boundary, drops incomplete tails and excludes every previously complete record by content. SlowOps also excludes original IDs. Eclipse lacks a report ID field, so synthetic IDs start after the first cohort. No raw incidents are committed.

All new SlowOps records fall in August, outside the original calendar window. Use four UTC weeks starting Monday 8 August 2022, the earliest new event’s Monday, with the original developer categories. Keep the first Eclipse stack only, partition into four chronological batches and use pre-existing fingerprints as proxy labels. Apply the same symbol transformations and missing metadata conventions as the original adapters. Neither cohort tests cross-release continuity. These disjoint records still share products and may share defects or paths with earlier records. Archive order biases both samples.

Use an unused directory, with HTTP range support. Run the same identity evaluator against each directory on 3aab6bb and the frozen release revision. Each run includes 100 within-batch shuffles. Labels stay separate from production code.

```sh
python -m tests.validation work/continuation
python identity_eval.py work/continuation/slowops
python identity_eval.py work/continuation/eclipse
```

| Cohort | Reports | Labels | SHA-256 of labels.json |
|---|---:|---:|---|
| SlowOps | 769 | 103 | `3f08035a616a1bba0c70b0a5eaca7b921e296192de0130f0a7889b9d81e84179` |
| Eclipse | 640 | 572 | `8a5407bf5f9acb56eb847187f0c2c4ec2b7354e7674c5836445cca5852c9e362` |

Eclipse's alternate key differs here. Only the preselected primary fingerprint is scored. SlowOps activity is skewed across weeks (36, 65, 94 and 574 reports).

## First comparison

After protocol commit 381952b, we tested 3aab6bb and 5ca040e on the same inputs. The following scores count unordered pairs across the entire history.

| Sample and revision | Groups | Exact | Split labels | Mixed groups | Correct | Extra | Missed | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SlowOps 3aab6bb | 80 | 29 | 20 | 20 | 5,239 | 9,082 | 5,350 | 36.58% | 49.48% | 42.06% |
| SlowOps 5ca040e | 188 | 58 | 35 | 14 | 2,858 | 103 | 7,731 | 96.52% | 26.99% | 42.18% |
| Eclipse 3aab6bb | 287 | 202 | 3 | 75 | 186 | 3,529 | 14 | 5.01% | 93.00% | 9.50% |
| Eclipse 5ca040e | 492 | 444 | 6 | 32 | 183 | 539 | 17 | 25.35% | 91.50% | 39.70% |

The 0.12 percentage point SlowOps F1 change masks a large trade-off. The revision removed 8,979 incorrect pairs but missed 2,381 more correct pairs. Exact category recovery doubled while fragmentation also increased. Pair metrics weight large categories quadratically. The Eclipse sample shows substantially better fingerprint agreement with three additional missed pairs. Its labels remain a proxy for developer judgement. These results were recorded after the matcher freeze and did not guide adjustments.

Every run preserved partitions and numeric IDs across 100 of 100 shuffles, with unchanged F1. Strict [lifecycle recovery](identity.md), dividing exact identity-and-status hits by expected statuses, rose from 23.81% to 61.38% on SlowOps and 38.60% to 78.97% on Eclipse. Dividing by predicted statuses instead gives 31.25% to 34.42% and 72.41% to 90.91% respectively.
