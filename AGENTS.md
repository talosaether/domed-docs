# Working in domed-docs

This repository is the documentation product for Domed. Read `README.md` for the mission and `docs/agents/conventions.md` for how pages are written.

## Rules for any agent here

1. **Public by default.** Never write a secret, key, token, private address or anything copied wholesale from a private repository. When unsure, leave it out and say so in the pull request.
2. **Strict build before every push.** `python3 scripts/check-pages.py` and `.venv/bin/zensical build --clean --strict` must both pass. The build catches broken links and anchors.
3. **Requirement ids are permanent.** Never renumber or reuse one. Withdraw a requirement by marking it withdrawn.
4. **A page tells the truth about itself.** Keep `status` honest, and update a source's `commit` only after checking the page against that commit.
5. **The source wins.** When a page and the repository it describes disagree, the repository is right and the page is fixed.
6. **Stay in this repository.** Read other repositories; change only this one. Something wrong elsewhere becomes a ticket in that repository's tracker.

## The steward

To act as this repository's agent, follow `.agents/skills/domed-docs-steward/SKILL.md`.
