---
status: stable
---

# How pages are written

Status: `stable`

These are the rules every page on this site follows. They exist so that a reader can trust what a page's shape means.

## Front matter

```yaml
---
status: draft            # stable, draft or stub
sources:                 # only on pages that describe another repository
  - repo: owner/name
    path: README.md      # a file or a directory
    commit: 0123abc      # the commit the page was last checked against
---
```

The line under the title repeats the status for readers:

```markdown
# Page title

Status: `draft`
```

`scripts/check-pages.py` fails the build when the two disagree. `scripts/sync-status.py` reads the sources and reports which pages have a source that changed since the recorded commit.

## Architecture pages

- Say what the thing is for before saying how it works.
- Draw the boundary: what it owns, what it refuses to own, and what it talks to.
- Use a diagram where there are more than two parts.
- Stay above the code. Name a file only when a reader must open it.

## Interface pages

An interface page is a specification. It is written so that tests can be derived from it.

- **Requirements are numbered.** Each has a stable id made of a prefix and a number, such as `HS-07`. An id is never reused, and a withdrawn requirement keeps its number and is marked withdrawn.
- **One requirement, one checkable fact.** A requirement names the condition and the observable result: the status code, the header, the body, the state that changed.
- **Requirement words carry weight.** *Must* is a requirement. *May* is permission. A sentence with neither describes and does not bind.
- **Inputs and outputs are in tables**: routes, parameters, status codes, bodies, settings and their defaults.
- **Unknowns are named.** What is not specified, not measured or not decided is listed under its own heading, not left out.

## Examples

- Every example uses the reserved names `example.test` and `localhost`. No real address appears.
- A command is shown with the output that proves it worked.

## Language

- Plain words, short sentences, present tense.
- One name per thing, used everywhere.
- No secret, key or private address, ever. This site is public.
