# Eclipse AERI external proxy evaluation

After freeze 35bb7d8, use the first MiB of incidents.zip inside Anonymous (2020), [Does Unit-Tested Code Crash? A Case Study of Eclipse, replication package](https://zenodo.org/records/3610822), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapter pins the source range and transforms all complete records into four equal chronological batches. No raw incidents are redistributed.

All 628 records have a first stack. Preserve its class and method names, omit source locations and any further stacks, keep timestamps and build ID, use unknown device, omit user and mark every event caught for format compatibility. Exception messages and classes are unavailable as reliable inputs. Use the top-level fingerprint as a **proxy** label. The alternate fingerprint2 induces the same partition. There are 571 keys and 190 within-key pairs. Generated labels.json SHA-256 is 833e8495328fb28eeb92b56d6e3e3b5d5e62b2aac9243b0533f4984bac2c8e4e.

Compare 35bb7d8 with 5a0e1eb using the unchanged [identity evaluator](identity.md) and 100 shuffles. The four batches span March through July 2016, not four calendar weeks. Lifecycle describes batch presence only. One build precludes cross-release evaluation. This is an archive-prefix sample from a single Java desktop product. Fingerprint agreement measures similarity to a pre-existing grouping convention. Neither key establishes developer-verified root causes.

```sh
python -m tests.aeri work/aeri
python identity_eval.py work/aeri
```

Choose a new output directory. The source must support HTTPS byte ranges.

## First scores

The adapter and labels digest were committed in 0a3d1d1 before scoring. Each batch added 157 records with zero duplicates and zero invalid records. For both versions all 100 shuffles preserved the original partition, IDs, issue count and F1. F1 below therefore also gives the minimum, median and maximum.

| Measure | 5a0e1eb | 35bb7d8 |
|---|---:|---:|
| Predicted groups | 278 | 289 |
| Exact fingerprint groups | 197 | 206 |
| Fragmented fingerprint groups | 4 | 5 |
| Contaminated predicted groups | 73 | 73 |
| Correct pairs | 186 | 185 |
| Extra pairs | 3,628 | 3,531 |
| Missed pairs | 4 | 5 |
| Precision | 4.88% | 4.98% |
| Recall | 97.89% | 97.37% |
| Pairwise F1 | 9.29% | 9.47% |
| Strict status hits / expected | 524/1,442 | 552/1,442 |
| Strict status hits / predicted | 524/740 | 552/768 |
| Traced trial elapsed | 0.874 s | 1.081 s |
| Peak traced Python bytes | 2,408,903 | 2,660,880 |

The small increase in agreement does little to close the precision gap. Of 501 pairs with exactly identical complete first-stack symbol sequences, 317 had different external fingerprints. The adapter discards additional stacks and source positions, so some external distinctions are unavailable even before matching. But that accounts for only part of the 3,531 extra pairs. Shared stack paths remain a substantial over-grouping risk.

<details><summary>Complete first-run evaluator output</summary>

~~~json
{
  "issues": 278,
  "exact": 197,
  "fragmented": 4,
  "contaminated": 73,
  "correct": 186,
  "wrong": 3628,
  "missed": 4,
  "precision": 0.04876769795490299,
  "recall": 0.9789473684210527,
  "f1": 0.09290709290709291,
  "receipts": [
    [
      157,
      0,
      0
    ],
    [
      157,
      0,
      0
    ],
    [
      157,
      0,
      0
    ],
    [
      157,
      0,
      0
    ]
  ],
  "weekly": [
    {
      "expected": {
        "New": 145
      },
      "actual": {
        "New": 89
      },
      "false": {
        "New": 25
      },
      "missed": {
        "New": 81
      },
      "correct": 64
    },
    {
      "expected": {
        "Quiet": 141,
        "Ongoing": 4,
        "New": 147
      },
      "actual": {
        "Ongoing": 15,
        "Quiet": 74,
        "New": 66
      },
      "false": {
        "Ongoing": 14,
        "Quiet": 18,
        "New": 14
      },
      "missed": {
        "Quiet": 85,
        "Ongoing": 3,
        "New": 95
      },
      "correct": 109
    },
    {
      "expected": {
        "Quiet": 283,
        "Ongoing": 5,
        "Back": 4,
        "New": 142
      },
      "actual": {
        "Ongoing": 18,
        "Quiet": 129,
        "Back": 8,
        "New": 63
      },
      "false": {
        "Ongoing": 17,
        "Quiet": 28,
        "Back": 8,
        "New": 11
      },
      "missed": {
        "Quiet": 182,
        "Ongoing": 4,
        "Back": 4,
        "New": 90
      },
      "correct": 154
    },
    {
      "expected": {
        "Quiet": 424,
        "Ongoing": 8,
        "Back": 2,
        "New": 137
      },
      "actual": {
        "Ongoing": 18,
        "Quiet": 191,
        "Back": 9,
        "New": 60
      },
      "false": {
        "Ongoing": 18,
        "Quiet": 46,
        "Back": 9,
        "New": 8
      },
      "missed": {
        "Quiet": 279,
        "Ongoing": 8,
        "Back": 2,
        "New": 85
      },
      "correct": 197
    }
  ],
  "cross_release": [
    0,
    0
  ],
  "seconds": 0.873547458,
  "peak_python_bytes": 2408903,
  "expected_status_accuracy": 0.3633841886269071,
  "actual_status_accuracy": 0.7081081081081081,
  "trials": 100,
  "stable_ids": 100,
  "stable_partitions": 100,
  "issues_range": [
    278,
    278.0,
    278
  ],
  "f1_range": [
    0.09290709290709291,
    0.09290709290709291,
    0.09290709290709291
  ]
}
~~~

~~~json
{
  "issues": 289,
  "exact": 206,
  "fragmented": 5,
  "contaminated": 73,
  "correct": 185,
  "wrong": 3531,
  "missed": 5,
  "precision": 0.04978471474703983,
  "recall": 0.9736842105263158,
  "f1": 0.09472606246799795,
  "receipts": [
    [
      157,
      0,
      0
    ],
    [
      157,
      0,
      0
    ],
    [
      157,
      0,
      0
    ],
    [
      157,
      0,
      0
    ]
  ],
  "weekly": [
    {
      "expected": {
        "New": 145
      },
      "actual": {
        "New": 94
      },
      "false": {
        "New": 24
      },
      "missed": {
        "New": 75
      },
      "correct": 70
    },
    {
      "expected": {
        "Quiet": 141,
        "Ongoing": 4,
        "New": 147
      },
      "actual": {
        "Ongoing": 15,
        "Quiet": 79,
        "New": 66
      },
      "false": {
        "Ongoing": 14,
        "Quiet": 17,
        "New": 14
      },
      "missed": {
        "Quiet": 79,
        "Ongoing": 3,
        "New": 95
      },
      "correct": 115
    },
    {
      "expected": {
        "Quiet": 283,
        "Ongoing": 5,
        "Back": 4,
        "New": 142
      },
      "actual": {
        "Ongoing": 18,
        "Quiet": 134,
        "Back": 8,
        "New": 65
      },
      "false": {
        "Ongoing": 17,
        "Quiet": 28,
        "Back": 8,
        "New": 11
      },
      "missed": {
        "Quiet": 177,
        "Ongoing": 4,
        "Back": 4,
        "New": 88
      },
      "correct": 161
    },
    {
      "expected": {
        "Quiet": 424,
        "Ongoing": 8,
        "Back": 2,
        "New": 137
      },
      "actual": {
        "Ongoing": 17,
        "Quiet": 200,
        "Back": 8,
        "New": 64
      },
      "false": {
        "Ongoing": 17,
        "Quiet": 48,
        "Back": 8,
        "New": 10
      },
      "missed": {
        "Quiet": 272,
        "Ongoing": 8,
        "Back": 2,
        "New": 83
      },
      "correct": 206
    }
  ],
  "cross_release": [
    0,
    0
  ],
  "seconds": 1.081108583,
  "peak_python_bytes": 2660880,
  "expected_status_accuracy": 0.3828016643550624,
  "actual_status_accuracy": 0.71875,
  "trials": 100,
  "stable_ids": 100,
  "stable_partitions": 100,
  "issues_range": [
    289,
    289.0,
    289
  ],
  "f1_range": [
    0.09472606246799795,
    0.09472606246799795,
    0.09472606246799795
  ]
}
~~~

</details>
