#!/usr/bin/env python3
"""Report which pages have a source that changed since the page was last checked.

Reads the `sources:` front matter of every page under docs/ and asks GitHub,
through the `gh` CLI, whether the named path changed between the recorded
commit and the repository's default branch.

Usage: scripts/sync-status.py [--json]
Exit status: 0 when every source is unchanged, 1 when any page is behind,
2 when a source could not be read.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

DOCS = pathlib.Path(__file__).resolve().parent.parent / "docs"
ENTRY = re.compile(r"^\s*-\s*repo:\s*(\S+)\s*$")
FIELD = re.compile(r"^\s+(path|commit):\s*(\S+)\s*$")


def sources(page: pathlib.Path) -> list[dict[str, str]]:
    text = page.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return []
    front = text[4:].split("\n---", 1)[0]
    found: list[dict[str, str]] = []
    for line in front.splitlines():
        if (m := ENTRY.match(line)):
            found.append({"repo": m.group(1)})
        elif (m := FIELD.match(line)) and found:
            found[-1][m.group(1)] = m.group(2)
    return [s for s in found if {"repo", "path", "commit"} <= s.keys()]


def changed(repo: str, path: str, commit: str) -> tuple[str, list[str]]:
    """Return (state, files): state is 'same', 'behind' or 'error'."""
    out = subprocess.run(
        ["gh", "api", f"repos/{repo}/compare/{commit}...HEAD",
         "--jq", "[.files[].filename]"],
        capture_output=True, text=True, check=False,
    )
    if out.returncode != 0:
        return "error", [out.stderr.strip().splitlines()[-1] if out.stderr.strip() else "gh failed"]
    prefix = path.rstrip("/")
    files = [f for f in json.loads(out.stdout or "[]")
             if f == prefix or f.startswith(prefix + "/")]
    return ("behind" if files else "same"), files


def main() -> int:
    rows = []
    for page in sorted(DOCS.rglob("*.md")):
        for s in sources(page):
            state, files = changed(s["repo"], s["path"], s["commit"])
            rows.append({"page": str(page.relative_to(DOCS)), **s,
                         "state": state, "detail": files})
    if "--json" in sys.argv:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            mark = {"same": "ok    ", "behind": "BEHIND", "error": "ERROR "}[r["state"]]
            print(f"{mark} {r['page']}  <-  {r['repo']}:{r['path']} @ {r['commit']}")
            for d in r["detail"]:
                print(f"         {d}")
    states = {r["state"] for r in rows}
    return 2 if "error" in states else 1 if "behind" in states else 0


if __name__ == "__main__":
    sys.exit(main())
