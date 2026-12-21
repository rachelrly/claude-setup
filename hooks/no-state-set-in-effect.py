#!/usr/bin/env python3
"""PreToolUse hook: block new React effects that set state as soon as they run.

Such an effect makes the page render once wrong, then again right: a box that should be open
renders folded and then pops open. Whatever the first render should show belongs in the render
itself, in useState's starting value, or in the event that caused the change.
"""
import json
import os
import re
import sys
from collections import Counter

EXTENSIONS = (".js", ".jsx", ".ts", ".tsx")
EFFECT = re.compile(r"\buse(?:Layout)?Effect\(\s*\(\s*\)\s*=>\s*\{")
SETTER = re.compile(r"(?<![.\w])set(?!Timeout|Interval|Immediate)[A-Z]\w*\(")
NESTED = re.compile(r"=>|\bfunction\b")
ALLOWED = "after render:"
OPEN, CLOSE = "([{", ")]}"


def block_end(text, start):
    """The index just past the bracket that closes the one at `start`."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] in OPEN:
            depth += 1
        elif text[i] in CLOSE:
            depth -= 1
            if depth == 0:
                return i + 1
    return len(text)


def nested_end(body, i):
    """Where the function starting at `i` (at `=>` or `function`) ends."""
    j = body.index("{", i) if body.startswith("function", i) else i + 2
    while j < len(body) and body[j].isspace():
        j += 1
    if j < len(body) and body[j] == "{":
        return block_end(body, j)
    depth = 0
    for k in range(j, len(body)):
        if body[k] in OPEN:
            depth += 1
        elif body[k] in CLOSE:
            if depth == 0:
                return k
            depth -= 1
        elif body[k] in ",;\n" and depth == 0:
            return k
    return len(body)


def findings(text):
    """Each state setter called straight from an effect's body, as (setter, its line)."""
    found = []
    for effect in EFFECT.finditer(text):
        start = effect.end() - 1
        body = text[start:block_end(text, start)]
        nested, i = [], 0
        for m in NESTED.finditer(body):
            if m.start() >= i:
                i = nested_end(body, m.start())
                nested.append((m.start(), i))
        for call in SETTER.finditer(body):
            if any(a <= call.start() < b for a, b in nested):
                continue
            line_start = body.rfind("\n", 0, call.start()) + 1
            line_end = body.find("\n", call.start())
            line = body[line_start:line_end if line_end >= 0 else len(body)].strip()
            if ALLOWED not in line:
                found.append((call.group()[:-1], line))
    return found


def after_edit(before, tool_input):
    if "content" in tool_input:
        return tool_input.get("content") or ""
    edits = tool_input.get("edits") or [tool_input]
    text = before
    for e in edits:
        old, new = e.get("old_string") or "", e.get("new_string") or ""
        text = text.replace(old, new) if e.get("replace_all") else text.replace(old, new, 1)
    return text


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or ""
    if not path.endswith(EXTENSIONS):
        return 0
    try:
        with open(path, encoding="utf-8") as f:
            before = f.read()
    except OSError:
        before = ""
    added = Counter(findings(after_edit(before, tool_input))) - Counter(findings(before))
    if not added:
        return 0
    calls = ", ".join(f"{name}() in `{line}`" for name, line in added)
    print(
        f"{os.path.basename(path)}: {calls} sets state in an effect, so the page renders once without it and then changes. "
        "Work the value out while rendering, in useState's starting value, or in the event that causes it, "
        f"so the first render is already right. If it can only be known after the page is drawn (a size, a browser-only value), "
        f"end that line with `// {ALLOWED} <why>`.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
