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
