# domed-docs

The documentation for Domed, run as a product of its own. Published at <https://talosaether.github.io/domed-docs/>.

## Mission

**Domed Docs exists so that anyone, agent or person, can understand and build against Domed from the documentation alone.**

- Agents are first-class readers: every page is served as Markdown, with an `llms.txt` index.
- Interfaces are specified as numbered, checkable requirements, in enough detail to write a test suite from the page alone.
- Architecture lives here. Detail that changes with the code stays next to the code.
- Friction is a defect. Readers report it, and every report is answered.
- Public by default. No secret, key or private address belongs here.

The full statement is in [`docs/mission.md`](docs/mission.md).

## Found something wrong?

[Open a ticket.](https://github.com/talosaether/domed-docs/issues/new/choose) You do not need to know the fix.

## Work on the site

Needs Python 3.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/zensical serve            # preview at http://localhost:8000
.venv/bin/zensical build --clean --strict   # what CI runs
```

A push to `main` builds the site in strict mode and publishes it. A pull request builds it and publishes nothing.

## Layout

| Path | What it is |
| --- | --- |
| `docs/` | The pages |
| `zensical.toml` | Site settings and navigation |
| `requirements.txt` | The pinned version of the site generator |
| `scripts/check-pages.py` | Fails when a page's status line and front matter disagree. CI runs it |
| `scripts/sync-status.py` | Reports pages whose sources have changed since they were last checked |
| `.agents/` | The repository agent: its instructions and its memory |
| `.github/` | The publishing workflow and the ticket forms |

## Who looks after it

One repository agent, the docs steward. Its instructions are in [`.agents/skills/domed-docs-steward/SKILL.md`](.agents/skills/domed-docs-steward/SKILL.md). Any agent working here starts with [`AGENTS.md`](AGENTS.md).
