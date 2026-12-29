# .agents/memory

The steward's durable memory, committed so it travels with the repository.

- One file, one fact. Front matter: `name` (a short slug), `description` (one line), `metadata.type` (`feedback`, `project` or `reference`).
- `MEMORY.md` is the index: one line per memory, no content.
- Save what would change how the next session works: a correction from the maintainer, a recurring kind of ticket, a quirk of the toolchain. Do not save what the repository already records.
- Nothing private. This directory is public like the rest.

To have Claude Code write memories here, set `autoMemoryDirectory` to this directory's absolute path in the checkout's `.claude/settings.local.json`, which git ignores.
