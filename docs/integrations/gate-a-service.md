---
status: draft
sources:
  - repo: talosaether/domed-gate
    path: README.md
    commit: 501a137
---

# Put a service behind the gate

Status: `draft`

You have a service that should open only for signed-in accounts. There are two ways, and both end at the same [check](../interfaces/handshake.md#the-check).

| Way | Use it when |
| --- | --- |
| The gate proxy, in front of the service | The service should not know about tokens at all, or is not written in JavaScript |
| The gate library, inside the service | The service is a Node program and wants the identity directly |

## 1. Pick the service's name

The name is the token's audience. Use the repository's name, the same in every environment. Here: `my-service`.

## 2. Register it with the account service

Add it to the account service's `TOKEN_SERVICES`, with its entry URL, its leave URL, and, if the default five minutes does not suit, its own token life in seconds:

```text
TOKEN_SERVICES=my-service=https://my-service.example.test/_gate/enter|https://my-service.example.test/_gate/leave|900
```

A name not registered here answers `404` at `/enter/my-service` ([AC-12](../interfaces/account.md#entering-and-tokens)).

## 3a. Run the gate proxy in front

```sh
PROXY_HOST=0.0.0.0
PROXY_ROUTES='[{"prefix":"/api","upstream":"http://server:8787","strip":true},{"prefix":"/","upstream":"http://web:80"}]'
PROXY_TRUST_FORWARDED=1
PROXY_IDENTITY_HEADER=x-account-id
GATE_ISSUER=https://account.example.test
GATE_AUDIENCE=my-service
GATE_COOKIE_SECURE=1
GATE_ENTRY_STATE=1
```

`GATE_ENTRY_STATE=1` stops a link from signing a visitor in to somebody else's account. Leave it out if the account service does not return `state` yet, or nobody can enter ([GP-50 to GP-52](../interfaces/gate-proxy.md#entry-state)).

Point your TLS front at the proxy for every path. The service now receives only admitted requests, each carrying the verified account id in `x-account-id` ([GP-30](../interfaces/gate-proxy.md#what-is-forwarded)).

!!! warning
    The service can trust that header only if nothing but the proxy can reach it. Do not publish the service's own port.

To turn gating on gradually, see the stages [GP-20 to GP-23](../interfaces/gate-proxy.md#which-requests-are-gated).

## 3b. Or use the gate library inside a Node service

```js
import { createServer } from 'node:http';
import { createGate } from './src/gate.mjs';

const gate = createGate({
  issuer: 'https://account.example.test',
  jwksUrl: 'https://account.example.test/.well-known/jwks.json',
  audience: 'my-service',
  enterUrl: 'https://account.example.test/enter/my-service',
  cookieName: 'my_service_token',
  cookieSecure: true,
  entryState: true, // as GATE_ENTRY_STATE above
});

createServer(async (req, res) => {
  if (req.url.startsWith('/enter?')) return gate.enter(req, res);

  const identity = await gate.guard(req, res);
  if (!identity) return; // the gate has already answered

  res.end(`hello ${identity.sub}\n`);
}).listen(8080);
```

## 4. Handle an expired token in the page

A page that is already open gets `401` when its token expires ([HS-23](../interfaces/handshake.md#entering-from-a-browser)). The body names where to go ([GP-13](../interfaces/gate-proxy.md#the-401-body-and-the-503-without-keys)):

```js
const res = await fetch('/api/state');
if (res.status === 401) {
  const { enter } = await res.json();
  location.href = enter;
}
```

A `503` is different. It means the gate cannot check tokens yet, as in the seconds after it starts ([GP-14](../interfaces/gate-proxy.md#the-401-body-and-the-503-without-keys)), or that your service has no connection free ([GP-55](../interfaces/gate-proxy.md#when-it-cannot-forward)). Try the call again shortly, and do not send the player to sign in.

## 5. Prove it

| Check | Expected |
| --- | --- |
| `curl -i https://my-service.example.test/_gate/readyz` | `200` |
| `curl -i https://my-service.example.test/api/state` | `401` with a JSON body |
| `curl -i -H 'Accept: text/html' https://my-service.example.test/` | `302` to the account service's `/enter/my-service` |
| Sign in, then open `https://account.example.test/enter/my-service` | The service's front page |

## Remember

- A `sub` is not always an account id. A program's token carries `program:<name>` ([HS-07](../interfaces/handshake.md#token)).
- The token says who may enter. What they may do once inside is your service's own decision.
