#!/usr/bin/env python3
"""Check that every page states its status the same way in both places.

A page's `status` front matter is for tools. The `Status:` line under its
title is for readers, and it is the only one that survives into the Markdown
copies the site serves. They must agree.

Exit status: 0 when every page passes, 1 otherwise.
"""
import pathlib
import re
import sys

DOCS = pathlib.Path(__file__).resolve().parent.parent / "docs"
ALLOWED = {"stable", "draft", "stub"}
bad = []
for page in sorted(DOCS.rglob("*.md")):
    text = page.read_text(encoding="utf-8")
    name = page.relative_to(DOCS)
    front = re.match(r"---\n(.*?)\n---\n", text, re.S)
    meta = re.search(r"^status:\s*(\S+)", front.group(1), re.M) if front else None
    body = re.search(r"^# .+\n\nStatus: `(\w+)`\n", text, re.M)
    if not meta:
        bad.append(f"{name}: no status in the front matter")
    elif meta.group(1) not in ALLOWED:
        bad.append(f"{name}: status must be one of {sorted(ALLOWED)}")
    elif not body:
        bad.append(f"{name}: no 'Status:' line directly under the title")
    elif body.group(1) != meta.group(1):
        bad.append(f"{name}: front matter says {meta.group(1)}, the page says {body.group(1)}")
print("\n".join(bad) or "every page states its status")
sys.exit(1 if bad else 0)
