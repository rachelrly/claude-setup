#!/usr/bin/env python3
"""PreToolUse hook: keep HTML, CSS and browser scripts out of server code, and styles out of HTML."""
import json
import re
import sys

SERVER_EXTENSIONS = (".js", ".mjs", ".cjs", ".ts", ".py")
HTML_EXTENSIONS = (".html", ".htm")
TAGS = re.compile(r"<(!doctype|html|head|body|style|script)(?![\w-])", re.IGNORECASE)
STYLE_TAG = re.compile(r"<(style)(?![\w-])", re.IGNORECASE)
# A style="..." attribute inside a tag, not a variable named style.
STYLE_ATTR = re.compile(r"<[a-z][^<>]*\sstyle\s*=", re.IGNORECASE)

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)

tool_input = data.get("tool_input") or {}
path = tool_input.get("file_path") or ""
lower = path.lower()
if lower.endswith(SERVER_EXTENSIONS):
    patterns = (TAGS, STYLE_ATTR)
    message = f"HTML, CSS and browser scripts belong in .html, .css and browser module files, not in {path}."
elif lower.endswith(HTML_EXTENSIONS):
    patterns = (STYLE_TAG, STYLE_ATTR)
    message = f"Styles belong in .css files, not inline in {path}."
else:
    sys.exit(0)

texts = [tool_input.get("content"), tool_input.get("new_string")]
texts += [e.get("new_string") for e in tool_input.get("edits") or [] if isinstance(e, dict)]
texts = [t for t in texts if isinstance(t, str)]

if any(p.search(t) for p in patterns for t in texts):
    print(message, file=sys.stderr)
    sys.exit(2)
