---
name: ticket-hand-back
description: Faults found while documenting go to the repository that owns them, with a reminder to hand a task back here
metadata:
  type: feedback
---

Open a ticket in the repository that owns the fault. When unsure which, use `talosaether/domed`, where Daedalus triages. Each ticket reminds the implementing agent to hand a task back to domed-docs. (Maintainer, 2026-12-30.)

**Why:** the docs go stale unless the change is passed back.

**How to apply:** look for an existing ticket first. End the new one with a "Hand back to the docs" section: open an issue here naming the ticket, the merge commit and the requirement ids it affects, with nothing private.
