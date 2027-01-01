---
status: draft
sources:
  - repo: talosaether/domed
    path: deploy/plygrnd
    commit: 95092142
  - repo: talosaether/domed
    path: .github/workflows/deploy-plygrnd.yml
    commit: 95092142
  - repo: talosaether/domed-account
    path: Dockerfile, .github/workflows/ci.yml
    commit: d2df30d
  - repo: talosaether/domed-gate
    path: Dockerfile, .github/workflows/ci.yml
    commit: 501a137
---

# Deploy interface

Status: `draft`

The game's repository deploys every environment. The account service and the gate proxy each come from their own repository, as an image. This page says what such an image must offer, and what the deploy must do with it. Requirement prefix: `DP`.

What the two services do once they run is on their own pages: [Account service](account.md) and [Gate proxy](gate-proxy.md). *Armed* and *disarmed* are explained under [An environment](../architecture/environment.md#arming).

!!! note "Where this is true today"
    One workflow deploys the sandbox and staging, from the same files and with the same steps. Both are armed, and both run the [tile pool](tile-pool.md).

!!! note "What this draft rests on"
    This page was written from the source. The shared service definitions and routes were then run on a private network with a made-up address and made-up keys. The gate image was built from its source, and the account program was a development build from its source. No deploy was started for this page. The logs and records of armed deploys to the sandbox and to staging were read, and the deploy's own tests were run.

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

## Choosing the environment

A person starts each deploy and names the environment. Its secrets, its switch and its settings are that environment's own.

| Id | Requirement |
| --- | --- |
| DP-56 | A deploy to any environment but the sandbox must be given the game server's digest and the commit it was built from, or stop before it reaches the machine. A sandbox deploy given neither must take both from staging's newest successful deployment record. |
| DP-57 | A digest without its commit, or a commit without a digest, must stop the deploy before it reaches the machine. |
| DP-58 | The deploy must stop when two environments' machines have the same address, or when the address is the operations machine's. |
| DP-59 | The deploy must check the machine's SSH identity against the one recorded for that environment. With none recorded it must stop before it connects. It must never ask the machine for its own identity. |
| DP-60 | A deploy that empties or replaces the world of any environment but the sandbox must also be given that environment's name as a confirmation, or stop before it reaches the machine. |
| DP-61 | Deploys to one environment must run one at a time, and a running one must not be cancelled for a newer one. |

Nothing checks that the sandbox ran a build before staging gets it. See [Releasing to staging](../architecture/delivery.md#releasing-to-staging).

## Choosing the image

| Id | Requirement |
| --- | --- |
| DP-11 | The deploy must start each image by its digest, `<image>@sha256:<64 hex digits>`, and never by a tag. |
| DP-12 | An armed deploy must fetch both images before it changes anything that runs. If one cannot be fetched, the deploy must stop there. |
| DP-13 | A disarmed deploy must fetch neither. |

### Which build a deploy takes

Without a given digest, a new image reaches an environment at its next armed deploy, whatever that deploy was for. A staging deploy should be given both digests from the sandbox's record, or it can run a newer image than the sandbox did.

| Id | Requirement |
| --- | --- |
| DP-46 | An armed deploy must take the image that `main` names when it fetches, read that image's digest once, and use the digest for the rest of the run. A push to `main` during the run must change nothing. |
| DP-47 | A deploy may be given `account_digest`, `gate_digest` or both. It must then run that digest in place of what `main` names. An image given no digest must still follow `main`. |
| DP-48 | A given digest that is not `sha256:` and 64 lowercase hex digits, or any digest given to a disarmed deploy, must stop the deploy before it reaches the machine. |
| DP-49 | When the machine cannot name exactly one digest for an image it fetched, the deploy must stop before it changes anything that runs. |
| DP-50 | After the start, the account service, its migration and the gate must each be found running, or to have run, the image that was fetched. If not, the deploy must fail. |
| DP-51 | The deploy's record must name, for each of the two images, its digest, the commit from its `revision` label, and whether `main` or a given digest chose it. Without a proper label the commit is recorded as `unknown`. |

A given digest lasts for one run. The next armed deploy without it follows `main` again.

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
| DP-20 | An armed deploy must stop before it reaches the machine when a secret is missing, holds a line break or a quote, has white space at an end, or does not fit the form of the database password. It must name the secret and never print it. |
| DP-21 | The three secrets must stay the same from one deploy to the next, unless one is changed on purpose. |
| DP-22 | A disarmed deploy must leave none of the three on the machine. |

The account service checks the first two itself: in production it and its migration refuse to start without them ([AC-37](account.md#settings)). An account image from before that rule starts anyway, and makes a new signing key in every container.

The database password is set when the database is first made. Changing the secret later locks the service out of its own database, and no steps for changing it exist yet. For the signing key, see [Replacing the signing key](account.md#replacing-the-signing-key).

Each environment also sets its own mail and look. What they mean is under [the account service's settings](account.md#settings).

| Setting | Kept as |
| --- | --- |
| `MAIL_MAILER`, `RESEND_API_KEY`, `MAIL_FROM_ADDRESS` | Secrets of the environment |
| `THEME_DEFAULT`, `THEME_STORAGE_KEY` | Variables of the environment |

| Id | Requirement |
| --- | --- |
| DP-62 | An armed deploy must stop before it reaches the machine when `MAIL_MAILER` is neither empty, `log` nor `resend`, or when it is `resend` and the key or the sender's address is missing. |
| DP-63 | An armed deploy must stop before it reaches the machine when `THEME_DEFAULT` is neither empty, `light`, `dark` nor `system`. |

An empty `MAIL_MAILER` means `log`: no mail is sent, and the links are in the service's log.

The other settings the deploy gives:

| Service | Settings |
| --- | --- |
| Account service | `APP_ENV=production`, `APP_DEBUG=false`, `LOG_CHANNEL=stderr`, `DB_CONNECTION=postgres`, `SESSION_DRIVER=database`, `CACHE_STORE=database`, `QUEUE_CONNECTION=sync`, `TOKEN_TTL=300`, `TRUSTED_PROXIES`, and a token life of 43200 seconds, 12 hours, for the game |
| Gate proxy | `GATE_COOKIE_SECURE=1`, `GATE_ENTRY_STATE=1`, `GATE_FRONT_PATH=/?player={sub}`, `PROXY_FORWARD_TOKEN=1`, `PROXY_TRUST_FORWARDED=1`, and `PROXY_ROUTES` as below |

```json
[{"prefix":"/","upstream":"http://server:8787","only":["POST /commands"]}]
```

This is stage 1 of the gate, [GP-21](gate-proxy.md#which-requests-are-gated): only commands need a token.

!!! warning "The account image and the gate image must fit each other"
    `GATE_ENTRY_STATE=1` makes the gate refuse a token that comes back without its [`state`](gate-proxy.md#entry-state). Beside an account image too old to return one, nobody can enter, and every check of the deploy still passes. An older gate ignores the setting, and the protection is then off. So give both digests from one deployment record, never `account_digest` alone for an older image.

## Routes

The TLS front of an armed environment sends each request to one place. DP-52 holds for a disarmed one too:

| Id | Request | Goes to |
| --- | --- | --- |
| DP-23 | `/login`, `/register`, `/logout`, `/signed-out`, `/profile`, `/account`, `/enter`, `/token`, `/forgot-password`, `/reset-password`, `/verify-email`, and anything below them | Account service |
| DP-24 | `/.well-known/jwks.json` | Account service |
| DP-25 | Anything below `/_gate/` | Gate proxy |
| DP-26 | Anything below `/api/`, with a method other than `GET` or `HEAD` | Gate proxy, with `/api` removed |
| DP-27 | Anything below `/api/`, with `GET` or `HEAD` | Game server, with `/api` removed |
| DP-52 | Anything below `/tiles/`, with any method, armed or not | [Tile pool](tile-pool.md), with the path unchanged |
| DP-28 | Everything else | Web client |

Routes used only for [monitoring](../architecture/monitoring.md) are left out here.

| Id | Requirement |
| --- | --- |
| DP-29 | None of the account service, its database, the gate proxy, the game server and the tile pool may be reachable from outside except through the front. |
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

No check signs in, so a deploy does not prove that a good token works. To prove it, enter in a private window: a browser that already holds the gate's cookie skips the entry. In the run for this page it did: a new account entered through `/enter/domed-game`, and its command was accepted.

### The tile pool

Every deploy checks the tile pool, armed or not.

| Id | Requirement |
| --- | --- |
| DP-53 | The deploy must fail when `GET /tiles/live` does not come to answer `200`, when `/tiles/health` gives no health body, or when that body says the pool is `down`. |
| DP-54 | The deploy must ask for one tile. When the tile's upstream is at fault, the deploy must warn and go on, because the game runs without tiles. |
| DP-64 | The deploy must fail when the page it serves does not ask for tiles at `/tiles`, or when `/basemap/style.json` does not answer `200` with a vector source named `region`. |
| DP-55 | The deploy must refuse a commit too old to hold the tile pool, before it reaches the machine. |

## Disarming

| Id | Requirement |
| --- | --- |
| DP-44 | A disarmed deploy must stop and remove the account service, its migration, its database's container and the gate, after the front has stopped sending to them. |
| DP-45 | It must keep the account database's data. The next armed deploy must find every account. |

## Going back

Starting an older account image does not undo a migration that a newer one ran. Whether the older image works with the newer database is not promised, and every check above can pass when it does not. Compare the migrations of the two commits first.

To go back for one deploy, give it the older digests, both from one deploy record ([DP-47](#which-build-a-deploy-takes)). See [why they must fit](#settings). Going back with the game server is under [Going back](../architecture/delivery.md#going-back). To go back for good, revert the change in the image's own repository, because the next deploy follows `main`.

## Not specified

- **Who is told when an image fails.** A trial of new images before the machine changes, and a report to the service's repository, are proposed and not built.
- **A copy of the account database before a migration.** The deploy takes none, and nothing else copies that database.
- **Memory and processor limits** for the two services. The tile pool has a memory limit of its own, set where the services are defined.
- **How long the registry keeps an old image.** Going back by digest depends on it.
- **Production.** It does not exist yet.
- **Not seen in a run:** DP-01 to DP-04, DP-13, DP-15, DP-16, DP-20, DP-22 and DP-43, which are the publishing and deploy workflows' own work, and the `404` of DP-30, because a stand-in took the web client's place. These were read from the source. DP-48, DP-49, DP-55 to DP-58, DP-60, DP-62, DP-63 and the failures of DP-53 and DP-54 were seen only in the deploy's own tests.
