---
status: draft
sources:
  - repo: talosaether/domed-account
    path: README.md
    commit: 92f07a5
---

# Account service

Status: `draft`

What `domed-account` offers to players, programs and operators. Requirement prefix: `AC`. Its side of the token exchange is in the [Handshake contract](handshake.md) and is not repeated here.

## What it owns

- Who a player is: registration, sign-in, sign-out, a display name.
- A player's own account upkeep, with no one's help: verify the address, change or reset the password, change the address, delete the account.
- Signing tokens and publishing the keys to check them.

## What it refuses to own

- Game state or game settings.
- In-game permissions, organizations or roles.
- Administration. There is no page for managing someone else's account.
- Revoking a token already issued.
- Undoing a change of address. The old address is told of it, and nothing reverses it.
- Hiding from someone who registers that an address is taken. The form says so. Signing in and asking for a reset link do not tell.

## Routes

| Route | Who | What it does |
| --- | --- | --- |
| `GET`, `POST /register` | Guests | Creates the account, signs in, mails a verification link |
| `GET`, `POST /login` | Guests | Signs in |
| `GET`, `POST /forgot-password` | Guests | Mails a reset link |
| `GET /reset-password/{token}`, `POST /reset-password` | Guests | Sets a new password from the mailed link |
| `GET`, `POST /profile` | Signed in | Display name, verification state, one Enter button per registered service |
| `POST /verify-email` | Signed in | Mails the verification link again |
| `GET /verify-email/{id}/{hash}` | Signed in | Where the mailed link lands |
| `GET`, `POST /account/password` | Signed in | Changes the password |
| `GET`, `POST /account/email` | Signed in | Changes the address |
| `GET`, `POST /account/delete` | Signed in | Deletes the account |
| `POST /logout`, `GET /signed-out/{n}` | Signed in, anyone | Sign-out and the walk through each service's leave URL |
| `GET /enter/{aud}` | Signed in | See [HS-19](handshake.md#entering-from-a-browser). Returns a `state` as in [HS-39](handshake.md#tying-an-entry-to-the-browser-that-asked) |
| `POST /token/{aud}` | Programs | See [HS-30](handshake.md#programs) |
| `GET /.well-known/jwks.json` | Anyone | The key set |
| `GET /up` | Anyone | Health |

## Pages and forms

| Id | Requirement |
| --- | --- |
| AC-01 | Every page must be rendered on the server and every form must carry a CSRF token. A form posted without a valid one must be refused with `403`. |
| AC-02 | Registering must create the account, sign the browser in, and send a verification message. |
| AC-03 | An account with an unverified address must be able to sign in and enter services like any other. |
| AC-04 | `POST /forgot-password` must answer the same whether or not the address has an account. |
| AC-05 | A reset link must work once and must stop working 60 minutes after it was made. |
| AC-34 | Changing the password or deleting the account must end a reset link mailed before it. |
| AC-06 | A verification link must be signed, must stop working after 60 minutes, and must work only for the account and address it was mailed to. |
| AC-07 | Changing the password must require the current password. |
| AC-08 | Changing the address must require the current password. The new address must start unverified and be sent its own link. |
| AC-09 | Deleting the account must require the current password and the typed word `DELETE`, and must remove the account and its sessions. |
| AC-10 | Changing or resetting a password must sign the account out of every other browser session. The browser that changed it stays signed in; a reset signs in nowhere. |
| AC-38 | After a password is changed or reset, a notice that says when must be mailed to the account's address. |
| AC-39 | After the address is changed, a notice that says when must be mailed to the old address, verified or not. It must not name the new address. |
| AC-40 | A refused attempt must send no notice. A notice that cannot be sent must not undo the change. |
| AC-29 | Every message must be sent after the answer. The answer must be the same whether or not the message could be sent. |
| AC-35 | Every answer, redirects and error pages included, must carry `Referrer-Policy: same-origin` and a `Content-Security-Policy` that loads nothing from another site, and runs only the inline script and style marked with a value made for that answer. |
| AC-30 | Every page must offer a choice of light, dark or the device's setting, and must keep it in the browser and not in the account. |
| AC-11 | The profile page must show one Enter Domed button for each registered service, each leading to `/enter/{name}`. |

## Entering and tokens

| Id | Requirement |
| --- | --- |
| AC-12 | `GET /enter/{aud}` for a name that is not registered must answer `404`. |
| AC-13 | `GET /enter/{aud}` without a sign-in must send the browser to sign in. |
| AC-14 | `POST /token/{aud}` must check the key before the service name, so a caller without a key learns nothing about which services exist. |
| AC-15 | `POST /token/{aud}` must work outside the browser session and its CSRF check. |
| AC-16 | The key's `kid` must be its RFC 7638 thumbprint. |
| AC-31 | The key set must hold the key that signs, and each key listed in `TOKEN_PUBLISHED_KEYS`, each once. |
| AC-32 | An entry of `TOKEN_PUBLISHED_KEYS` that is not an Ed25519 public key must stop the service from starting. The message must name the entry's place in the list and must not repeat the entry. |
| AC-17 | The service must hold only the SHA-256 hash of a program's key and compare in constant time. |

## Limits

Counted per account when signed in and per client address otherwise. Over a limit the answer must be `429`, except as in AC-36.

| Id | Routes | Limit per minute |
| --- | --- | --- |
| AC-18 | Sign-in, registration and password reset, together | 20 |
| AC-36 | Sign-in for one email address from one client address, within AC-18. Over it, the form must come back with a message, and the right password must not be tried. It must be the same whether or not the address has an account | 5 |
| AC-19 | Asking for a reset link | 6 |
| AC-20 | Asking for a verification link | 6 |
| AC-21 | Opening a verification link | 6 |
| AC-22 | The three forms that ask for the current password, together | 10 |
| AC-23 | `POST /token/{aud}`, per address | 30 |

## Health and hosts

| Id | Requirement |
| --- | --- |
| AC-24 | `GET /up` must answer `200` when the service is healthy, for any `Host`. |
| AC-25 | Outside the `local` environment, a request whose `Host` is neither the host of `APP_URL` nor a subdomain of it must answer `400`. The port is not compared. `/up` is exempt. |
| AC-26 | With an `https` `APP_URL`, the session and CSRF cookies must be marked `Secure`. |

## Settings

| Setting | Default | Meaning |
| --- | --- | --- |
| `APP_URL` | none | The public base URL. It is the token's `iss` |
| `APP_KEY` | none, required | Encrypts cookies and signs verification links: `base64:` and 32 random bytes in base64. See AC-37 |
| `APP_ENV` | `local` | See AC-25. In `production`, migrating needs `--force` |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `6949` | Where it listens |
| `SERVER_IDLE_TIMEOUT` | `75` | Seconds an idle connection is kept. The published image sets `130`, longer than the front in use keeps one |
| `TRUSTED_PROXIES` | unset | The front whose `X-Forwarded-Proto` and `X-Forwarded-For` are believed |
| `DATABASE_URL` | none | Accounts, sessions, and the cache when it is kept in the database |
| `SESSION_LIFETIME` | `120` | Minutes of inactivity before the account service's own sign-in ends. Unrelated to token life |
| `CACHE_STORE` | `memory` | Where reset links and limit counters are kept: `memory` or `database` |
| `MAIL_MAILER` | `log` | `log` writes mail to the log, links included. `resend` sends it through [Resend](https://resend.com). See [Mail](#mail) |
| `RESEND_API_KEY` | none, required for `resend` | The key Resend gives. One that may only send is enough |
| `MAIL_FROM_ADDRESS` | none, required for `resend` | The address mail is sent from |
| `MAIL_FROM_NAME` | `APP_NAME` | The name mail is sent from |
| `THEME_DEFAULT` | `system` | The look until a person chooses: `light`, `dark` or `system`. Anything else is read as `system` |
| `THEME_STORAGE_KEY` | `account.theme` | The browser's local storage key that holds the choice. A service on the same address can use the same key and share the choice |
| `TOKEN_TTL` | `300` | The default token life in seconds |
| `TOKEN_SERVICES` | none | Registered services: `name=entry URL\|leave URL\|seconds`, separated by commas. Leave URL and seconds are optional |
| `TOKEN_PROGRAMS` | none | Programs that may ask for a token: `name:service:sha256 of the key in hex`, separated by commas |
| `TOKEN_SIGNING_KEY` | unset | The Ed25519 private key. Wins over the key file |
| `TOKEN_SIGNING_KEY_PATH` | `storage/keys/signing-key.pem` | The key file. Generated if absent, except in production. See AC-37 |
| `TOKEN_PUBLISHED_KEYS` | none | Public keys to publish beside the signing key, separated by commas: each the base64 of its DER. See [Replacing the signing key](#replacing-the-signing-key) |

| Id | Requirement |
| --- | --- |
| AC-27 | A service's token life that is missing, zero or not a whole number must fall back to `TOKEN_TTL`. |
| AC-28 | The service must not migrate its database by itself. It starts even when the schema is behind. |
| AC-33 | With `MAIL_MAILER=resend`, the service and its migration must refuse to start without `RESEND_API_KEY` and `MAIL_FROM_ADDRESS`. |
| AC-37 | With `APP_ENV=production`, the service and its migration must refuse to start without a valid `APP_KEY`, and without a valid signing key from `TOKEN_SIGNING_KEY` or the key file. They must generate no key, and the message must not repeat the value. |

In AC-37 an empty value counts as missing, and so do the words `null`, `(null)`, `empty` and `(empty)`.

## Mail

The service sends four messages: a verification link, a reset link, a notice that the password changed, and a notice to the old address that the address changed. The notices hold no link to act on. The same process sends all four, with no queue.

- A send that Resend does not answer within 10 seconds is given up. Nothing is retried, and mail still being sent when the process stops may be lost. The player can ask for another link. A lost notice is not sent again.
- A failed send is one line in the log that begins `mail not sent:`. It names no address and no link.
- A wrong key or a sender's domain that Resend has not verified shows only at the first send.
- With `MAIL_MAILER=log` the links are in the log. Do not use it for real players.
- Leave click tracking off for the sender's domain. It would send reset links through a tracking address.

## Replacing the signing key

The waits below are for the [game server](game-server.md#who-is-calling) and for services that run the [gate](gate-proxy.md) with its default settings.

**A planned change** refuses nobody:

1. Make the new key. Set `TOKEN_PUBLISHED_KEYS` to the public halves of the old key and the new one, leave `TOKEN_SIGNING_KEY` as it is, and restart. Wait 5 minutes, so that every service has fetched the new key.
2. Set `TOKEN_SIGNING_KEY` to the new key and restart. Destroy the old private key. Wait for the longest token life there is: the largest of `TOKEN_TTL` and the lives in `TOKEN_SERVICES`.
3. Unset `TOKEN_PUBLISHED_KEYS` and restart. Every token the old key signed has expired.

To make a key and print the two public halves, with the present `TOKEN_SIGNING_KEY` in `old.key`:

```sh
openssl genpkey -algorithm ed25519 -outform DER | base64 -w0 > new.key
public() { base64 -d "$1" | openssl pkey -inform DER -pubout -outform DER | base64 -w0; }
echo "TOKEN_PUBLISHED_KEYS=$(public old.key),$(public new.key)"
```

**A leaked key** must stop working at once, and every token with it:

1. Set `TOKEN_SIGNING_KEY` to a new key, make sure `TOKEN_PUBLISHED_KEYS` does not list the leaked one, and restart.
2. Restart every service that checks tokens, the game server included. One that is not restarted drops the leaked key at its next good fetch. That can be 5 minutes later, and longer while it cannot reach the key set.

Players then get a new token through the redirect, and programs ask again.

!!! warning "Not yet possible through the game's deploy"
    The game's [deploy](deploy.md#settings) does not pass `TOKEN_PUBLISHED_KEYS` to the account service, so only the steps for a leaked key can be followed there today.

## Operating notes

- Supply `APP_KEY` and the signing key from outside the container. In production the service does not start without them (AC-37). Elsewhere it makes a signing key of its own, which is lost with the container.
- `Strict-Transport-Security` is not sent. It binds the whole host, other services included, so it belongs to the front.
- Use `CACHE_STORE=database` in a deployed environment so a restart keeps pending reset links and limit counters.

## Not specified

- The HTML of any page.
- The JSON bodies of `401`, `404` and `429` answers.
- What `/up` checks beyond the process being able to answer. It answers `200` when the database cannot be reached with the password given.
