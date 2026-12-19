# Trace Ledger design

## Which reports share a cause?

A fixed stack depth makes two mistakes. Shared infrastructure hides distinct failures, while small changes in the call path split a single bug. On the supplied 500 labelled reports, outer exception plus first function made 426 wrong joins and missed 884 pairs. Using every function eliminated wrong joins but missed 2,130 pairs.

I use the deepest explicit cause and the innermost stack with application calls, falling back to library frames or trace text. This lets an outer wrapper change without changing a useful inner path. I retain ten distinct functions in order, ignoring source offsets and repetition. Prefix filtering is approximate. Numeric values, UUIDs and query strings are noisy, but HTTP status, method, route and action-object phrases such as “load profile” can distinguish operations.

An exact signature reuses its issue. Otherwise candidates must share cause, operation and a call. Identical paths allow similar messages. Equal messages permit changes supported by shared leading calls, the failing class and caller, or two overlapping calls in a similar sequence. For two-frame moves between classes I require a shared distinctive caller, equal nonempty messages and compatible operation and class names. A distinctive shorter prefix may match an extended stack. For message-free paths a matching non-generic failure function with callers can suffice. A shared validator alone cannot.

I compared SequenceMatcher cutoffs on the first 160 message characters and on ordered calls with `python evaluate.py --sweep`.

| Cutoff | Wrong pairs | Missed pairs |
|---|---:|---:|
| 0.50 | 0 | 0 |
| 0.65 | 0 | 0 |
| 0.75 | 0 | 28 |
| 0.85 | 0 | 87 |

I kept 0.65 as the stricter tested choice retaining all 6,922 pairs. A second evaluation used 88 synthetic reports frozen before this revision. The earlier matcher lost status codes after URL queries and merged unrelated timeouts. Extracting status separately, checking rename evidence and retaining symbols across location changes raised pairwise F1 from 86.90% to 100% (141 correct pairs). These authored cases target known risks. Replacing all numbers merged distinct explicit error codes. I now retain named codes, connection targets and short rejection reasons outside HTTP handling. Tests vary request IDs independently.

After freezing the rules, I generated a separate synthetic set. On 346 reports across 48 faults, the matcher made zero wrong joins and missed 71 pairs (97.02% F1). Five of seven split faults involved simultaneous method and caller changes. These results cover only three simulated defect families.

## Which issue comes first?

Rank by distinct known users in the selected import, then distinct users experiencing a crash, then reports, then ascending ID. Lifetime volume buries new regressions. Crash count alone lets one device dominate. The ranking test puts two people with caught errors above a single repeat crasher. Reports without IDs count toward volume only, so anonymous active issues precede quiet ones. Reach can outweigh severity because there is no reliable cost or session denominator.

## How does identity survive releases?

SQLite allocates permanent IDs independently of match keys. Preserve exact aliases and compare against the founder and up to two additional paths that agree directly with it. A single qualifying issue wins. Multiple candidates create a separate issue. This trades some order-dependent splits for protection against chains that merge old groups. A complete rename without anchors may still split. Store the matched example and rule for inspection.

A transaction and revision check protect retries. Use import presence for lifecycle because releases overlap. Compute distinct lifetime users across reports because people recur. Tests exercise a return after a quiet week, rollback and competing writers.

## What breaks at 1,000×?

Uploads above 11 GB hit the 256 MiB limit first. Four weeks approach 53 GB raw. Hot caller lists, rebuilding signature indexes, scanning historical users and rendering every issue then dominate. A shared-validator stress case took 0.425 seconds for 1,000 callers. Excluding a generic leading function as a sole lookup key when callers exist reduced it to 0.006 seconds locally. Other common frames can still cause quadratic comparisons.

Stage resumable chunks and publish completed weeks atomically. Compress traces separately, index distinctive callers on disk, materialize issue-user memberships and weekly counts, and page the list. Measure candidate recall before limiting common buckets. More workers alone would still contend for one SQLite writer.
