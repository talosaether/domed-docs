---
name: delete-merged-branches
description: Delete a pull request's branch, on GitHub and locally, once it is merged
metadata:
  type: feedback
---

Delete branches as they are merged, without asking each time. (Maintainer, 2026-12-30.)

**Why:** merged branches were being left behind.

**How to apply:** first check that the branch's content is in `main`. Pull requests are squash-merged here, so compare the content and not the history. Keep a branch with unmerged work.
