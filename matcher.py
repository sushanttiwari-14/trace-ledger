"""Online identity assignment. Candidate aliases must also agree with their founder."""

import re
from bisect import bisect_left
from math import fsum, log
from itertools import chain
from difflib import SequenceMatcher
from collections import Counter, defaultdict

LIB = (
    "android.",
    "androidx.",
    "java.",
    "javax.",
    "kotlin.",
    "kotlinx.",
    "dalvik.",
    "com.android.",
    "com.squareup.",
    "okhttp3.",
    "okio.",
    "retrofit2.",
    "sun.",
)


HTTP_METHOD = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(\S+)")
HTTP_STATUS = re.compile(
    r"\b(?:HTTP(?:/\d(?:\.\d)?)?|status(?:\s*code)?)\s*[:=]?\s*([1-5]\d\d)\b", re.I
)
DYNAMIC = re.compile(r"\?\S+|[\da-fA-F-]{16,}|0x[\da-fA-F]+|\d+")


# Keep explicit failure discriminators separate from volatile request data.
ERROR_CODE = re.compile(
    r"\b(?:error|fault|result)[ _-]*code\s*[:=]?\s*(-?(?:0x[\da-f]+|[a-z][\w-]*|\d+))\b",
    re.I,
)
TARGET = re.compile(r"\bconnect(?:ing)? to\s+([a-z][\w.-]*)", re.I)
REASON = re.compile(
    r"\b(declined|denied|rejected|failed|refused)\s*:\s*([a-z]+(?:[ -]+(?![a-z]+=)[a-z]+){0,2})\b",
    re.I,
)


def normalize(headline):
    """Extract status before stripping query values, independent of word order."""
    cause, _, body = headline.partition(":")
    status = HTTP_STATUS.search(re.sub(r"\?\S+", "", body))
    hints = []
    body = re.sub(r"\?\S+", "", body)
    method = HTTP_METHOD.search(body)
    if method or status:
        operation = []
        if status:
            operation.append("HTTP " + status[1])
        if method:
            route = method[2].partition("?")[0].rstrip(",;")
            route = re.sub(r"/(?:\d+|[\da-fA-F-]{16,})(?=/|$)", "/#", route)
            operation.extend((method[1], route))
            body = body[: method.start()] + " " + body[method.end() :]
        body = HTTP_STATUS.sub(" ", body)
        hints.append(" ".join(operation))
        body = " ".join(body.split())
    message = DYNAMIC.sub("#", body.strip())
    code = ERROR_CODE.search(body.partition("?")[0])
    target = TARGET.search(message)
    reason = REASON.search(message)
    for field, value in re.findall(
        r"\b(service|operation|reason|sqlstate|enum)[:=]\s*([\w.-]+)", body, re.I
    ):
        hints.append(f"{field.lower()} {value.lower()}")
    if code:
        hints.append("code " + code[1].lower())
    if target:
        hints.append("connect " + target[1].lower().rstrip("."))
    if reason:
        hints.append(" ".join(reason.groups()).lower())
    action = re.search(
        r"\b(load|save|fetch|delete|read|write|parse|open|update|create|upload|download)\s+(?:the\s+)?([a-z][\w.-]*)",
        message,
        re.I,
    )
    if action:
        hints.append(" ".join(action.groups()).lower())
    return cause, message, " | ".join(hints)


def frame_name(line):
    """Keep available symbols and discard volatile locations on known formats."""
    line = line.strip()
    if m := re.fullmatch(
        r"at\s+(?:async\s+)?([^\s(]+)(?:\s+\[as [^\]]+\])?\s*\([^)]*\)", line
    ):
        return m[1]
    if m := re.fullmatch(r"at\s+(?:async\s+)?(\S+?):\d+(?::\d+)?", line):
        return m[1]
    if m := re.fullmatch(r"at\s+([\w$]+(?:\.[\w$<>]+)+)", line):
        return m[1]
    if m := re.match(r"#\d+\s+(\S+)\s+\(\S+\.dart:\d+", line):
        return m[1]
    if m := re.match(r"(\S+)@\S+:\d+", line):
        return m[1]
    if m := re.match(r'File "([^"]+)", line \d+(?:, in (\S+))?', line):
        return m[1].split("/")[-1] + "." + (m[2] or "<module>")
    if m := re.match(r"\d+\s+(\S+)\s+0x[\da-fA-F]+\s+(.+?)(?:\s+\+\s+\d+)?$", line):
        return m[1] + "." + m[2]
    if m := re.match(r"#\d+\s+(?:pc\s+)?(?:0x)?[\da-fA-F]+\s+(\S+)\s+\(([^+)]*)", line):
        return m[1].split("/")[-1] + "." + m[2]
    if re.match(r"#\d+\s+(?:pc\s+)?(?:0x)?[\da-fA-F]{4,}\s+\S+", line):
        return line  # Unsymbolicated PC is the only evidence available.
    return None


def signature(trace):
    if trace.startswith("Traceback (most recent call last):"):
        lines = trace.splitlines()
        trace = "\n".join([lines[-1], *reversed(lines[:-1])])
    # Suppressed branches do not own the main exception.
    trace = (
        re.sub(
            r"(?m)^(?P<indent>[ \t]+)Suppressed:.*(?:\n(?P=indent)[ \t]+.*)*", "", trace
        ).strip()
        or trace
    )
    parts = [
        part for part in re.split(r"(?m)^[ \t]*Caused by:\s*", trace) if part.strip()
    ] or [trace]
    headline = parts[-1].splitlines()[0]
    cause, message, operation = (
        ("Stack", "", "") if frame_name(headline) else normalize(headline)
    )
    # Prefer the deepest application path. Outer frames supply context
    # only when the cause has no application frame of its own.
    fallback = []
    for part in reversed(parts):
        calls = [name for line in part.splitlines() if (name := frame_name(line))]
        if not fallback:
            fallback = calls
        app = [x for x in calls if not x.startswith(LIB)]
        if app:
            break
    if cause == "Stack" and not message and not operation:
        # Without an exception even framework calls and repeats can distinguish paths.
        frames = tuple(calls or fallback)
    elif not message and not operation and app and DIAGNOSTIC.search(app[0]):
        frames = tuple(app)
    else:
        frames = tuple(dict.fromkeys(app or fallback))[:10]
    frames = frames or tuple(parts[-1].splitlines()[:5])
    return cause, message, frames, operation


METHOD_FAMILIES = (
    {"load", "read", "fetch", "get"},
    {"store", "write", "save", "persist"},
    {"decode", "parse", "deserialize"},
)


def compatible_rename(left, right):
    """Require evidence of a shared operation beyond one common caller."""

    def words(frame):
        cls, method = frame.split(".")[-2:] if "." in frame else ("", frame)
        return cls, method

    a, x = words(left)
    b, y = words(right)
    if a == b:
        return False
    role = re.compile(
        r"(?:Client|Transport|Network|Service|Gateway|Repository|Store|Adapter)$"
    )
    return (
        any(x in family and y in family for family in METHOD_FAMILIES)
        and role.search(a) is not None
        and role.search(b) is not None
        and role.sub("", a) == role.sub("", b)
    )


GENERIC = re.compile(
    r"(?:^|\.)(?:\w*(?:Util[s]?|Helper|Validator|Preconditions)|Common)\.|\.(?:check|require|validate|assertNotNull|invoke|execute|call)$",
    re.I,
)


# A diagnostic sink observes failures from many independent features.
# Without message or operation evidence only trust its complete stored path.
DIAGNOSTIC = re.compile(
    r"(?:^|\.)\w*(?:Logger|Reporter|CrashHandler|Metrics|Telemetry|Diagnostics|Monitor)\."
    r"|\.(?:log|logError|reportError|recordException|captureException|assert\w*)$",
    re.I,
)

DEFAULT_SIMILARITY = 0.65


DISPATCH = re.compile(r"\.(?:run|invokeSuspend|dispatch|execute|resumeWith)$")


def aligned(f, g, message):
    """Allow inserted dispatch frames and package moves with corroboration."""
    if not message or min(len(f), len(g)) < 2 or GENERIC.search(f[0]):
        return False

    def context(path):
        return next((call for call in path[1:] if not DISPATCH.search(call)), "")

    a, b = context(f), context(g)
    if not a or not b or GENERIC.search(a) or GENERIC.search(b):
        return False
    if a.split(".")[-2:] != b.split(".")[-2:]:
        return False
    x, y = f[0].split("."), g[0].split(".")
    if x[0] != y[0]:  # Unrelated application namespaces can share local names.
        return False
    if min(len(x), len(y)) < 2 or x[-2] != y[-2]:
        return False
    return x[-1] == y[-1] or any({x[-1], y[-1]} <= family for family in METHOD_FAMILIES)


def local_symbol(frame):
    """A class and method, excluding the package prefix."""
    return ".".join(frame.rsplit(".", 2)[-2:])


def caller_pair(path):
    if len(path) < 3:
        return None
    pair = tuple(local_symbol(frame) for frame in path[1:3])
    if len(set(pair)) < 2 or any(
        "." not in call
        or GENERIC.search(call)
        or DISPATCH.search(call)
        or len(call.partition(".")[0]) < 3
        for call in pair
    ):
        return None
    return pair


def moved_path(f, g, message):
    """Require corroboration beyond a shared library or dispatcher."""
    if min(len(f), len(g)) < 2 or len(re.findall(r"[a-zA-Z]{3,}", message)) < 2:
        return
    if GENERIC.search(f[0]) or GENERIC.search(g[0]):
        if (
            local_symbol(f[0]) == local_symbol(g[0])
            and local_symbol(f[1]) == local_symbol(g[1])
            and "." in f[1]
            and not GENERIC.search(f[1])
            and not DISPATCH.search(f[1])
        ):
            return "Same helper, application caller and message across packages"
        return
    if f[1] == g[1] and not GENERIC.search(f[1]):
        left, right = f[0].split("."), g[0].split(".")
        if (
            len(left) == len(right) == 3
            and left[1] == right[1] == "py"
            and left[2] == right[2]
            and left[2] != "<module>"
        ):
            return "Same Python function, caller and message across source files"
    pair = caller_pair(f)
    if (
        pair
        and pair == caller_pair(g)
        and "#" not in message
        and all(left != right for left, right in zip(f[1:3], g[1:3]))
        and all(len(frame.rsplit(".", 2)) == 3 for frame in (*f[:3], *g[:3]))
    ):
        return "Same message and two ordered class and method callers"


def related(a, b, threshold=DEFAULT_SIMILARITY):
    cause, m, f, operation = a
    other, n, g, other_operation = b
    if cause != other or operation != other_operation:
        return
    if f == g and m == n:
        return "Identical normalized signature"
    if cause == "Stack" and not (m or operation):
        return
    if (
        not operation
        and (not m or not n)
        and any(DIAGNOSTIC.search(top) or GENERIC.search(top) for top in (f[0], g[0]))
    ):
        return
    if f == g and SequenceMatcher(None, m[:160], n[:160]).ratio() >= threshold:
        return "Same call path and similar message"
    if m != n:
        return
    # Python source files are modules. Distinct functions in one module
    # are not evidence of a JVM-style method rename.
    if (
        ".py." in f[0]
        and ".py." in g[0]
        and f[0].rsplit(".", 1)[-1] != g[0].rsplit(".", 1)[-1]
    ):
        return
    if reason := moved_path(f, g, m):
        return reason
    if aligned(f, g, m):
        return "Same message, compatible failure operation and aligned caller"
    short, long = sorted((f, g), key=len)
    if (
        len(short) < len(long)
        and long[: len(short)] == short
        and HTTP_STATUS.search(operation)
        and HTTP_METHOD.search(operation)
        and not GENERIC.search(short[0])
        and not short[0].startswith(LIB)
    ):
        return "Same HTTP route, method, status and leading calls"
    if (
        m
        and len(short) < len(long)
        and long[: len(short)] == short
        and not GENERIC.search(short[0])
        and not short[0].startswith(LIB)
        and "." in short[0]
        and m.lower() not in {"timeout", "failed", "error", "#"}
    ):
        return "Same failure and message with additional caller frames"
    if f[0] == g[0] and GENERIC.search(f[0]) and f[1:2] != g[1:2]:
        return
    if (
        m
        and len(f) == len(g) == 2
        and f[1] == g[1]
        and not GENERIC.search(f[1])
        and compatible_rename(f[0], g[0])
    ):
        return "Same caller and message after a change in the failure location"
    if (
        m
        and len(f) > 1
        and len(g) > 1
        and f[1] == g[1]
        and "." in f[0]
        and f[0].rsplit(".", 1)[0] == g[0].rsplit(".", 1)[0]
    ):
        return "Same failing class, caller and message"
    if f[:2] == g[:2] and len(f) >= 2 and len(g) >= 2 and (len(f) <= 3 or len(g) <= 3):
        return "Same leading calls and message"
    if (
        m
        and SequenceMatcher(None, f, g).ratio() >= threshold
        and len(set(f) & set(g)) >= 2
    ):
        return "Same message and overlapping ordered calls"
    if (
        not m
        and f[0] == g[0]
        and len(f) > 1
        and len(g) > 1
        and not GENERIC.search(f[0])
    ):
        return "Same failure function without a message"


def anchors(frames):
    if pair := caller_pair(frames):
        yield ("callers", *pair)
    if len(frames) >= 2 and GENERIC.search(frames[0]):
        yield ("helper", local_symbol(frames[0]), local_symbol(frames[1]))
    # A generic top frame alone cannot qualify under related(). Keep it
    # for single-frame traces so similar messages still have a candidate.
    if len(frames) > 1 and GENERIC.search(frames[0]):
        frames = frames[1:]
    yield from frames
    # A pair of local symbols can survive a package relocation.
    if len(frames) >= 2:
        # Retrieve by class and caller. aligned() still verifies method
        # compatibility, namespace, message and both caller symbols.
        yield (
            frames[0].rsplit(".", 2)[-2] if "." in frames[0] else frames[0],
            ".".join(frames[1].split(".")[-2:]),
        )


DIAGNOSTIC_MIN_DEPTH = 11
DIAGNOSTIC_DICE = 0.80


def diagnostic_path(sig):
    cause, message, frames, operation = sig
    return (
        cause != "Stack"
        and not message
        and not operation
        and len(frames) >= DIAGNOSTIC_MIN_DEPTH
        and DIAGNOSTIC.search(frames[0]) is not None
    )


def lookup_keys(sig):
    cause, message, frames, operation = sig
    if cause == "Stack" and not (message or operation):
        return ()
    if diagnostic_path(sig):
        return (("diagnostic", *frames[:2]),)
    return anchors(frames)


class DiagnosticWeights:
    """One fixed corpus per week, with one vote per distinct path."""

    def __init__(self, signatures):
        self.calls = {}
        frequency = Counter()
        for sig in signatures:
            if diagnostic_path(sig):
                frames = sig[2]
                if frames not in self.calls:
                    self.calls[frames] = frozenset(frames)
                    frequency.update(self.calls[frames])
        count = len(self.calls)
        self.weight = {
            f: 1 + log((count + 1) / (df + 1)) for f, df in frequency.items()
        }
        self.mass = {
            f: fsum(map(self.weight.get, calls)) for f, calls in self.calls.items()
        }

    def match(self, f, g):
        if f not in self.calls or g not in self.calls or f[:2] != g[:2]:
            return
        shared = self.calls[f] & self.calls[g]
        overlap = fsum(map(self.weight.get, shared))
        if 2 * overlap < DIAGNOSTIC_DICE * (self.mass[f] + self.mass[g]):
            return
        # Reversed or reordered call paths can have identical bags of frames.
        # Longest ordered subsequence over first occurrences, O(n log n).
        positions = {call: i for i, call in enumerate(dict.fromkeys(f))}
        tails = []
        for call in dict.fromkeys(g):
            if call in shared:
                index = positions[call]
                slot = bisect_left(tails, index)
                if slot == len(tails):
                    tails.append(index)
                else:
                    tails[slot] = index
        if len(tails) >= max(3, DIAGNOSTIC_DICE * len(shared)):
            return "Same diagnostic entry and shared calls in order, weighted by rarity"


class Matcher:
    """Only compare paths sharing cause, operation and at least one call.

    Each founder can promote two variants. Promotion requires direct
    agreement with the founder, so a weak chain cannot grow indefinitely.
    """

    def __init__(self, threshold=DEFAULT_SIMILARITY):
        self.threshold = threshold
        self.exact = {}
        self.postings = defaultdict(set)
        self.founders = {}
        self.variants = defaultdict(int)
        self.count = 0
        self.diagnostics = DiagnosticWeights(())

    def prepare_week(self, signatures):
        self.diagnostics = DiagnosticWeights(chain(self.exact, signatures))

    def remember(self, s, i, key, founder):
        # Older databases can contain two founders that normalize identically.
        if s in self.exact and self.exact[s][0] != i and not founder:
            return
        self.exact[s] = (i, key)
        if founder:
            self.founders[i] = s
            self.count = max(self.count, i)
        elif self.variants[i] >= 2 or not related(s, self.founders[i], self.threshold):
            return
        else:
            self.variants[i] += 1
        for frame in lookup_keys(s):
            self.postings[s[0], s[3], frame].add((key, i, s))

    def assign(self, s, key):
        if s in self.exact:
            return (*self.exact[s], "Identical normalized signature")
        candidates = set()
        for frame in lookup_keys(s):
            candidates.update(self.postings.get((s[0], s[3], frame), ()))
        hits = {}
        for k, i, t in sorted(candidates):
            if i in hits:
                continue
            if diagnostic_path(s):
                why = self.diagnostics.match(s[2], t[2])
            else:
                why = related(s, t, self.threshold)
            if why:
                hits[i] = (k, why)
                if len(hits) > 1:
                    break
        if len(hits) == 1:
            i, (k, why) = next(iter(hits.items()))
        else:
            i, k, why = (
                self.count + 1,
                None,
                "Ambiguous candidates" if hits else "No compatible earlier signature",
            )
        self.remember(s, i, key, k is None)
        return i, k, why
