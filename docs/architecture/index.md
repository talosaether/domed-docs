---
status: draft
sources:
  - repo: talosaether/domed
    path: README.md
    commit: 95092142
  - repo: talosaether/domed-account
    path: README.md
    commit: d2df30d
  - repo: talosaether/domed-gate
    path: README.md
    commit: 501a137
---

# Architecture

Status: `draft`

Domed is a small number of services, each in its own repository when it has more than one consumer or needs a wall around it, and each with one narrow interface to the rest.

## The map

```mermaid
flowchart TB
  player([Player's browser])
  program([Program: CI job, probe])

  subgraph env [One environment]
    front[TLS front]
    account[Account service]
    db[(Account database)]
    gate[Gate proxy]
    web[Game web client]
    server[Game server]
    tiles[Tile pool]
    log[(Event log)]
  end

  upstream[(Map tile archive)]

  player --> front
  program --> front
  front --> account
  front --> gate
  account --> db
  gate -- checks token against published keys --> account
  gate --> web
  gate --> server
  server --> log
  front -. map tiles .-> tiles
  tiles -. on a miss .-> upstream
```

## The parts

| Part | Repository | What it is for | Interface |
| --- | --- | --- | --- |
| Account service | `domed-account` | Registers players, signs them in, and signs the tokens that open services | [Account service](../interfaces/account.md), [Handshake contract](../interfaces/handshake.md) |
| Gate | `domed-gate` | The check a service runs before it loads anything, as a library and as a reverse proxy | [Gate proxy](../interfaces/gate-proxy.md), [Handshake contract](../interfaces/handshake.md) |
| Game | `domed` | The game itself: web client, server, simulation, rules | [The game](game.md) |
| Tile pool | `domed` (a package of the game) | Serves map tiles on demand from a shared pool | [Tile pool](../interfaces/tile-pool.md) |
| Docs | `domed-docs` | This site | [Mission](../mission.md) |

## The boundaries, and why they are where they are

**Accounts are apart from the game.** The account service is written in a different language and framework from the game on purpose, so the two cannot blend. It holds who a player is. It holds no game state and no game settings.

**The token opens a door and nothing else.** A token from the account service answers one question: may this account open this service, and until when. It carries no in-game permissions. What an account may do inside the game is the game's business.

**A service never calls home to check a request.** A service checks a token against the account service's published keys, which it keeps a copy of and refreshes every few minutes. The account service can be down and signed-in players keep playing until their tokens expire.

**A part earns its own repository when one of these is true:** more than one service consumes it; it holds secrets or sits at a different level of trust; it has a different language or release rhythm; or it needs a wall around an autonomous agent's work. The account service and the gate meet that test. The tile pool does not: only the game's viewport consumes it, so it ships inside the game.

**Each environment is whole.** The account service and the gate run beside the game in every environment. No environment shares accounts with another. See [An environment](environment.md).

## Names

| Name | Meaning |
| --- | --- |
| Audience | The name of the one service a token opens. The game's audience is `domed-game` in every environment |
| Environment | One complete, separate running copy of the system |
| Arming | Turning on the token check in an environment that was running without it |
| Sandbox | The environment where changes are tried out first. Its world may be emptied |
