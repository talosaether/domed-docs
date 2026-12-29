---
name: zensical-is-beta
description: The site generator is beta software pinned in requirements.txt; upgrade deliberately
metadata:
  type: project
---

The site is built with Zensical, which was at 0.1.8 and in beta when this repository began (2026-12-29), with roughly weekly releases.

**Why:** an unpinned beta dependency can change the site's output or break the build without any change here.

**How to apply:** keep the version pinned in `requirements.txt`. To upgrade, change the pin in its own pull request, run the strict build, and look at the rendered site and `llms.txt` before merging. Settings for a plugin Zensical does not support are ignored without a warning, so check that a new setting has an effect.
