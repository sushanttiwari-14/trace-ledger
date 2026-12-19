# First evaluation after freezing the matcher

The matcher and evaluator were committed in `eb574f4`. The generator, a single random seed, all four exports and labels were committed in `c1730a4` before scoring. There was no seed selection, retry or subsequent matcher tuning. Labels identify an app, feature and simulated defect. The generator never imports Trace Ledger. The evaluator checks complete ID coverage and opens the labels only after all imports.

Run from the repository root with the Python environment activated.

```sh
d=tests/fixtures/holdout
python field_eval.py "$d/exports"
scratch=$(mktemp -d)
python "$d/generate.py" "$(cat "$d/seed.txt")" "$scratch/exports"
diff -ru "$d/exports" "$scratch/exports"
```

The checked-in exports are authoritative. Reproduction used Python 3.9.6. Random sampling can differ across Python versions.

| Reports | Faults | Predicted issues | Correct pairs | Wrong joins | Missed pairs |
|---:|---:|---:|---:|---:|---:|
| 346 | 48 | 60 | 1,156 | 0 | 71 |

Pairwise precision was 100%, recall 94.21% and F1 97.02%. Seven faults split. Five were stale-cache faults, where the generator changes both the cache method and UI caller in the same release. Scheduler frames and missing callers also vary. Relaxing the shared-call rule could recover matches at the cost of joining distinct faults.

This was held out from matcher development. The same author created the generator and implementation. These synthetic JVM examples model three defect families across four fictional apps. They cannot establish accuracy on independently collected crashes. Future work informed by these results should treat the exports as regression data and reserve fresh inputs for evaluation.
