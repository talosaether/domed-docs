---
status: stable
---

# Interfaces

Status: `stable`

Each page here specifies one interface: what crosses a boundary between two parts of Domed, stated as numbered requirements that can each be checked.

| Interface | Prefix | Between | Status |
| --- | --- | --- | --- |
| [Handshake contract](handshake.md) | `HS` | The account service and any service that trusts it | Draft |
| [Account service](account.md) | `AC` | A player or program and the account service | Draft |
| [Gate proxy](gate-proxy.md) | `GP` | A client and any service placed behind the gate | Draft |
| [Game server](game-server.md) | `GS` | A client and the game's world | Draft |
| [Event formats](events.md) | `EV` | The game server's log and anyone who replays it | Draft |
| [Rules of the game](rules.md) | `RL` | A player's orders and what the world does | Draft |
| [Deploy interface](deploy.md) | `DP` | The account and gate images and the game's deploy | Draft |
| [Tile pool](tile-pool.md) | `TP` | The game's viewport and its map tiles | Draft |

## Reading a requirement

```text
HS-12  A token whose `aud` is not the service's own name must be rejected.
```

- `HS-12` is the requirement's permanent id. Cite it in tests, tickets and commit messages.
- The sentence names a condition and an observable result. A test for it sets up the condition and checks the result.
- *Must* binds. *May* permits. Anything else on the page explains.

## Writing tests from these pages

The pages are written so that a test suite can be derived from them with nothing else to hand.

1. Take one requirement.
2. Build its condition using only what the page's tables define: routes, headers, settings.
3. Assert only what the requirement states. Do not assert incidental detail the page does not promise.
4. Name the test after the id.

When a requirement cannot be tested as written, because the condition is unclear, the result is not observable, or two requirements conflict, that is a defect in the page. [Report it](../agents/feedback.md).

## What is still to come

Every interface named so far has a page. The table above gives the status of each, and each draft lists what it leaves open.
