"""Online identity assignment. Only founding signatures can attract fuzzy matches."""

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
    "retrofit2.",
    "sun.",
)


def signature(trace):
    parts = [
        part for part in re.split(r"(?m)^[ \t]*Caused by:\s*", trace) if part.strip()
    ] or [trace]
    cause, _, message = parts[-1].splitlines()[0].partition(":")
    calls = []
    for part in reversed(parts):
        calls.extend(re.findall(r"(?m)^[ \t]*at\s+([^\s(]+)", part))
    app = [x for x in calls if not x.startswith(LIB)]
    frames = tuple(dict.fromkeys(app or calls))[:10] or tuple(trace.splitlines()[:5])
    message = re.sub(r"\?\S+|[\da-fA-F-]{16,}|0x[\da-fA-F]+|\d+", "#", message.strip())
    operation = re.findall(
        r"\b(?:HTTP\s+\d{3}|(?:GET|POST|PUT|PATCH|DELETE)\s+\S+)",
        parts[-1].splitlines()[0],
    )
    return (
        cause,
        message,
        frames,
        re.sub(r"/\d+\b", "/#", " ".join(operation).split("?")[0]),
    )


def related(a, b):
    _, m, f, _ = a
    _, n, g, _ = b
    if f == g and (m == n or SequenceMatcher(None, m[:160], n[:160]).ratio() >= 0.65):
        return "Same call path and similar message"
    if m != n:
        return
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
    if m and SequenceMatcher(None, f, g).ratio() >= 0.65 and len(set(f) & set(g)) >= 2:
        return "Same message and overlapping ordered calls"
    if not m and f[0] == g[0] and len(f) > 1 and len(g) > 1:
        return "Same failure function without a message"


class Matcher:
    def __init__(self):
        self.exact = {}
        self.roots = defaultdict(list)
        self.count = 0

    def remember(self, s, i, key, founder):
        self.exact[s] = (i, key)
        if founder:
            self.roots[s[0], s[3]].append((s, i, key))
            self.count = max(self.count, i)

    def assign(self, s, key):
        if s in self.exact:
            return (*self.exact[s], "Identical normalized signature")
        hits = [
            (i, k, why) for t, i, k in self.roots[s[0], s[3]] if (why := related(s, t))
        ]
        if len(hits) == 1:
            i, k, why = hits[0]
        else:
            i, k, why = (
                self.count + 1,
                None,
                "Ambiguous candidates" if hits else "No compatible earlier signature",
            )
        self.remember(s, i, key, k is None)
        return i, k, why
