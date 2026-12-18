# Trace Ledger design

## When do two failures belong together?

A fixed stack depth forces a bad compromise. On the 500 development examples, outer exception plus first function made 426 wrong joins and missed 884 pairs. Four functions cut wrong joins to 72 but missed 1,642 pairs. Even all frames missed 2,130. The labelled data contains both shared helpers serving different features and one failure reached through multiple paths.

I separate evidence into four parts. Take the deepest explicit cause, normalize changing values in its first message line, retain HTTP status and operation separately, and collect up to ten distinct functions in order from inner to outer. Exclude common platform and library prefixes when other calls exist. Ignoring line offsets and repeated calls reduces release and recursion noise. The fallback uses platform calls or a few original lines.

Exact signatures reuse their first assignment. Otherwise require equal cause and operation. With identical calls, accept message similarity of at least 0.65 on the first 160 characters using Python SequenceMatcher. With equal messages, check for matching failing class and caller, a shared leading pair on short paths, or two shared functions and at least 0.65 ordered similarity for nonempty messages. For two message-free paths with callers, an identical first function also qualifies. That last rule risks merging failures in shared helpers. Normalizing numbers can erase meaningful non-HTTP codes.

The first variant split database writes across insert and update, missing 137 pairs. Requiring agreement on class, direct caller and nonempty message for those variants recovered them. The resulting matcher joined 6,922 correct pairs with zero wrong or missed on this sample. All 14 labels of size five or smaller were intact and uncontaminated. These rules were tuned here. Replaying week one checks order sensitivity in one context, not transfer to other apps.

## Which issue comes first?

Sort by this import's distinct known users, then distinct users with a crash, then reports, then ascending issue ID. Repeated crashes from one person cannot displace two affected people. Missing IDs count only toward volume, putting active anonymous issues ahead of quiet ones. The lifecycle test shows an anonymous new issue outranking an inactive known one. This favors reach over severity. We have no session denominators or evidence to price a crash against a caught error.

## How does identity survive change?

SQLite allocates a permanent number separate from the signature. Compare new variants only to founders with compatible cause and operation. A unique qualifying founder wins. Store the reason, exemplar and exact alias in the same transaction. Weak matches cannot gradually pull two old groups together. Ambiguity starts a new group, making order-dependent splits possible. The synthetic rename test retains identity through two stable callers and a wrapper. A complete rewrite without anchors may split.

Compute status from import presence, independent of timestamps and release boundaries. Count lifetime users directly because weekly sets overlap. One writer checks a changing revision under lock. Concurrent retries cannot advance twice. The trade-off is a reload to recover a lost response.

## What fails at 1,000×?

A weekly upload would exceed 11 GB, hitting the 256 MiB request limit before matching starts. Four exports would approach 53 GB raw. Even locally an unindexed exemplar reference made reset exceed six seconds. Indexing it brought reset to 0.248 seconds. Rebuilding signature maps, scanning common cause buckets, aggregating distinct users and rendering every issue would become expensive.

Stage resumable chunks, move trace bodies to compressed storage, index signatures and distinctive caller postings, and materialize weekly counts and issue-user memberships. Page the issue list on the server. Publish a completed week atomically. Measure candidate recall before limiting popular buckets. Extra workers alone would still contend on SQLite's writer.
