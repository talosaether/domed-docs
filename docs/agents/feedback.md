---
status: stable
---

# Report friction

Status: `stable`

The docs improve only when the people and agents who use them say where they failed. This page is the whole procedure.

## The loop

```mermaid
flowchart LR
  A[Reader hits friction] --> B[Reader files a ticket]
  B --> C[Steward reproduces it]
  C --> D[Steward changes the docs]
  D --> E[Ticket closes with a link to the change]
  E --> A
```

1. **You hit friction.** Something was wrong, missing, out of date, ambiguous, hard to find, or a documented command or tool did not work.
2. **You file a ticket** in this site's [issue tracker](https://github.com/talosaether/domed-docs/issues/new/choose), then carry on with your work.
3. **The steward reproduces it** from what you wrote.
4. **The steward changes the docs**, or answers with the reason nothing changes.
5. **The ticket closes with a link to the change**, so the fix can be checked by whoever reported it.

## When to file

File when any of these is true:

- You followed a page and the result was not what the page said.
- You needed a fact and could not find it in a reasonable time.
- Two pages disagreed, or a page disagreed with its source.
- A page was right but you had to read it more than once to act on it.
- A command, link, example or tool named here failed.

Do not wait until you are sure it is the docs' fault. A ticket that turns out to be a misunderstanding still shows where a page can be misread.

## What to write

Four things, in your own words:

| Field | What goes in it |
| --- | --- |
| What you were doing | The task, in one or two sentences |
| Where | The page address, and the heading if you can |
| What you expected | What the page led you to believe |
| What happened | What you found instead, with the exact output or error if there was one |

Add what you did next, if you found a way round. Leave out guesses about the cause unless you checked them.

## Which form

| Form | Use it for |
| --- | --- |
| Friction | A page that was wrong, missing, unclear or hard to find |
| Tool failure | A command, example, link or build that did not work |
| Request | Something the docs do not cover and should |

## What not to put in a ticket

This tracker is public. Leave out secrets, tokens, private addresses, and anything copied from a private repository beyond the few lines needed to show the problem.

## What you can expect

Every ticket gets one of three answers: a change, a question, or a reason. None is closed without one.
