---
status: draft
sources:
  - repo: talosaether/domed-account
    path: README.md
    commit: d2df30d
---

# Call a service from a program

Status: `draft`

A job or a probe has no browser to sign in with. It holds a key of its own, trades it for a token, and sends the token with each call. This relies on [HS-30 to HS-34](../interfaces/handshake.md#programs).

## 1. Make a key and its hash

Run this where the key will be kept, not in a shared session. The account service is given only the hash.

```sh
key=$(openssl rand -hex 32); echo "key: $key"; printf %s "$key" | sha256sum
```

## 2. Register the program

Add an entry to the account service's `TOKEN_PROGRAMS` and restart it:

```text
TOKEN_PROGRAMS=nightly-probe:my-service:<sha256 of the key in hex>
```

A key opens one service. A program that needs two services has two entries.

## 3. Ask for a token

```sh
curl -sS -X POST -H "Authorization: Bearer $PROGRAM_KEY" \
  https://account.example.test/token/my-service
```

```json
{"token":"<jwt>","exp":1798500000}
```

| Answer | Meaning |
| --- | --- |
| `200` | A token, and the second it expires |
| `401` | The key is missing, wrong, or registered for another service |
| `404` | The key is right and the service is not registered |
| `429` | More than 30 requests in a minute from this address |

## 4. Call the service

```sh
curl -sS -H "Authorization: Bearer $TOKEN" https://my-service.example.test/api/state
```

A `401` means the token has expired or does not fit this service. It is never a redirect ([HS-34](../interfaces/handshake.md#programs)).

## 5. Renew

Keep `exp` from step 3. Ask for a new token shortly before it, or when a call answers `401`. Do not ask before every call: the route is limited.

## To withdraw a program

Remove its entry and restart the account service. Tokens it already holds stay good until they expire.
