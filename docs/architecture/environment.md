---
status: draft
sources:
  - repo: talosaether/domed-gate
    path: README.md
    commit: 26d131d
  - repo: talosaether/domed-account
    path: README.md
    commit: 121adc2
---

# An environment

Status: `draft`

An environment is one complete running copy of Domed on its own machine: the game, its own account service, its own account database, and its own gate. Environments share nothing. An account made in one does not exist in another.

## Inside one environment

```mermaid
flowchart LR
  browser([Browser]) -- HTTPS --> front[TLS front]
  front -- account pages, key set --> account[Account service]
  front -- everything else --> gate[Gate proxy]
  account --> db[(Account database)]
  gate -. fetches keys .-> account
  gate -- "/api/*, prefix removed" --> server[Game server]
  gate -- other paths --> web[Web client]
```

| Part | Role |
| --- | --- |
| TLS front | Holds the certificate. Decides nothing about who may pass |
| Account service | Sign-in pages, the key set, and `/enter/{aud}` |
| Gate proxy | Runs the token check, then forwards by path |
| Game server, web client | Reachable only through the gate proxy |

The account service and the game answer on the same public address. The account service's `iss` is that address.

!!! note "Not all of this is so today"
    The picture shows the last stage of gating. Today only writes to `/api` go through the gate, and only commands need a token. Reads, map tiles and the web client's files go straight from the TLS front. See [the routes](../interfaces/deploy.md#routes).

## Environments

| Environment | Purpose |
| --- | --- |
| Sandbox | Where a build is tried first. It may be broken or reset at any time |
| Staging | The rehearsal for production. It gets a build after a person has tried it in the sandbox, and is meant to keep its world and its accounts |
| Production | Not yet stood up |

The sandbox and staging run the same services from the same files, and both are armed. A separate operations machine [watches the others](monitoring.md). It runs no part of the game. See [The machines](machines.md).

## Arming

An environment can run without the token check and have it turned on later. Turning it on is called arming.

- One setting per environment switches accounts `off` or `on`. With it `off`, the account service and gate are absent and the game runs as it did before them.
- Arming is a deploy with the switch `on`. Disarming is a deploy with it `off`. Accounts survive disarming.
- The gate proxy itself can gate in stages, from nothing to everything. See [GP-20 to GP-24](../interfaces/gate-proxy.md#which-requests-are-gated).

## What an armed environment must show

These are observable from outside and make a first smoke test.

| Request | Expected |
| --- | --- |
| `GET /_gate/healthz` | `200` |
| `GET /_gate/readyz` | `200` once the gate holds the key set |
| `GET /.well-known/jwks.json` | `200`, at least one Ed25519 key |
| `GET /login` | `200` |
| `GET /enter/domed-game`, not signed in | A redirect to the sign-in page |
| `GET /_gate/whoami`, no token | `401` |
| A gated request with no token | `401`, or a redirect for a page navigation |
