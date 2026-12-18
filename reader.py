"""Read one block at a time and isolate malformed records."""

import re
from datetime import datetime, timezone

STACK = re.compile(
    r"(?m)^[ \t]*(?:at\s+\S+|#\d+\s+\S+|\d+\s+\S+\s+0x|File \"|\S+@\S+:\d+)"
)


def parse(lines):
    try:
        header, *body = b"".join(lines).decode().splitlines()
    except UnicodeError:
        return "Invalid UTF-8"
    match = re.fullmatch(r"=== report\s+(\S+)\s+===", header.strip())
    if not match:
        return "Invalid header"
    fields = {}
    while body:
        key, sep, value = body[0].partition(":")
        if (
            not sep
            or not re.fullmatch(r"[\w-]+", key)
            or key.endswith(("Exception", "Error"))
        ):
            break
        body.pop(0)
        value = value.strip()
        if key in fields and fields[key] != value:
            return "Conflicting fields"
        fields[key] = value
    for key in ("time", "release", "device", "crashed"):
        if not fields.get(key):
            return "Missing " + key
    try:
        stamp = datetime.fromisoformat(fields["time"].replace("Z", "+00:00"))
        if not stamp.tzinfo:
            return "Missing timezone"
        stamp = (
            stamp.astimezone(timezone.utc)
            .isoformat(timespec="microseconds")
            .replace("+00:00", "Z")
        )
    except (ValueError, OverflowError):
        return "Invalid time"
    flag = fields["crashed"].lower()
    if flag not in ("yes", "no"):
        return "Invalid crash flag"
    trace = "\n".join(body).strip()
    if not STACK.search(trace):
        return "Missing stack"
    return (
        match[1],
        stamp,
        fields["release"],
        fields.get("user") or None,
        fields["device"],
        flag == "yes",
        trace,
    )


def records(stream):
    block = []
    for n, line in enumerate(stream, 1):
        if n == 1:
            line = line.removeprefix(b"\xef\xbb\xbf")
        if re.match(rb"^===\s*report\b", line):
            if block:
                yield start, parse(block)
            block = []
            start = n
            block.append(line)
            continue
        if block:
            block.append(line)
    if block:
        yield start, parse(block)
