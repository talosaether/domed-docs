---
status: draft
sources:
  - repo: talosaether/domed-gate
    path: README.md
    commit: 501a137
---

# Gate proxy

Status: `draft`

A reverse proxy that runs the [handshake check](handshake.md#the-check) and forwards to upstreams chosen by path prefix. It puts the check in front of services that do not run it themselves. Requirement prefix: `GP`.

```mermaid
flowchart LR
  c([Client]) --> f[TLS front] --> g[Gate proxy]
  g -- "/_gate/*" --> g
  g -- "/api/*" --> s[Server]
  g -- "other paths" --> w[Web]
```

## What it does to a request, in order

| Id | Requirement |
| --- | --- |
| GP-01 | A request target that two servers could read as two different paths must answer `400`: dot segments (`/../`, and `/..;/`), empty segments (`//`), an encoded slash or backslash, a control character, or broken percent-encoding. So must a request with more than one `Host` header. |
| GP-02 | A path under the reserved prefix must be answered by the proxy itself and never forwarded. |
| GP-03 | Otherwise the route with the longest matching prefix must be chosen. A prefix `/api` matches `/api` and `/api/...`, and does not match `/apix`. |
| GP-04 | With no matching route the answer must be `404`. |
| GP-05 | If the request is gated and the check fails, other than as in GP-14, the proxy must answer `302` to the enter URL for a page navigation and `401` for everything else, and nothing must reach the upstream. |
| GP-06 | Otherwise the request must be forwarded and the upstream's answer sent back as it is. |

"Page navigation" is defined in the [Handshake contract](handshake.md#entering-from-a-browser).

## Reserved routes

The prefix is `/_gate` unless configured otherwise. These take `GET` and `HEAD`.

| Id | Route | Gated | Requirement |
| --- | --- | --- | --- |
| GP-07 | `/_gate/enter?token=` | No | Must check the token, set the cookie, and redirect to the front path, other than as in [GP-50](#entry-state). A token that fails must set no cookie and must get an error page with a link to sign in, not a redirect. |
| GP-08 | `/_gate/leave?return=` | No | Must delete the cookie and redirect as in [HS-29](handshake.md#leaving). |
| GP-09 | `/_gate/whoami` | Yes | Must answer `200` with JSON `{"sub", "exp", "expires_at"}` for a valid token. A failure must be `401`, or `503` as in GP-14, and never a redirect. |
| GP-10 | `/_gate/healthz` | No | Must answer `200 {"ok":true}` whenever the process is up. |
| GP-11 | `/_gate/readyz` | No | Must answer `200` once a key set with at least one usable key has been loaded. Before that it must answer `503` with `{"ready":false,"reason":"keys_not_loaded"}`. It must also answer `503` while shutting down. |
| GP-12 | Health and ready | No | Must never answer with a redirect. |

### Entry state

With `GATE_ENTRY_STATE=1` the proxy ties each entry to the browser that asked for it, as in [HS-41 and HS-42](handshake.md#tying-an-entry-to-the-browser-that-asked). It is off unless set.

| Id | Requirement |
| --- | --- |
| GP-50 | With it on, a good token that comes to `/_gate/enter` without the `state` this browser holds must not be used. The proxy must answer `303` to the enter URL with a random `state`, and keep that value in an `HttpOnly` cookie named after the gate's cookie with `_state` added. |
| GP-51 | With it on, a good token that comes with this browser's `state` must let the browser in as in GP-07, and the state cookie must be deleted. |
| GP-52 | After sending a browser away with a `state` three times in a row, the proxy must answer the next good token without it with an error page, status `401`, and not another redirect. |

!!! warning "The account service must return `state`"
    Turn this on only when it does. With one that does not, every player gets the error page of GP-52 and nobody can enter.

## The 401 body, and the 503 without keys

| Id | Requirement |
| --- | --- |
| GP-13 | A `401` from a failed check must carry JSON `{"error":"unauthorized","reason":"...","enter":"<enter URL>"}`. |
| GP-14 | While the proxy holds no key set, a gated request that carries a token must answer `503` with `Retry-After: 1` and must not redirect. For a request that is not a page navigation the body must be JSON `{"error":"unavailable","reason":"keys_unavailable"}`, with no `enter`. This holds on `/_gate/whoami` and `/_gate/enter` too, and `/_gate/enter` must set no cookie. |
| GP-46 | While the proxy holds no key set, a gated request with no token must still be answered as a refusal: `401`, or `302` for a page navigation. |

A page that receives this body sends the browser to `enter`, or reloads, to get a new token. A page that receives the `503` of GP-14 tries again and sends no one to sign in.

## Routes

`PROXY_ROUTES` is a JSON list. Each route has:

| Key | Default | Meaning |
| --- | --- | --- |
| `prefix` | required | The path prefix this route takes |
| `upstream` | required | Where it forwards to: `http://host:port`, optionally with a base path |
| `strip` | `false` | Remove the prefix before forwarding, so `/api/state` arrives as `/state` |
| `gate` | `all` | `all`: requests on this route are gated. `none`: none are |
| `only` | none | A list of rules. When present, these are the only gated requests on the route |
| `exempt` | none | A list of rules that are never gated on this route |

`PROXY_EXEMPT` is a list of rules never gated on any route.

A **rule** is `[METHOD ]path`. The path is exact, or, ending in `/*`, a prefix: `/assets/*` covers `/assets` and everything under it.

## Which requests are gated

| Id | Requirement |
| --- | --- |
| GP-15 | A request must be gated when its route has `gate: all`, no exemption matches it, and, if the route has `only`, one of those rules matches it. |
| GP-16 | A rule without a method must hold for every method. A `GET` rule must also cover `HEAD`. |
| GP-17 | A rule in `PROXY_EXEMPT` must be compared with the path the client sent. A rule inside a route must be compared with the path the upstream receives. |
| GP-18 | An exemption must match exactly. A near miss stays gated. |
| GP-19 | An `only` rule must match every spelling that some server might read as its path: another case, a trailing slash, a `;` part, a space at an end, or a second layer of percent-encoding. So `POST /commands` also gates `/Commands/`, `/commands;a`, `/commands%20` and `/%2563ommands`. |

Gating can be turned on in stages. Each stage is a change of settings and a restart.

| Id | Stage | Settings | Required effect |
| --- | --- | --- | --- |
| GP-20 | 0 | `"gate":"none"` on every route | Nothing is gated. The gate's cookie and the identity header are still removed from what the client sent |
| GP-21 | 1 | `"only":["POST /commands"]` on the API route | Only commands need a token |
| GP-22 | 2 | `"gate":"all"` on the API route, with `exempt` | The whole API needs a token. Pages stay open |
| GP-23 | 3 | `"gate":"all"` on every route | Opening the page without a token redirects to sign in |
| GP-24 | Any | | The reserved routes must work from stage 0 on |

## What is forwarded

| Id | Requirement |
| --- | --- |
| GP-25 | Method, path, query and body must go through unchanged, apart from a stripped prefix. The body must be streamed, not buffered. |
| GP-26 | The upstream's status, headers and body must come back unchanged, including `206` answers, repeated `Set-Cookie` headers and redirects. The proxy must not follow a redirect. |
| GP-27 | The gate's cookies, the one that holds the token and the one that holds the `state`, must be removed from the `Cookie` header on every forwarded request. Other cookies must go on. |
| GP-28 | On a gated request that sent `Authorization`, that header must be removed, unless `PROXY_STRIP_BEARER=0`. On a request that is not gated, `Authorization` must be forwarded unread. |
| GP-29 | With an identity header configured, a header of that name from the client must be removed on every forwarded request, gated or not, and so must the spelling with `_` in place of `-`. |
| GP-30 | With an identity header configured, on a gated request the header must be set to the token's `sub`. |
| GP-31 | With `PROXY_FORWARD_TOKEN=1`, the verified token must be sent to the upstream as `Authorization: Bearer` on every admitted request, however it arrived. |
| GP-32 | `Host` must be the one the client sent, unless `PROXY_PRESERVE_HOST=0`. |
| GP-33 | `X-Forwarded-For`, `X-Forwarded-Proto` and `X-Forwarded-Host` must be set from what the proxy itself saw, and any the client sent dropped. With `PROXY_TRUST_FORWARDED=1` the ones that arrived must be kept and the caller's address added to `X-Forwarded-For`. |
| GP-53 | `Forwarded`, `X-Real-IP`, and any spelling of an `X-Forwarded-` header with `_` in place of `-`, must always be dropped. An upstream reads the caller's address from `X-Forwarded-For`. |
| GP-34 | Hop-by-hop headers must be removed in both directions, and so must any header named in `Connection`, except as in GP-49. |
| GP-49 | `Content-Length` and `Host` must be kept even when a `Connection` header names them. Without its length, a body could be read as a second request that passed no check. |

An upstream can trust the identity header only if nothing but the proxy can reach it.

## When it cannot forward

| Id | Case | Required answer |
| --- | --- | --- |
| GP-35 | The upstream refuses or drops the connection | `502 {"error":"upstream_unreachable","route":"...","code":"..."}` |
| GP-36 | The upstream is silent for the upstream timeout | `504 {"error":"upstream_timeout",...}` |
| GP-37 | The upstream stalls after it began to answer | The client's connection is closed |
| GP-54 | The upstream's answer cannot be read or sent on, such as a status below 100 | `502` as in GP-35, with the code `BAD_ANSWER` |
| GP-55 | No connection to the upstream comes free within `PROXY_UPSTREAM_QUEUE_TIMEOUT_MS` | `503 {"error":"upstream_busy","route":"..."}` with `Retry-After: 1` |
| GP-38 | An upgrade request, such as a WebSocket | `501 {"error":"upgrade_not_supported",...}` |

| Id | Requirement |
| --- | --- |
| GP-56 | Admitted requests and requests that are not gated must use separate connections to an upstream, each up to `PROXY_UPSTREAM_MAX_SOCKETS`. Callers with no token must not be able to use up the connections that signed-in callers need. |
| GP-57 | A client that takes longer than `PROXY_REQUEST_TIMEOUT_MS` to send a whole request, body included, must have its connection closed. |

Not supported: WebSocket and other upgrades, `CONNECT`, trailers, TLS on the listening side.

## Start and stop

| Id | Requirement |
| --- | --- |
| GP-39 | At start the proxy must fetch the key set and retry, pausing 0.25 s and doubling to at most 10 s, until it has one with at least one usable key. |
| GP-40 | Requests that are not gated must be forwarded from the first moment, with or without keys. |
| GP-41 | On `SIGTERM` or `SIGINT` the proxy must stop accepting connections, let requests in flight finish, and exit. After the shutdown grace it must close what is left. |
| GP-42 | The proxy must refuse to start on settings it cannot read, and say which part. |
| GP-43 | The proxy must not log requests, tokens or cookies. |

## Keys and the check

| Id | Requirement |
| --- | --- |
| GP-44 | The key set must be fetched again when a token names a `kid` the proxy does not hold, and when a token arrives and the set is older than the maximum age. It must not be fetched more often than the minimum refetch interval, except that a failed fetch may be retried after 2 seconds. |
| GP-45 | With the verified-token cache on, a token that passed the check may skip the signature check on repeat, and must still be refused the moment it expires. Each successful fetch of the key set must empty the cache. |
| GP-47 | While fetches fail, the proxy must go on using the keys it holds. |
| GP-48 | A key set with no usable key must count as a failed fetch, and must not replace keys the proxy holds. |

So a key is withdrawn by publishing its replacement, never by publishing an empty set. See [Replacing the signing key](account.md#replacing-the-signing-key).

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `PROXY_ROUTES` | required | The routes, as JSON |
| `PROXY_EXEMPT` | none | Rules never gated, as JSON or separated by commas |
| `PROXY_HOST`, `PROXY_PORT` | `127.0.0.1`, `8080` | Where the proxy listens. The image sets the host to `0.0.0.0` |
| `PROXY_RESERVED_PREFIX` | `/_gate` | The prefix of the proxy's own routes |
| `PROXY_IDENTITY_HEADER` | unset | The header that carries the verified account id to the upstream |
| `PROXY_STRIP_BEARER` | `1` | Remove an `Authorization` header the gate used |
| `PROXY_FORWARD_TOKEN` | `0` | Send the verified token on to the upstream |
| `PROXY_PRESERVE_HOST` | `1` | Forward the client's `Host` |
| `PROXY_TRUST_FORWARDED` | `0` | Keep the `X-Forwarded-*` headers that arrived |
| `PROXY_UPSTREAM_TIMEOUT_MS` | `30000` | Silence allowed on an upstream connection before `504` |
| `PROXY_UPSTREAM_MAX_SOCKETS` | `64` | The most connections to one upstream at a time, counted separately as in GP-56 |
| `PROXY_UPSTREAM_QUEUE_TIMEOUT_MS` | `5000` | How long a request may wait for a connection to an upstream before `503` |
| `PROXY_REQUEST_TIMEOUT_MS` | `60000` | How long a client may take to send a whole request. Raise it for large uploads over slow lines |
| `PROXY_KEEPALIVE_TIMEOUT_MS` | `130000` | How long an idle client connection is kept |
| `PROXY_SHUTDOWN_GRACE_MS` | `10000` | How long requests in flight get at shutdown |
| `GATE_ISSUER` | required | The account service's public base URL, compared against `iss` |
| `GATE_AUDIENCE` | required | This service's own name, compared against `aud` |
| `GATE_JWKS_URL` | `$GATE_ISSUER/.well-known/jwks.json` | Where the key set is fetched. May be an internal address |
| `GATE_ENTER_URL` | `$GATE_ISSUER/enter/$GATE_AUDIENCE` | Where browsers are sent for a token |
| `GATE_COOKIE_NAME` | `gate_token` | The cookie that holds the token |
| `GATE_COOKIE_PATH` | `/` | The path the cookie is limited to |
| `GATE_COOKIE_SECURE` | `0` | Add `Secure` to the cookie. Turn it on behind HTTPS |
| `GATE_FRONT_PATH` | `/` | Where enter redirects after setting the cookie. `{sub}` is replaced by the account id |
| `GATE_ENTRY_STATE` | `0` | `1` ties each entry to the browser that asked. See [Entry state](#entry-state) |
| `GATE_CLOCK_SKEW_SECONDS` | `5` | How long past `exp` a token is still accepted |
| `GATE_JWKS_MIN_REFETCH_SECONDS` | `30` | The least time between two fetches of the key set |
| `GATE_JWKS_MAX_AGE_SECONDS` | `300` | How old the key set may get before the next token makes the gate fetch it again |
| `GATE_JWKS_TIMEOUT_MS` | `5000` | How long a fetch of the key set may take |
| `GATE_VERIFIED_CACHE_SIZE` | `1024` | Tokens remembered as verified. `0` turns the cache off |

A yes/no setting takes `1`, `true`, `yes`, `on` or `0`, `false`, `no`, `off`.

## Not measured, not specified

- Behaviour on a machine with one core, behind real TLS, or over hours.
- The latency of a refused request.
- The HTML of the error pages in GP-07 and GP-52.
