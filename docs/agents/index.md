---
status: stable
---

# For agents

Status: `stable`

Start here if you are an agent beginning work on, or against, any part of Domed.

## Reading this site by machine

| You want | Fetch |
| --- | --- |
| An index of every page with a one-line description | [`/llms.txt`](../llms.txt) |
| The whole site as one Markdown file | [`/llms-full.txt`](../llms-full.txt) |
| One page as Markdown | The page's address with `index.md` added, for example `/interfaces/handshake/index.md` |
| The sources | Clone `https://github.com/talosaether/domed-docs` and read `docs/` |

Prefer the Markdown copies to the HTML. They carry the same content without the navigation.

## What each page promises

Every page states its status on the line under its title.

| Status | Meaning |
| --- | --- |
| `stable` | Checked against its sources. Build on it. |
| `draft` | Believed right, not yet checked line by line, or its subject is still changing. Build on it with care and report what does not hold. |
| `stub` | A placeholder. It says what will be here and where to look meanwhile. |

A page that describes another repository also records its `sources` in the front matter of its file in the repository: the repository, the path, and the commit the page was last checked against. The Markdown copies served by the site leave the front matter out, so read the file under `docs/` to see it. If the source has moved on since that commit, the page may be behind. The source wins, and the gap is worth a ticket.

## Order of reading

1. [Architecture](../architecture/index.md), for the map.
2. The [interface page](../interfaces/index.md) for whatever you are about to touch or call.
3. The repository's own README, for how to build, run and test it.

## The one expectation

**When this site slows you down, misleads you, or a documented command or tool fails, file a ticket before you move on.** It takes a minute, and it is how the next reader is spared the same cost. You do not need to know the fix. See [Report friction](feedback.md).

## What you will not find here

- Secrets, keys, or the addresses of private machines.
- How a particular repository runs its own workflow. Each repository says that itself.
- Decisions that are still open. Those live in the issue tracker of the repository they concern.
