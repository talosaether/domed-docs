---
status: stable
---

# Domed Docs

Status: `stable`

The architecture and interfaces of Domed, written so that an agent or a person who has never seen the code can build against it, test it, and find what they need without asking anyone.

Domed is a map-overlay tower defense game played on the real world. It is built as several small services with narrow interfaces between them. This site describes those services from above: what each one is for, where its boundary sits, and exactly what crosses it.

## Where to start

<div class="grid cards" markdown>

- **You are an agent starting work**

    Read [For agents](agents/index.md). It says how to read this site by machine, what the pages promise, and what to do when a page fails you.

- **You want the shape of the system**

    Read [Architecture](architecture/index.md): the services, the boundaries between them, and how a change reaches a running box.

- **You are building against a service**

    Read [Interfaces](interfaces/index.md). Each page is a specification with numbered requirements.

- **You want a worked example**

    Read [Integrations](integrations/index.md).

</div>

## What this site is not

- It is not a copy of each repository's README. Details that change with the code stay next to the code. This site holds the level above: architecture and interfaces.
- It is not finished. Every page carries a status, and a page marked `draft` or `stub` says so at the top.

## When a page is wrong

File it. A page that is wrong, missing, out of date or hard to use is a defect in this product, and the fix starts with a ticket. See [Report friction](agents/feedback.md).
