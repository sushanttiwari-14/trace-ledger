# External evaluation protocol

Egor Shibaev, Denis Sushentsev, Yaroslav Golubev and Aleksandr Khvorov published [SlowOps v1](https://zenodo.org/records/14364858) under Apache 2.0 in December 2024. We use developer-reviewed IntelliJ slow-operation issue categories as external labels. These are desktop JVM assertions, not mobile crashes. [TraceSim](https://github.com/akhvorov/TraceSim) documents a pair-label interface but its source tree did not supply a comparable four-week corpus.

After freezing 37b023b, select every complete report in the first MiB of SlowOps.zip falling in the four UTC weeks starting Monday 20 June 2022, the first archived report's Monday. Sort each week chronologically. Retain all names, replace source locations with Unknown Source and use original errors. Release and device are unknown. Encode the assertion as caught and omit users. Cross-release and user metrics are unavailable. Lookup labels from state.csv by report ID. Neither labels nor predictions drive sampling. This archive-prefix convenience sample is biased by archive order, time and one product family. There is no estimate of accuracy on all SlowOps reports or unseen mobile applications.

The adapter pins both source byte ranges by SHA-256. No reports are redistributed. The 214 report IDs map to 69 labels, with 68, 40, 43 and 63 records per week. The generated labels.json SHA-256 is 3c55ca7261918b29e14f24a78f2a7ab4b2b8bfbc349f1000e336cb3c8fb8d860. Compare the frozen matcher with archived 5a0e1eb using the same [metrics and 100 shuffles](identity.md), without tuning.

```sh
python -m tests.slowops work/slowops
python identity_eval.py work/slowops
```

Use a new output directory each time. The download requires HTTPS range support.
