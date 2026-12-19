"""Read one block at a time and isolate malformed records."""

import re
from datetime import datetime, timezone

# Require call or source evidence. Prose such as "at noon" is not a frame.
STACK = re.compile(
    r"(?m)^[ \t]*(?:at[ \t]+(?:[^\s(]+[ \t]*\([^\n)]*\)|\S+:\d+|[\w$]+(?:\.[\w$<>]+)+[ \t]*$)"
    r"|#\d+[ \t]+(?:pc\s+)?(?:0x)?[\da-fA-F]{4,}|\d+[ \t]+\S+[ \t]+0x"
    r'|File "[^"\n]+", line \d+|\S+@\S+:\d+)'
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
    start = 0
    for line in body:
        key, sep, value = line.partition(":")
        if (
            not sep
            or not re.fullmatch(r"[\w-]+", key)
            or key.endswith(("Exception", "Error"))
        ):
            break
        start += 1
        value = value.strip()
        if key in fields and fields[key] != value:
            return "Conflicting fields"
        fields[key] = value
    for key in ("time", "release", "device", "crashed"):
        if not fields.get(key):
            return "Missing " + key
    try:
        raw = fields["time"]
        if not re.search(r"[Tt ]\d{2}:\d{2}", raw):
            return "Invalid time"
        stamp = datetime.fromisoformat(
            raw.removesuffix("Z") + ("+00:00" if raw.endswith("Z") else "")
        )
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
    trace = "\n".join(body[start:]).strip()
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


def logical_lines(stream):
    # Binary iteration handles LF. Split old Mac CR without doubling CRLF.
    for chunk in stream:
        if b"\r" not in chunk:
            yield chunk
        else:
            yield from chunk.splitlines(keepends=True)


def records(stream):
    block = []
    for n, line in enumerate(logical_lines(stream), 1):
        if n == 1:
            line = line.removeprefix(b"\xef\xbb\xbf")
        if re.match(rb"^[ \t]*={2,}\s*report\b", line):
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
