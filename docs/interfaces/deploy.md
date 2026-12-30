---
status: draft
sources:
  - repo: talosaether/domed
    path: deploy/plygrnd
    commit: 320dd5a0
  - repo: talosaether/domed
    path: .github/workflows/deploy-plygrnd.yml
    commit: 78aa7b2a
  - repo: talosaether/domed-account
    path: Dockerfile, .github/workflows/ci.yml
    commit: 22bfed7
  - repo: talosaether/domed-gate
    path: Dockerfile, .github/workflows/ci.yml
    commit: 73414a1
---

# Deploy interface

Status: `draft`

The game's repository deploys every environment. The account service and the gate proxy each come from their own repository, as an image. This page says what such an image must offer, and what the deploy must do with it. Requirement prefix: `DP`.

What the two services do once they run is on their own pages: [Account service](account.md) and [Gate proxy](gate-proxy.md). *Armed* and *disarmed* are explained under [An environment](../architecture/environment.md#arming).

!!! note "Where this is true today"
    Only the sandbox's deploy knows the two images. Staging's deploy does not have them yet.

!!! note "What this draft rests on"
    This page was written from the source. The sandbox's own service definitions and routes were then run on a private network with a made-up address and made-up keys. The gate image was built from its source, and the account program was a development build from its source. The published images and the deploy workflow itself were not run.

## What an image must offer

| Id | Requirement |
| --- | --- |
| DP-01 | Each push to the service repository's `main` must publish one image, and only after that repository's tests and a trial start of the image have passed. |
| DP-02 | The image must be published as `ghcr.io/talosaether/<repository>`, with two tags: the full commit id, and `main`. |
| DP-03 | A tag must name one image directly, not a list of images. |
| DP-04 | The image must carry the labels `org.opencontainers.image.revision`, the full commit id, and `org.opencontainers.image.source`, the repository's address. |
| DP-05 | The image must hold no secret and no setting that belongs to one environment. Those come from environment variables when it starts. |
| DP-06 | The image must not run as root. |
| DP-07 | The image must carry its own health check, and the check must need no other service. |
| DP-08 | On `SIGTERM` the container must finish and exit with code 0. |

Publishing changes no running environment.

| | Account service | Gate proxy |
| --- | --- | --- |
| Image | `ghcr.io/talosaether/domed-account` | `ghcr.io/talosaether/domed-gate` |
| Port | `8000` | `8080` |
| Health check | `GET /up` | `GET /_gate/healthz` |
| Command | `domed-account` | Built in |
| Migration | `domed-account migrate --force` | None |
| Keeps data | In its database only | No |
| Secrets it is given | Three. See [Settings](#settings) | None |

!!! warning "Healthy is not the same as working"
    Both health checks say only that the process answers. The account service answered `200` on `/up` with a wrong database password. The gate answers `200` on `/_gate/healthz` before it has any keys. Use the [checks after a deploy](#checks-after-a-deploy).

### Migrations

| Id | Requirement |
| --- | --- |
| DP-09 | The account image must hold its own migrations and run them with the command above. It must exit with 0 when they succeed or when there is nothing to do, and with another code when they fail. |
| DP-10 | The migration and the service must run from the same image. |

## Choosing the image

| Id | Requirement |
| --- | --- |
| DP-11 | The deploy must start each image by its digest, `<image>@sha256:<64 hex digits>`, and never by a tag. |
| DP-12 | An armed deploy must fetch both images before it changes anything that runs. If one cannot be fetched, the deploy must stop there. |
| DP-13 | A disarmed deploy must fetch neither. |

Today the two digests are written by hand in the game's repository.

!!! note "Planned, not yet built"
    An armed deploy is to look up what each image's `main` tag names, once, and run that digest. Nobody will move a digest by hand. The deploy will record both digests and the commits they came from, and can be given an older digest for one run.

    DP-02, DP-03 and DP-04 are what that plan needs from an image. A new image will then reach an environment at its next armed deploy, whatever that deploy was for.

## The switch

One setting for each environment, `ACCOUNT_MODE`, says whether a deploy is armed.

| Id | Value | The deploy |
| --- | --- | --- |
| DP-14 | `on` | Must be armed |
| DP-15 | `off`, empty or not set | Must be disarmed |
| DP-16 | Anything else, `Off` included | Must stop before it reaches the machine, and name the value |

## Settings

The deploy gives these to the containers of an armed environment. What each one means is on the service's own page.

One address and one name are shared, and each must be the same everywhere it appears:

| Value | Example | Account service | Gate proxy | Game server |
| --- | --- | --- | --- | --- |
| The public address | `https://game.example.test` | `APP_URL` | `GATE_ISSUER` | `SPIKE_ACCOUNT_ISSUER` |
| The key set | `https://game.example.test/.well-known/jwks.json` | | `GATE_JWKS_URL` | `SPIKE_ACCOUNT_JWKS_URL` |
| The game's service name | `domed-game` | In `TOKEN_SERVICES` | `GATE_AUDIENCE` | `SPIKE_ACCOUNT_AUDIENCE` |

| Id | Requirement |
| --- | --- |
| DP-17 | The game's service name must be `domed-game` in every environment. |
| DP-18 | The game server must be given all three of its values or none. With some of them it refuses to start. |
| DP-19 | The gate proxy and the game server must be able to reach the key set at its public address from inside the environment. |

The account service also gets three secrets:

| Secret | Setting | Form |
| --- | --- | --- |
| Application key | `APP_KEY` | `base64:` and 32 random bytes in base64 |
| Signing key | `TOKEN_SIGNING_KEY` | An Ed25519 private key, DER, in base64 on one line |
| Database password | Inside `DATABASE_URL` | Letters and digits only, because it sits inside an address |

| Id | Requirement |
| --- | --- |
| DP-20 | An armed deploy must stop before it reaches the machine when a secret is missing, holds a line break or a quote, or does not fit the form of the database password. It must name the secret and never print it. |
| DP-21 | The three secrets must stay the same from one deploy to the next. |
| DP-22 | A disarmed deploy must leave none of the three on the machine. |

!!! warning "The service does not notice a missing secret"
    With no signing key the account service starts and makes one of its own, and every new container makes another. With no `APP_KEY` it also starts. The deploy is the only thing that catches either.

The database password is set when the database is first made. Changing the secret later locks the service out of its own database.

The other settings the sandbox's deploy gives:

| Service | Settings |
| --- | --- |
| Account service | `APP_ENV=production`, `APP_DEBUG=false`, `LOG_CHANNEL=stderr`, `DB_CONNECTION=postgres`, `SESSION_DRIVER=database`, `CACHE_STORE=database`, `QUEUE_CONNECTION=sync`, `MAIL_MAILER=log`, `TOKEN_TTL=300`, `TRUSTED_PROXIES`, and a token life of 43200 seconds, 12 hours, for the game |
| Gate proxy | `GATE_COOKIE_SECURE=1`, `GATE_FRONT_PATH=/?player={sub}`, `PROXY_FORWARD_TOKEN=1`, `PROXY_TRUST_FORWARDED=1`, and `PROXY_ROUTES` as below |

```json
[{"prefix":"/","upstream":"http://server:8787","only":["POST /commands"]}]
```

This is stage 1 of the gate, [GP-21](gate-proxy.md#which-requests-are-gated): only commands need a token.

## Routes

The TLS front of an armed environment sends each request to one place:

| Id | Request | Goes to |
| --- | --- | --- |
| DP-23 | `/login`, `/register`, `/logout`, `/signed-out`, `/profile`, `/account`, `/enter`, `/token`, `/forgot-password`, `/reset-password`, `/verify-email`, and anything below them | Account service |
| DP-24 | `/.well-known/jwks.json` | Account service |
| DP-25 | Anything below `/_gate/` | Gate proxy |
| DP-26 | Anything below `/api/`, with a method other than `GET` or `HEAD` | Gate proxy, with `/api` removed |
| DP-27 | Anything below `/api/`, with `GET` or `HEAD` | Game server, with `/api` removed |
| DP-28 | Everything else | Web client |

Routes used only for monitoring are left out here.

| Id | Requirement |
| --- | --- |
| DP-29 | Neither the account service, its database, the gate proxy nor the game server may be reachable from outside except through the front. |
| DP-30 | When disarmed, the front must have no route to the account service or the gate, and each path of DP-23 and DP-24, and `/_gate/readyz`, must answer `404`. |

A service that adds a page outside the paths of DP-23 needs a change in the game's repository before anyone can open it.

## The order of an armed deploy

| Id | Step |
| --- | --- |
| DP-31 | 1. Check the switch and the secrets. Nothing has reached the machine yet. |
| DP-32 | 2. Fetch the images. |
| DP-33 | 3. Start the account database and wait until it is healthy, run the migration, and start the account service only if the migration succeeded. |
| DP-34 | 4. Only then change the game server, the web client, the front and the gate. |
| DP-35 | 5. Run the checks below. |

If step 3 fails, the deploy must stop there. The game goes on as it was. On an environment that was already armed, sign-in can be down until the next good deploy: in the run, `/login` answered `502` while the game answered as before.

## Checks after a deploy

Each request goes through the public address, as a player's would.

| Id | Armed: request | Must answer |
| --- | --- | --- |
| DP-36 | `GET /_gate/readyz` | `200` within 120 seconds |
| DP-37 | `GET /.well-known/jwks.json` | `200`, with at least one key |
| DP-38 | `GET /login` | `200` |
| DP-39 | `POST /api/commands` with no credential | `401` |
| DP-40 | `POST /api/commands` with only `x-dev-player` | `401` |
| DP-41 | `GET /api/health` | `200` |

| Id | Requirement |
| --- | --- |
| DP-42 | The game server's log must say that it is in account mode when armed, and must not when disarmed. The gate answers DP-39 and DP-40 by itself, so they do not prove the server. |
| DP-43 | A failed check must fail the deploy. |

No check signs in, so a deploy does not prove that a good token works. In the run for this page it did: a new account entered through `/enter/domed-game`, and its command was accepted.

## Disarming

| Id | Requirement |
| --- | --- |
| DP-44 | A disarmed deploy must stop and remove the account service, its migration, its database's container and the gate, after the front has stopped sending to them. |
| DP-45 | It must keep the account database's data. The next armed deploy must find every account. |

## Going back

Starting an older account image does not undo a migration that a newer one ran. Whether the older image works with the newer database is not promised.

## Not specified

- **Who is told when an image fails.** A trial of new images before the machine changes, and a report to the service's repository, are proposed and not built.
- **A copy of the account database before a migration.** The deploy takes none.
- **Memory and processor limits** for the two services.
- **How long the registry keeps an old image.** Going back by digest depends on it.
- **The game's own images**, and how staging and production are deployed.
- **Not seen in a run:** DP-01 to DP-04, DP-11 to DP-16, DP-20, DP-22 and DP-43, which are the publishing and deploy workflows' own work, and the `404` of DP-30, because a stand-in took the web client's place. These were read from the source.
