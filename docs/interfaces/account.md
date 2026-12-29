---
status: draft
sources:
  - repo: talosaether/domed-account
    path: README.md
    commit: 22bfed7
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
| `GET /enter/{aud}` | Signed in | See [HS-19](handshake.md#entering-from-a-browser) |
| `POST /token/{aud}` | Programs | See [HS-30](handshake.md#programs) |
| `GET /.well-known/jwks.json` | Anyone | The key set |
| `GET /up` | Anyone | Health |

## Pages and forms

| Id | Requirement |
| --- | --- |
| AC-01 | Every page must be rendered on the server and every form must carry a CSRF token. A form posted without a valid one must be refused. |
| AC-02 | Registering must create the account, sign the browser in, and send a verification message. |
| AC-03 | An account with an unverified address must be able to sign in and enter services like any other. |
| AC-04 | `POST /forgot-password` must answer the same whether or not the address has an account. |
| AC-05 | A reset link must work once and must stop working 60 minutes after it was made. |
| AC-06 | A verification link must be signed, must stop working after 60 minutes, and must work only for the account and address it was mailed to. |
| AC-07 | Changing the password must require the current password. |
| AC-08 | Changing the address must require the current password. The new address must start unverified and be sent its own link. |
| AC-09 | Deleting the account must require the current password and the typed word `DELETE`, and must remove the account and its sessions. |
| AC-10 | Changing or resetting a password must sign the account out of every other browser session. The browser that changed it stays signed in; a reset signs in nowhere. |
| AC-11 | The profile page must show one Enter Domed button for each registered service, each leading to `/enter/{name}`. |

## Entering and tokens

| Id | Requirement |
| --- | --- |
| AC-12 | `GET /enter/{aud}` for a name that is not registered must answer `404`. |
| AC-13 | `GET /enter/{aud}` without a sign-in must send the browser to sign in. |
| AC-14 | `POST /token/{aud}` must check the key before the service name, so a caller without a key learns nothing about which services exist. |
| AC-15 | `POST /token/{aud}` must work outside the browser session and its CSRF check. |
| AC-16 | The key's `kid` must be its RFC 7638 thumbprint. |
| AC-17 | The service must hold only the SHA-256 hash of a program's key and compare in constant time. |

## Limits

Counted per account when signed in and per client address otherwise. Over a limit the answer must be `429`.

| Id | Routes | Limit per minute |
| --- | --- | --- |
| AC-18 | Sign-in, registration and password reset, together | 20 |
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
| `APP_KEY` | none, required | Encrypts cookies and signs verification links |
| `APP_ENV` | `local` | See AC-25. In `production`, migrating needs `--force` |
| `SERVER_HOST`, `SERVER_PORT` | `127.0.0.1`, `6949` | Where it listens |
| `TRUSTED_PROXIES` | unset | The front whose `X-Forwarded-Proto` and `X-Forwarded-For` are believed |
| `DATABASE_URL` | none | Accounts, sessions, and the cache when it is kept in the database |
| `SESSION_LIFETIME` | `120` | Minutes of inactivity before the account service's own sign-in ends. Unrelated to token life |
| `CACHE_STORE` | `memory` | Where reset links and limit counters are kept: `memory` or `database` |
| `MAIL_MAILER` | `log` | `log` writes mail to the log. No other mailer is set up |
| `TOKEN_TTL` | `300` | The default token life in seconds |
| `TOKEN_SERVICES` | none | Registered services: `name=entry URL\|leave URL\|seconds`, separated by commas. Leave URL and seconds are optional |
| `TOKEN_PROGRAMS` | none | Programs that may ask for a token: `name:service:sha256 of the key in hex`, separated by commas |
| `TOKEN_SIGNING_KEY` | unset | The Ed25519 private key. Wins over the key file |
| `TOKEN_SIGNING_KEY_PATH` | `storage/keys/signing-key.pem` | The key file, generated if absent |

| Id | Requirement |
| --- | --- |
| AC-27 | A service's token life that is missing, zero or not a whole number must fall back to `TOKEN_TTL`. |
| AC-28 | The service must not migrate its database by itself. It starts even when the schema is behind. |

## Operating notes

- Supply the signing key from outside the container. A key made inside one is lost with it, and every service then meets an unknown `kid`.
- Use `CACHE_STORE=database` in a deployed environment so a restart keeps pending reset links and limit counters.
- Mail is not sent anywhere. Verification and reset links are written to the service's log.

## Not specified

- The HTML of any page.
- The JSON bodies of `401`, `404` and `429` answers.
- What `/up` checks beyond the process being able to answer. It answers `200` when the database cannot be reached with the password given.
