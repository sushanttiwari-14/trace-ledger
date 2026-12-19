# Eclipse AERI external proxy evaluation

After freeze 35bb7d8, use the first MiB of incidents.zip inside Anonymous (2020), [Does Unit-Tested Code Crash? A Case Study of Eclipse, replication package](https://zenodo.org/records/3610822), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapter pins the source range and transforms all complete records into four equal chronological batches. No raw incidents are redistributed.

All 628 records have a first stack. Preserve its class and method names, omit source locations and any further stacks, keep timestamps and build ID, use unknown device, omit user and mark every event caught for format compatibility. Exception messages and classes are unavailable as reliable inputs. Use the top-level fingerprint as a **proxy** label. The alternate fingerprint2 induces the same partition. There are 571 keys and 190 within-key pairs. Generated labels.json SHA-256 is 833e8495328fb28eeb92b56d6e3e3b5d5e62b2aac9243b0533f4984bac2c8e4e.

Compare 35bb7d8 with 5a0e1eb using the unchanged [identity evaluator](identity.md) and 100 shuffles. The four batches span March through July 2016, not four calendar weeks. Lifecycle describes batch presence only. One build precludes cross-release evaluation. This is an archive-prefix sample from a single Java desktop product. Fingerprint agreement measures similarity to a pre-existing grouping convention. Neither key establishes developer-verified root causes.

```sh
python -m tests.aeri work/aeri
python identity_eval.py work/aeri
```

Choose a new output directory. The source must support HTTPS byte ranges.
