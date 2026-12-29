---
status: stable
---

# Mission

Status: `stable`

**Domed Docs exists so that anyone, agent or person, can understand and build against Domed from the documentation alone.**

## What that commits us to

1. **Agents are first-class readers.** Every page is served as Markdown, the site publishes an `llms.txt` index, and pages are written to be read without the pages around them.
2. **Interfaces are specified, not described.** An interface page states numbered requirements that can each be checked. The measure of an interface page is whether a complete test suite for that interface could be written from the page alone.
3. **Architecture over detail.** This site holds what is true across repositories: the services, their boundaries, and the contracts between them. Detail that changes with the code stays next to the code.
4. **The docs are a product.** They have their own repository, their own issue tracker, their own steward, and the standard of polish expected of a product people choose to use.
5. **Friction is a defect.** When a reader gets stuck, is misled, or has a tool fail on them, that is a bug in the docs. Readers are expected to report it, and every report is answered with a change or a reason.
6. **Public by default.** Everything here may be read by anyone. Secrets, private addresses and anything that would help an attacker more than a builder stay out.

## Where this leads

When the interface pages are complete enough to generate tests from, those tests can stand as a gate between environments: a build moves forward only if it behaves as the documentation says. That is future work. It is the reason the interface pages are written as they are.

## The steward

One repository agent, the docs steward, looks after this repository: building and publishing the site, keeping pages in step with the repositories they describe, answering tickets, and researching what is missing. Its instructions are in `.agents/skills/domed-docs-steward/SKILL.md` in the [repository](https://github.com/talosaether/domed-docs).
