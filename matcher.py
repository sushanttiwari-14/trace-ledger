"""Online identity assignment. Candidate aliases must also agree with their founder."""

import re
from difflib import SequenceMatcher
from collections import defaultdict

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


def signature(trace):
    parts = [
        part for part in re.split(r"(?m)^[ \t]*Caused by:\s*", trace) if part.strip()
    ] or [trace]
    cause, _, message = parts[-1].splitlines()[0].partition(":")
    # Prefer the deepest application path. Outer frames supply context
    # only when the cause has no application frame of its own.
    fallback = []
    for part in reversed(parts):
        calls = re.findall(r"(?m)^[ \t]*at\s+([^\s(]+)", part)
        if not fallback:
            fallback = calls
        app = [x for x in calls if not x.startswith(LIB)]
        if app:
            break
    frames = tuple(dict.fromkeys(app or fallback))[:10] or tuple(
        parts[-1].splitlines()[:5]
    )
    message = re.sub(r"\?\S+|[\da-fA-F-]{16,}|0x[\da-fA-F]+|\d+", "#", message.strip())
    operation = re.findall(
        r"\b(?:HTTP\s+\d{3}|(?:GET|POST|PUT|PATCH|DELETE)\s+\S+)",
        parts[-1].splitlines()[0],
    )
    # Preserve action and object even when a shared client and almost
    # identical boilerplate make the message similarity misleading.
    action = re.search(
        r"\b(load|save|fetch|delete|read|write|parse|open|update|create|upload|download)\s+(?:the\s+)?([a-z][\w.-]*)",
        message,
        re.I,
    )
    if action:
        operation.append(" ".join(action.groups()).lower())
    return (
        cause,
        message,
        frames,
        re.sub(r"/\d+\b", "/#", " ".join(operation).split("?")[0]),
    )


GENERIC = re.compile(
    r"(?:^|\.)(?:\w*(?:Util[s]?|Helper|Validator|Preconditions)|Common)\.|\.(?:check|require|validate|assertNotNull|invoke|execute|call)$",
    re.I,
)


DEFAULT_SIMILARITY = 0.65


def related(a, b, threshold=DEFAULT_SIMILARITY):
    _, m, f, _ = a
    _, n, g, _ = b
    if f == g and m == n:
        return "Identical normalized signature"
    if f == g and SequenceMatcher(None, m[:160], n[:160]).ratio() >= threshold:
        return "Same call path and similar message"
    if m != n:
        return
    if f[0] == g[0] and GENERIC.search(f[0]) and f[1:2] != g[1:2]:
        return
    if (
        m
        and len(f) == len(g) == 2
        and f[1] == g[1]
        and not GENERIC.search(f[1])
        and f[0].rpartition(".")[0] != g[0].rpartition(".")[0]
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
    # A generic top frame alone cannot qualify under related(). Keep it
    # for single-frame traces so similar messages still have a candidate.
    if len(frames) > 1 and GENERIC.search(frames[0]):
        return frames[1:]
    return frames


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
        for frame in anchors(s[2]):
            self.postings[s[0], s[3], frame].add((key, i, s))

    def assign(self, s, key):
        if s in self.exact:
            return (*self.exact[s], "Identical normalized signature")
        candidates = set()
        for frame in anchors(s[2]):
            candidates.update(self.postings.get((s[0], s[3], frame), ()))
        hits = {}
        for k, i, t in sorted(candidates):
            if i in hits:
                continue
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
