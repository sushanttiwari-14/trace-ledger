# Trace Ledger design

## Which reports share a cause?

A fixed stack depth makes two mistakes. Shared infrastructure hides distinct failures, while small changes in the call path split a single bug. On the supplied 500 labelled reports, outer exception plus first function made 426 wrong joins and missed 884 pairs. Using every function eliminated wrong joins but missed 2,130 pairs.

I use the deepest explicit cause and the innermost stack with application calls, falling back to library frames or trace text. This lets an outer wrapper change without changing a useful inner path. For ordinary typed traces I retain ten distinct functions in order, ignoring source offsets and repetition. Prefix filtering is approximate. Numeric values, UUIDs and query strings are noisy, but HTTP status, method, route and action-object phrases such as “load profile” can distinguish operations.

An exact signature reuses its issue. Otherwise candidates must share cause, operation and call evidence. Identical paths allow similar messages. Equal messages permit changes supported by shared leading calls, the failing class and caller, or two overlapping calls in a similar sequence. For two-frame moves between classes I require a shared distinctive caller, equal nonempty messages and compatible operation and class names. A distinctive shorter prefix may match an extended stack. For message-free paths a matching non-generic failure function with callers can suffice. Frame-only reports require complete ordered symbols. For deep message-free diagnostic paths require the same two leading calls, 80% rarity-weighted overlap and 80% order agreement among shared calls. On additional SlowOps reports, wrong pairs fell from 9,082 to 103 but recall fell from 49.48% to 26.99%. Eclipse fingerprint F1 rose from 9.50% to 39.70%. Those keys are proxy labels.

The threshold sweep on 160 message characters and ordered calls missed zero pairs at 0.50 and 0.65, 28 at 0.75 and 87 at 0.85. I chose the stricter of the two perfect settings. On 88 synthetic cases, retaining HTTP status alongside error codes, connection targets and short rejection reasons helps keep similar failures apart. All 141 pairs survive.

On a 346-report synthetic set the previous matcher missed 71 pairs with no incorrect joins. Across 100 within-week shuffles F1 ranged from 93.44% to 98.34%. Staging signatures by path length alone missed 109 pairs. Aligning the first non-dispatch caller with a compatible failure operation recovered all 1,227 pairs consistently. Weighting added no benefit on this set. This set is now regression evidence.

Expedition and Foundry initially scored 75.60% and 86.76% F1. They became regression sets. Preserving Python function boundaries, matching HTTP prefixes with the same operation and recognizing moved helpers and pairs of ordered callers raised scores to 98.40% and 96.20%. Four Foundry faults still split. A single shared generic caller cannot justify a complete rename.

## Which issue comes first?

Rank by distinct known users in the selected import, then distinct users experiencing a crash, then reports, then ascending ID. Lifetime volume buries new regressions. Crash count alone lets one device dominate. The ranking test puts two people with caught errors above a single repeat crasher. Reports without IDs count toward volume only, so anonymous active issues precede quiet ones. Reach can outweigh severity because there is no reliable cost or session denominator.

## How does identity survive releases?

Stream valid reports into temporary SQLite storage, retaining the first valid copy of each ID. Group identical signatures and visit longer distinct paths first, breaking ties by smallest report ID. This gives complete traces priority over truncated ones. Look up historical and current paths by shared calls or class and caller symbols. For package moves, require corroborating caller and message evidence. SQLite allocates permanent IDs independently of match keys. Preserve exact aliases and compare against the founder and up to two additional paths that agree directly with it. A single qualifying issue wins. Multiple candidates create a separate issue. This bounds similarity chains and leaves historical memberships intact. All 100 regression shuffles preserved IDs. Conflicting duplicates remain order-sensitive. A complete rename without anchors may still split. Store the matched example and rule for inspection.

A transaction and revision check protect retries. Use import presence for lifecycle because releases overlap. Compute distinct lifetime users across reports because people recur. Tests exercise a return after a quiet week, rollback and competing writers.

## What breaks at 1,000×?

Four imports took 7.05 seconds versus 4.80 before staging on local runs. One revision-keyed overview avoids repeated aggregation on issue switches. Uploads above 11 GB hit the 256 MiB limit first. Four weeks approach 53 GB raw. Hot caller lists, rebuilding signature indexes, scanning historical users and rendering every issue then dominate. A shared-validator stress case took 0.425 seconds for 1,000 callers. Excluding a generic leading function as a sole lookup key when callers exist reduced it to 0.006 seconds locally. Other common frames can still cause quadratic comparisons.

Stage resumable chunks and publish completed weeks atomically. Compress traces separately, index distinctive callers on disk, materialize issue-user memberships and weekly counts, and page the list. Measure candidate recall before limiting common buckets. More workers alone would still contend for one SQLite writer.
