# External evaluation protocol

Egor Shibaev, Denis Sushentsev, Yaroslav Golubev and Aleksandr Khvorov published [SlowOps v1](https://zenodo.org/records/14364858) under Apache 2.0 in December 2024. We use developer-reviewed IntelliJ slow-operation issue categories as external labels. These are desktop JVM assertions, not mobile crashes. [TraceSim](https://github.com/akhvorov/TraceSim) documents a pair-label interface but its source tree did not supply a comparable four-week corpus.

After freezing 37b023b, select every complete report in the first MiB of SlowOps.zip falling in the four UTC weeks starting Monday 20 June 2022, the first archived report's Monday. Sort each week chronologically. Retain all names, replace source locations with Unknown Source and use original errors. Release and device are unknown. Encode the assertion as caught and omit users. Cross-release and user metrics are unavailable. Lookup labels from state.csv by report ID. Neither labels nor predictions drive sampling. This archive-prefix convenience sample is biased by archive order, time and one product family. There is no estimate of accuracy on all SlowOps reports or unseen mobile applications.

The adapter pins both source byte ranges by SHA-256. No reports are redistributed. The 214 report IDs map to 69 labels, with 68, 40, 43 and 63 records per week. The generated labels.json SHA-256 is 3c55ca7261918b29e14f24a78f2a7ab4b2b8bfbc349f1000e336cb3c8fb8d860. Compare the frozen matcher with archived 5a0e1eb using the same [metrics and 100 shuffles](identity.md), without tuning.

```sh
python -m tests.slowops work/slowops
python identity_eval.py work/slowops
```

Use a new output directory each time. The download requires HTTPS range support.

## First external result

The [baseline](slowops-baseline.json) and [frozen revision](slowops-first.json) both collapsed 69 categories into two groups. All 214 reports were accepted. Of 22,578 predicted pairs, 643 were correct and 21,935 incorrect. No true pairs were missed. Precision was **2.85%**, recall **100%** and pairwise F1 **5.54%**. One category was recovered exactly, none fragmented and one group contained multiple categories. Strict lifecycle hits were 3/176 expected and 3/7 predicted. Every shuffle preserved memberships and IDs. The revised first run took 234 ms and peaked at 254,319 traced Python bytes.

A single message-free exception and the same leading logger and assertion calls occur in 213 of 214 reports. Their shared site identifies instrumentation that *detects* slow operations. It cannot identify which downstream operation triggered the assertion. Across the sample, the first ten raw frames plus error distinguish 50 paths, and complete traces distinguish 154. This benchmark exposes severe over-grouping despite stable IDs and perfect recall. No thresholds were adjusted for these first results.

## Follow-up regression, desktop release

The initial result prompted a review of message-free matching. Four independent unit cases with unrelated features reaching a reporter, crash handler, validator or metrics sink reproduced false merges. The previous site-only rule could combine them even when every relevant application caller differed. In 35bb7d8, message-free diagnostic and generic entry points without operation evidence require exact normalized signatures. Ordinary application sites can still survive a change in entry point. No product-specific symbols or labels enter the matcher.

This sample is now regression evidence. The [follow-up](slowops-regression.json) recovered 23 categories exactly and predicted 50 groups. It joined 546 correct pairs and 3,016 unrelated pairs, missing 97. Precision rose to 15.33%, recall fell to 84.91% and F1 reached 25.97%. All 100 orders agreed. The ten-call representation still loses the distinguishing part of deep stacks. An exact normalized match can hide very different paths. Treat shared-instrumentation clusters with particular caution.
