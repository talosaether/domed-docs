---
status: draft
sources:
  - repo: talosaether/domed-account
    path: README.md
    commit: 121adc2
  - repo: talosaether/domed-gate
    path: README.md
    commit: 26d131d
---

# Handshake contract

Status: `draft`

The whole interface between the account service and any service that trusts it. Requirement prefix: `HS`.

The token answers one question: may this account open this service, and until when. It carries no in-game permissions.

!!! info "Where the source lives"
    The contract is kept word for word in the README of both `domed-account` and `domed-gate`. Those two copies are the source. This page restates them as numbered requirements. Their examples use the audience `domed-play`; the game's audience is `domed-game`.

## Roles

| Role | What it does |
| --- | --- |
| Account service | Signs tokens and publishes its public keys |
| Service | Checks a token before it loads anything |
| Player | A person in a browser, signed in to the account service |
| Program | A caller with no browser, holding a key of its own |

## The whole exchange

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as Account service
  participant S as Service

  B->>A: GET /enter/{aud}
  A-->>B: 302 to the service's entry URL with ?token=
  B->>S: GET entry URL ?token=
  S->>A: GET /.well-known/jwks.json (when it holds no fresh key set)
  S-->>B: 302 to its front page, Set-Cookie (HttpOnly)
  B->>S: Later requests, with the cookie
  S-->>B: Content, or 401 / redirect when the check fails
```

## Token

| Id | Requirement |
| --- | --- |
| HS-01 | A token must be a JSON Web Token in compact form, signed with Ed25519, with the header `alg` equal to `EdDSA`. |
| HS-02 | The token header must carry `kid`, the id of the key that signed it. |
| HS-03 | The token must carry exactly these claims: `iss`, `aud`, `sub`, `iat`, `exp`, `jti`. |
| HS-04 | `iss` must be the account service's public base URL, with no trailing slash. |
| HS-05 | `aud` must be the name of the one service the token opens. |
| HS-06 | For a player, `sub` must be the account id: an opaque UUID, never an email address. |
| HS-07 | For a program, `sub` must be `program:<name>`. |
| HS-08 | `iat` and `exp` must be whole seconds since the epoch, and `exp` minus `iat` must equal the token life in force for that service. |
| HS-09 | `jti` must be unique to the token. |

## Keys

| Id | Requirement |
| --- | --- |
| HS-10 | The account service must publish its public keys as a JSON Web Key Set at `GET /.well-known/jwks.json`. The set must hold the key that signs. It may hold others: one that will sign soon, or one that signed tokens still in use. |
| HS-11 | A service must fetch the key set and keep it. It must fetch again when it meets a `kid` it does not hold, and when a token arrives and its copy is older than a set age, five minutes by default. |
| HS-12 | A service must limit how often it fetches, and must not call the account service for every request. |
| HS-36 | A service must accept a token signed by any key in the set, and must find the key by its `kid`. |
| HS-37 | While it cannot fetch, a service must go on using the keys it holds. |
| HS-38 | A key set with no usable key must count as a failed fetch. |

The set age is what makes a withdrawn key stop working. A key is withdrawn by publishing its replacement, never by publishing an empty set. The steps are under [Replacing the signing key](account.md#replacing-the-signing-key).

## The check

| Id | Requirement |
| --- | --- |
| HS-13 | A service must reject a token whose signature does not verify against the key named by `kid`. |
| HS-14 | A service must reject a token whose `alg` is not `EdDSA`. |
| HS-15 | A service must reject a token whose `iss` is not the configured account service. |
| HS-16 | A service must reject a token whose `aud` is not the service's own name. |
| HS-17 | A service must reject a token whose `exp` is not in the future. |
| HS-18 | A service must accept a token that passes HS-13 to HS-17, whatever its `sub`. |
| HS-35 | A service that holds no key set must answer `503` to a request that carries a token, with no redirect and no sign-in address. The token may be good, and the caller tries again. |

## Entering from a browser

| Id | Requirement |
| --- | --- |
| HS-19 | When a signed-in player opens `GET /enter/{aud}` for a registered service, the account service must redirect to that service's registered entry URL with `?token=<jwt>`, the token signed for that audience. |
| HS-20 | On its entry URL, a service given a token that passes the check must store it in an `HttpOnly` cookie and redirect to its own front page. |
| HS-21 | On its entry URL, a service given a token that fails the check must set no cookie. |
| HS-22 | When the check fails on a page navigation, other than as in HS-35, the service must redirect the browser to the account service's `/enter/{aud}`. |
| HS-23 | When the check fails on any other request, other than as in HS-35, the service must answer `401` with a JSON body and must not redirect. |

A request is a **page navigation** when all of these hold: the method is `GET` or `HEAD`; it has no `Authorization` header; and it carries `Sec-Fetch-Mode: navigate`, or it carries no `Sec-Fetch-Mode` header and its `Accept` header includes `text/html`.

## Token life

| Id | Requirement |
| --- | --- |
| HS-24 | The default token life must be 300 seconds. |
| HS-25 | A service registered with its own token life must get tokens of that life in place of the default. |
| HS-26 | A token must not be accepted after `exp`, except for a clock allowance the service itself configures. |

A page load renews by itself through HS-22 for as long as the player stays signed in to the account service. A program, or a page that is already running, gets `401` and must fetch a new token. So signing out, a ban or a changed password takes effect within one token life, with no list of revoked tokens.

## Leaving

| Id | Requirement |
| --- | --- |
| HS-27 | On sign-out the account service must end its own session, then send the browser through each registered service's leave URL with `?return=<a URL on the account service>`. |
| HS-28 | On its leave URL a service must delete its cookie. |
| HS-29 | The service must then redirect to `return` only when `return` begins with the account service's base URL, and otherwise to the account service's front page. |

Leaving is a courtesy to the player's own browser. It does not revoke a token that was copied elsewhere.

## Programs

| Id | Requirement |
| --- | --- |
| HS-30 | `POST /token/{aud}` with `Authorization: Bearer <key>`, where the key is registered for that service, must answer `200` with JSON `{"token": "<jwt>", "exp": <seconds>}`. |
| HS-31 | The token from HS-30 must have the same claims and life as a player's token for that service, with `sub` as in HS-07. |
| HS-32 | A missing key, a wrong key, or a key registered for another service must answer `401` with a JSON body. |
| HS-33 | A right key whose service is not registered must answer `404` with a JSON body. |
| HS-34 | A program calls a service by sending the token as `Authorization: Bearer <jwt>`. A failed check must answer `401` with a JSON body and no redirect. |

## Known gaps, accepted for now

- The token travels once in a URL, so it can land in logs and history.
- A token cannot be revoked before it expires. Its short life is the only limit on a copied token.
- A program's key is long-lived and withdrawn only by configuration. Tokens it already obtained stay good until they expire.

## Not specified

- The exact text of any `401` JSON body beyond what each implementing service documents.
- What a service shows for a failed token on its entry URL, beyond HS-21.
