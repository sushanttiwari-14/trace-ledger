# Deep stacks in version 1.1

## What went wrong

A logging function can report failures from dozens of features. In the original [SlowOps sample](slowops.md), 213 of 214 reports begin at the same logging method. Median depth was 69 frames. Version 1.0 preserved only ten distinct application calls. Matching even that entire prefix grouped many unrelated downstream paths. Conversely, demanding equality all the way to the last caller can split a single operation invoked through different entry points.

The [Eclipse adapter](final-evaluation.md) supplies calls without an exception or message. Median depth was 46 frames. Previously a single shared failure function could qualify, so different operations at the same site merged. Even after preserving every input symbol, 317 pairs with identical ordered calls have different reference fingerprints. The symbols alone cannot distinguish those cases. The keys are proxies, not adjudicated faults.

## Choice of evidence

[Shibaev et al.](https://arxiv.org/abs/2412.14802) describe the SlowOps corpus and evaluate stack deduplication. [TraceSim](https://arxiv.org/abs/2009.12590) motivates discounting common frames and accounting for order. Our smaller rule uses no training and confines rarity weighting to deep, typed diagnostic paths. Previously, indiscriminate weighting showed no benefit on the shorter [regression fixtures](engineering.md).

- For frame-only reports keep every available symbol, including framework calls and repetitions. Require equality after removing source locations. This sacrifices tolerance for changed callers when there is no independent exception evidence.
- For recognized diagnostic sinks without message or operation, retain the whole application path. Paths up to ten calls still require exact signatures. For longer paths require the same exception and first two functions. Count each distinct diagnostic path once across history and the incoming week, before assigning any new reports.
- Each unique function receives weight 1 + log((paths + 1)/(paths containing it + 1)). Require twice the shared weight divided by total weight of the two paths to reach 0.80. Require at least three shared functions and at least 80% of shared functions to occur in the same relative order, considering first appearances. This permits occasional inserts while ruling out reversal of an otherwise identical function set. The cutoff is a heuristic, not a confidence estimate.
- Match against founders. Multiple qualifying issues stay ambiguous. Existing exact signatures keep their identities. Historical memberships never move. Index version 5 rebuilds old aliases from all stored traces so a path hidden behind an earlier ten-call key is still recognized.

## Original cohorts

These records informed development. All scores here are regression measurements. See [new disjoint samples](validation.md) for the comparison after freezing 5ca040e.

| Policy | SlowOps F1 | Eclipse fingerprint F1 |
|---|---:|---:|
| Version 1.0 | 25.97% | 9.47% |
| Exact ten distinct calls only | 25.97% | 28.01% |
| Complete normalized signature only | 51.15% | 53.26% |
| Unweighted diagnostic overlap, exact frame-only | 72.36% | 53.26% |
| Version 1.1 | 75.85% | 53.26% |

The [SlowOps run](slowops-v11.json) reduced extra pairs from 3,016 to 15 but increased misses from 97 to 241. Requiring all shared calls to stay ordered reduced F1 to 65.02% in an intermediate run. The [Eclipse run](eclipse-v11.json) reduced extra pairs from 3,531 to 317, with six misses instead of five. All 100 permutations in each cohort preserved IDs and groups.

After preparing both datasets as linked above, run

```sh
python -m tests.path_analysis work/slowops
python -m tests.path_analysis work/aeri
python identity_eval.py work/slowops
python identity_eval.py work/aeri
```

The policy comparison prints group count, correct pairs, incorrect joins, missed pairs and F1. The first two exact policies operate directly on signatures. The final two run the four weekly transactions. Version 1.0 results come from the prior revision.

## Compatibility and costs

Comparing 3aab6bb with 5ca040e on the official four exports and the Field, Holdout, Expedition and Foundry fixtures gave identical receipts, report assignments, internal keys, exemplars, reasons and ranked overviews after all 20 imports. This check covers those exports only. Full paths increase memory and storage use. A common diagnostic prefix can still create a large candidate set. The new rule can split genuine issues that follow very different routes. It cannot repair earlier incorrect assignments in a saved database.
