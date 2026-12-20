#!/usr/bin/env python3
"""PreToolUse hook: block HTML, CSS and browser script tags written into server code files."""
import json
import re
import sys

SERVER_EXTENSIONS = (".js", ".mjs", ".cjs", ".ts", ".py")
TAGS = re.compile(r"<(!doctype|html|head|body|style|script)(?![\w-])", re.IGNORECASE)

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)

tool_input = data.get("tool_input") or {}
path = tool_input.get("file_path") or ""
if not path.lower().endswith(SERVER_EXTENSIONS):
    sys.exit(0)

texts = [tool_input.get("content"), tool_input.get("new_string")]
texts += [e.get("new_string") for e in tool_input.get("edits") or [] if isinstance(e, dict)]

if any(isinstance(t, str) and TAGS.search(t) for t in texts):
    print(
        f"HTML, CSS and browser scripts belong in .html, .css and browser module files, not in {path}.",
        file=sys.stderr,
    )
    sys.exit(2)
