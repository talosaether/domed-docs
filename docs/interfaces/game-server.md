---
status: draft
sources:
  - repo: talosaether/domed
    path: packages/server/src
    commit: 95092142
  - repo: talosaether/domed
    path: packages/contracts/src/models.ts
    commit: 95092142
---

# Game server

Status: `draft`

The game server holds one shard of the world. A client sends it commands and reads the world back over HTTP. Requirement prefix: `GS`.

```mermaid
flowchart LR
  c([Client]) -- "POST /commands" --> s[Game server]
  s -- "ack with a cursor" --> c
  c -- "GET /shards/{id}/world, polled" --> s
  s --> l[(Event log)]
```

!!! note "What this draft rests on"
    This page was written from the server's source. The routes, status codes and examples were checked against a server started from that source on a local machine, except where [Not specified](#not-specified) says otherwise. Values in the examples are shortened or replaced.

## Words used here

| Word | Meaning |
| --- | --- |
| Shard | One region of the world with its own order of events. A server runs exactly one, its **own shard** |
| Cursor | The sequence number of an event in the shard's log. It starts at 1 and has no gaps. 0 means no events |
| Simulation step | One advance of the moving world. Steps are counted by `simSeq`, which starts again when the server restarts |
| Epoch | A number that is constant for one run of the server and differs on every restart |
| Actor | The player a command acts as |

## Routes

| Route | Purpose |
| --- | --- |
| `POST /commands` | Ask for a change to the world |
| `GET /shards/{shardId}/world` | The world now |
| `GET /shards/{shardId}/events` | The shard's event log, in pages |
| `GET /shards/{shardId}/deaths` | Which drones died and appeared, step by step, in pages |
| `GET /shards/{shardId}/pools` | The shard's resource pools |
| `GET /shards/{shardId}/state-hash` | A fingerprint of the shard's state |
| `GET /config` | The balance settings the server plays by |
| `GET /health` | Whether the server answers |

The server also has `/metrics`, `/metrics.prom` and `/feedback`. They serve whoever runs the server, and are not part of this interface.

The paths here are the server's own. In an environment where a proxy takes a prefix such as `/api` off first, a client adds it: `/api/commands`. See [Gate proxy](gate-proxy.md#routes).

## Every answer

| Id | Requirement |
| --- | --- |
| GS-01 | Every answer from the routes above must carry `content-type: application/json`. |
| GS-02 | Every answer must carry `access-control-allow-origin: *`, `access-control-allow-methods: GET,POST,OPTIONS` and `access-control-allow-headers: content-type, x-dev-player, authorization`. |
| GS-03 | `OPTIONS` on any path must answer `204`. |
| GS-04 | A path that is not a route must answer `404` with `{"error":"not found"}`. A route asked for with the wrong method must get the same `404`, not a `405`. This includes `HEAD`. |
| GS-05 | With compression on, a body of 256 characters or more must be sent with `content-encoding: gzip` and `vary: accept-encoding` to a client whose `accept-encoding` contains `gzip`. |
| GS-56 | On every route that names a shard, a shard id with broken percent-encoding must answer `400` with `{"error":"invalid shard id"}`. |
| GS-06 | A read must not need a credential. Only `POST /commands` checks who is calling. |

A client that must not get gzip leaves the word out of `accept-encoding`. The server does not read weights, so `gzip;q=0` still gets gzip.

GS-06 is about the server alone. Where the server stands behind the [gate proxy](gate-proxy.md), the proxy decides which reads need a token.

## Who is calling

The server checks `POST /commands` in one of three modes, chosen by its [settings](#settings).

| Mode | Credential | The actor is |
| --- | --- | --- |
| Account | `Authorization: Bearer <token>`, a token from the [account service](account.md) | The token's `sub` |
| Shared secret | `Authorization: Bearer <token>`, signed HS256 with the shared secret | The token's `sub` |
| Development | `x-dev-player: <player id>` | The header's value, unchecked |

!!! danger "Development mode checks nothing"
    With no authentication setting the server believes whatever player id it is sent. Use that mode on your own machine only.

| Id | Requirement |
| --- | --- |
| GS-07 | A command whose credential is missing or fails, other than as in GS-53, must answer `401` with `{"error":"unauthorized","reason":"<text>"}`, and nothing may change. |
| GS-08 | The credential must be checked before the body is read. A request with a bad credential and a body over the limit must answer `401`, not `413`. |
| GS-09 | A command must act as the verified actor, whatever its `actorId` says. |
| GS-10 | In development mode, an `actorId` that differs from the verified actor must answer `403` with `{"error":"actor mismatch","verified":"...","payload":"..."}`. In the other modes the command must go on as the verified actor. |
| GS-11 | A token whose `exp` is now or in the past must fail with the reason `token expired`. There is no leeway. |
| GS-53 | In account mode, while the server has never loaded a key set, a command with a well-formed account token must answer `503` with `{"error":"unavailable","reason":"key set unavailable"}`, and nothing may change. A command with no token, a malformed one or one of another kind must still answer `401`. |
| GS-54 | In account mode, when a token arrives and the held key set is 5 minutes old or older, the server must fetch it again. A failed fetch, or a key set with no usable key, must leave the held keys in use. |

In account mode the token is checked as in the [Handshake contract](handshake.md#the-check).

- A client that meets the `503` of GS-53 tries again with the token it has, and does not sign in again. The answer carries no `Retry-After`.
- The server starts at most one fetch of the key set in 30 seconds. Neither that nor the 5 minutes of GS-54 is a setting.
- A withdrawn key can go on working here for 5 minutes, and for longer while the key set cannot be fetched. After a failed fetch, requests are answered from the held keys until a fetch succeeds.

## Sending a command

`POST /commands` takes one JSON object. Every command has these fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `type` | string | Which command. See the next table |
| `commandId` | string, not empty | The client's own id for this command. Make a new one for each command |
| `actorId` | string, not empty | The player. See GS-09 |
| `shardId` | string, not empty | Required, and not trusted: the server decides the shard |

| `type` | Other fields | Asks for |
| --- | --- | --- |
| `claim_tower` | `geo`, `photo` | A tower at a place nobody owns |
| `send_drones` | `fromTowerId`, `toTowerId`, `count` ≥ 1 | Drones to fly from one tower to another |
| `deploy_patrol` | `fromTowerId`, `count` ≥ 1 | Drones to join the tower's patrol |
| `set_patrol_target` | `towerId`, `target` from 0 to 1,000,000 | The patrol size the tower keeps up |
| `set_patrol_stance` | `towerId`, `stance`: `gas` or `perimeter` | How the patrol flies |
| `set_rally` | `towerId`, `geo` or `null` | Where the tower sends what it makes. `null` keeps it at home |
| `set_expression` | `towerId`, `expressionId` | The sign the tower shows |
| `upgrade_tower` | `towerId` | The next level, paid for in drones |

`geo` is `{"lat", "lng"}` in degrees, `lat` from −90 to 90 and `lng` from −180 to 180. `count` and `target` are whole numbers. `photo` is:

| Field | Type | |
| --- | --- | --- |
| `geo` | as above | Required |
| `capturedAt` | ISO 8601 time in UTC, ending in `Z` | Required |
| `headingDegrees` | number from 0 up to, not including, 360 | Optional |
| `accuracyMeters` | number, 0 or more | Optional |
| `simulatedAttestation` | string | Optional |

| Status | When | Body |
| --- | --- | --- |
| `200` | The command was judged, accepted or not | The ack |
| `400` | The body is not JSON | `{"error":"invalid json"}` |
| `400` | The JSON is not a valid command, or the body is empty | `{"error":"invalid command","issues":[...]}` |
| `401` | See GS-07 | |
| `403` | See GS-10 | |
| `413` | The body is over 32,768 bytes | `{"error":"payload too large","maxBytes":32768}` |
| `503` | See GS-53 | |

| Id | Requirement |
| --- | --- |
| GS-12 | A valid command must answer `200` whether the game accepts it or refuses it. A client must read `accepted`, not the status. |
| GS-13 | A body with a missing field, a field of the wrong type or an unknown `type` must answer `400`, and nothing may change. |
| GS-55 | A body that is not JSON must answer `400` with `{"error":"invalid json"}`, and nothing may change. |
| GS-14 | A body over 32,768 bytes must answer `413` with `connection: close`, with or without a `content-length`. |

### The ack

| Field | Type | Present |
| --- | --- | --- |
| `commandId` | string | Always. The id that was sent |
| `accepted` | boolean | Always |
| `cursor` | number | When accepted |
| `sequencedAt` | ISO 8601 time | When this request added events to the log |
| `foldHorizonMs` | number | With `sequencedAt`, once the server has measured it. How long recent commands took to show in the world, in ms: 95 in 100 took no longer |
| `reason` | string | When refused |

```sh
curl -s -X POST http://localhost:8787/commands \
  -H 'x-dev-player: p-alice' -H 'content-type: application/json' \
  -d '{"type":"set_patrol_stance","commandId":"c2","actorId":"p-alice","shardId":"region-1","towerId":"t-north","stance":"perimeter"}'
```

```json
{"commandId":"c2","accepted":true,"cursor":12,"sequencedAt":"2026-12-29T23:04:33.077Z"}
```

The same command for a tower that does not exist:

```json
{"commandId":"c3","accepted":false,"reason":"unknown tower"}
```

| Id | Requirement |
| --- | --- |
| GS-15 | An accepted command's `cursor` must be a point in the event log at which its effect holds. A world whose `cursor` is that or higher must include the effect. |
| GS-16 | A command sent again with a `commandId` that already added events must answer `accepted: true` with the first ack's `cursor`, without `sequencedAt`, and must change nothing. |
| GS-17 | GS-16 must hold when the two arrive at the same time. |
| GS-18 | An order that is already satisfied, such as a stance the tower already has, must answer `accepted: true` with the current cursor and no `sequencedAt`, and must add no event. |
| GS-19 | A refused command must add no event. Sent again with the same `commandId`, it must be judged afresh. |

GS-16 makes a retry safe: after a lost answer, send the same command with the same id. The server compares the id and not the content, so a different command under a used id is not carried out.

### Why a command is refused

| Command | Reasons |
| --- | --- |
| `claim_tower` | `already_claimed`, `owned_by_other_player` |
| `send_drones` | `unknown source tower`, `unknown target tower`, `target is the source`, `source tower not owned by actor`, `only <n> drones available`, `transfer id already in flight` |
| `deploy_patrol` | `unknown source tower`, `source tower not owned by actor`, `only <n> drones available`, `screen at capacity (<n>)` |
| `set_patrol_target`, `set_patrol_stance`, `set_rally` | `unknown tower`, `tower not owned by actor` |
| `set_expression` | `unknown tower`, `owned_by_other_player`, `unknown_expression` |
| `upgrade_tower` | `unknown tower`, `not_owner`, `top_tier`, `insufficient_drones` |

A tower always keeps one drone to run it, so `<n>` available is one less than the tower holds. What each command costs, and what follows from it, is in the [Rules of the game](rules.md).

## Reading the world

`GET /shards/{shardId}/world` answers with the world now. A client polls it.

| Parameter | Meaning |
| --- | --- |
| `vx0`, `vy0`, `vx1`, `vy1` | The client's view: two corners in world meters |
| `mpp` | Meters per pixel at the client's zoom |
| `cid` | An id the client chooses for itself and keeps, so its polls do not disturb another client's. Only the first 64 characters count |
| `sinceSim` | The `stamp.simSeq` of the last world this client applied. Asks for the deaths since |
| `full=1` | Every drone, for inspection. It has an effect only without a view |
| `plv=2`, `plt=1`, `pe` | See [Smaller polls](#smaller-polls) |

| Id | Requirement |
| --- | --- |
| GS-20 | A view must count only when all five of its values are finite numbers, `vx1` is over `vx0`, `vy1` is over `vy0`, and `mpp` is over 0. |
| GS-21 | A missing or invalid view must not be an error. The answer must be `200` with a default view of the whole world. |
| GS-22 | An invalid `sinceSim` or `pe` must count as absent and must not be an error. |
| GS-23 | Drones in view must be in `drones`. Drones left out of it must be counted in `aggregate`. |
| GS-24 | With `full=1` and no view, `aggregate` must be `null` and every drone must be in `drones`. |
| GS-25 | Every tower in the shard must be in `towers`, in view or not. |
| GS-26 | A shard that is not the server's own must answer `200` with the asked `shardId`, `cursor` 0, empty lists and no `stamp`. |
| GS-27 | All parts of one answer must describe the same moment, which its `stamp` names. |

### The world document

| Field | Type | Meaning |
| --- | --- | --- |
| `shardId` | string | The shard that was asked for |
| `cursor` | number | The last event this world includes |
| `generatedAt` | ISO 8601 time | When it was made |
| `towers` | list | See [Tower](#tower) |
| `transfers` | list | Drones on their way between towers. See [Transfer](#transfer) |
| `drones` | list | Single drones. See [Drone](#drone) |
| `flashes` | list | Recent kills in view: `x`, `y`, `atMs`, the `owners` and the drone `ids` |
| `aggregate` | object or `null` | Drones not listed, counted by map cell. See [Aggregate](#aggregate) |
| `stamp` | object | See the next table |
| `statesFights` | boolean | `true` on the server's own shard: the server decides combat, and a client does not work it out |
| `deaths` | list | With `sinceSim` only. See [Deaths](#reading-deaths) |
| `deathsSince` | number | With `sinceSim` only. `deaths` is complete for the steps after this one |
| `patrolKeep` | list | See [Smaller polls](#smaller-polls) |

| `stamp` field | Meaning |
| --- | --- |
| `epoch` | The server run this world came from |
| `cursor` | As the document's `cursor` |
| `durableCursor` | The last event safe in the origin archive. Equal to `cursor` when the server has no archive |
| `simSeq` | The simulation step this world shows |
| `generatedAt` | When it was made |

| Id | Requirement |
| --- | --- |
| GS-28 | `deaths` and `deathsSince` must be present when `sinceSim` was valid, and absent otherwise. |
| GS-29 | `deathsSince` must equal the client's `sinceSim` when no record is missing, and be greater when the client has fallen too far behind. |

A client starts over from the world it was just given, and drops what it knew of single drones, when `epoch` changes, when `simSeq` goes back, or when `deathsSince` is greater than the `sinceSim` it sent.

All positions `x`, `y` and `xy` are in meters on a flat plane shared by the whole shard. The plane's zero point is `origin` in [`/config`](#other-reads).

#### Tower

| Field | Type | Meaning |
| --- | --- | --- |
| `towerId` | string | The tower |
| `ownerId` | string or `null` | Who owns it |
| `founderId` | string or `null` | Who founded it, while nobody owns it yet |
| `geo`, `xy` | | Where it is, in degrees and in meters |
| `level` | 0 to 3 | Its level |
| `droneCount` | number | Drones inside, not counting the patrol |
| `patrolCount` | number | Drones in its patrol |
| `patrolTarget` | number | The patrol size it keeps up |
| `patrolStance` | `gas` or `perimeter` | How the patrol flies |
| `patrolOrdered` | boolean | Whether the owner has set the target. Absent: no |
| `patrolGen` | number | Goes up each time the patrol starts again from nothing |
| `rally` | `geo` or `null` | Where it sends what it makes |
| `standingExpressionId` | string | The sign it shows. Absent: none |
| `cursor` | number | The last event that changed this tower |
| `patrolLive` | see [Smaller polls](#smaller-polls) | Which patrol places are filled. Absent: places 0 up to `patrolCount`, unless `patrolKeep` names the tower |
| `patrolAlerted`, `patrolRecalled` | number | Patrol drones that have seen a threat, and ones called back and still flying. Absent: not stated |
| `coarse` | boolean | `true` when its patrol is in `aggregate` and not in `drones` |
| `coveredSlots`, `descriptor` | | How to work out where its calm patrol drones are. See [Not specified](#not-specified) |

#### Transfer

| Field | Type | Meaning |
| --- | --- | --- |
| `transferId` | string | `tr-` and the `commandId`, for drones a `send_drones` command sent |
| `fromTowerId`, `toTowerId` | string | From where, to where |
| `ownerId` | string | Whose drones |
| `count` | number | How many set out |
| `remaining` | number | How many are left |
| `departedAt`, `arrivesAt` | ISO 8601 time | When the first one leaves, and when it arrives |
| `deadSlots` | list of `[start, end)` | Places in the line whose drones were killed. Absent: none known |
| `streamRatePerSecond` | number or `null` | Drones leaving each second. `null`: `droneStreamRatePerSecond` from `/config` |

#### Drone

| Field | Type | Meaning |
| --- | --- | --- |
| `kind` | `stream` or `patrol` | On its way between towers, or in a patrol |
| `id` | string | The drone, for as long as it lives |
| `ownerId` | string | Whose it is |
| `x`, `y` | number | Where it is |
| `transferId`, `slot` | | For `stream`: its transfer and its place in line |
| `towerId`, `slot` | | For `patrol`: its tower and its place |
| `alert` | object | The threat it has seen. Absent: calm |

| Id | Requirement |
| --- | --- |
| GS-30 | A `stream` drone must always carry `x`, `y`, `transferId` and `slot`. A `patrol` drone may carry only `kind`, `id` and `ownerId`: its place is then covered by its tower's `coveredSlots`. |

#### Aggregate

`grid` gives `originX`, `originY` and `cellSizeMeters`. Each entry in `cells` gives:

| Field | Meaning |
| --- | --- |
| `gx`, `gy` | The cell's column and row, counted from the grid's origin |
| `count` | Drones in the cell |
| `dominantOwnerId`, `dominantFrac` | Who has the most of them, and what share, from 0 to 1 |
| `activity` | How many are answering a threat |
| `alerted` | How many have seen a threat and are not answering it |

### Smaller polls

A client that can read them asks for two savings.

| Parameter | The client is saying |
| --- | --- |
| `plv=2` | I read the second form of `patrolLive` |
| `plt=1` | I kept the last `patrolLive` of each tower, and I read `patrolKeep` |
| `pe=<epoch>` | The `sinceSim` I sent belongs to this epoch |

`patrolLive` lists filled patrol places. Each has an ordinal, which makes the drone's id: `<towerId>#<patrolGen>#<ordinal>`.

| Form | Shape |
| --- | --- |
| First | A list of `[slot, ordinal, length]`: `length` places in a row from `slot`, with ordinals in a row from `ordinal` |
| Second | `{"s", "xs", "xo"}`. `s` is a list of `[slot, length]` runs of filled places. A place's ordinal equals its slot, except for the places in `xs`, whose ordinals are in `xo`. In both lists the first number is absolute and each later one is the difference from the one before |

The same patrol in both forms, slots 0, 1 and 3 filled, with ordinal 7 in slot 3:

```json
[[0, 0, 2], [3, 7, 1]]
```

```json
{"s": [[0, 2], [3, 1]], "xs": [3], "xo": [7]}
```

| Id | Requirement |
| --- | --- |
| GS-31 | The second form must be sent only to a request with `plv=2`. A client must accept the first form even then, because the server may turn the second off. |
| GS-32 | `patrolLive` may be left off a tower because it has not changed only when the request has `plv=2`, `plt=1`, a valid `sinceSim` no later than the served `simSeq`, and a `pe` equal to the server's epoch, and only when no death record is missing. |
| GS-33 | Each tower left off under GS-32 must be named in `patrolKeep`, by its position in `towers`, in rising order. When there are none, `patrolKeep` must be absent. |

## Reading events

`GET /shards/{shardId}/events` gives the shard's log in order.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `since` | `0` | Give events after this cursor |
| `limit` | the server's cap | The most events to give |

```json
{"events": [{"type": "tower_claimed", "seq": 1, "ts": "2026-05-29T15:47:00.000Z", "towerId": "t-north"}], "nextSeq": 1, "hasMore": true}
```

Every event has `type`, `seq`, `ts`, `hash` and `prevHash`. One that came from a command has `causedBy`, the `commandId`. The other fields depend on the type. See [Event formats](events.md).

| Id | Requirement |
| --- | --- |
| GS-34 | `events` must hold the events with `seq` over `since`, in rising order with none missing. |
| GS-35 | `nextSeq` must be the last event's `seq`, or `since` when there are none. |
| GS-36 | `hasMore` must be `true` exactly when the page is full. The next page may then be empty. |
| GS-37 | A `limit` that is not a whole number over 0, or that is over the cap, must count as the cap. |
| GS-38 | A `since` that is not a whole number, 0 or more, must answer `400` with `{"error":"since must be a non-negative integer"}`. |
| GS-39 | When events after `since` have been deleted, the answer must be `200` with `{"resync":true,"floor":<seq>}` and no `events`. `floor` is the last deleted event. |
| GS-40 | A shard that is not the server's own must answer an empty page. |

The server deletes old events once a snapshot covers them, so GS-39 is normal for a client that was away. It reads `/world`, takes that `cursor` as its new `since`, and goes on from there. It does not read forward from `floor`.

## Reading deaths

`GET /shards/{shardId}/deaths` says which drones died and which appeared, step by step. The event log says how many died, and only this says which.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `sinceSim` | `0` | Give steps after this one |
| `limit` | 1000 | The most steps to give, up to 1000 |

```json
{"deaths": [{"simSeq": 11, "died": [], "minted": [{"id": "t-north#0#0"}], "flashes": []}], "nextSimSeq": 52, "hasMore": false}
```

`died` and `minted` list drones by `id`. `minted` holds only drones that fill a place a kill left. The rest show in the tower's own numbers.

| Id | Requirement |
| --- | --- |
| GS-41 | `deaths` must hold one record for each step after `sinceSim` that has news, in rising order. A step with no news has no record. |
| GS-42 | With `hasMore` `true`, `nextSimSeq` must be the last record's `simSeq`. With `false`, it must be the step the server has reached. |
| GS-43 | When records after `sinceSim` have been dropped, the answer must be `200` with `{"resync":true,"floor":<simSeq>}`. |
| GS-44 | A `sinceSim` that is not a whole number, 0 or more, must answer `400` with `{"error":"sinceSim must be a non-negative integer"}`. |
| GS-45 | A shard that is not the server's own must answer an empty page, with `nextSimSeq` equal to `sinceSim`. |
| GS-46 | The same records in `/world` must have `minted` empty. Only this route gives them. |

After a resync a client reads `/world` and goes on from that `stamp.simSeq`. This route does not give the epoch, so a client takes that from `/world` too.

## Other reads

| Id | Route | Requirement |
| --- | --- | --- |
| GS-47 | `GET /health` | Must answer `200` with exactly `{"ok":true}`, and the server's clock in ms since the epoch in the header `x-server-ms`. |
| GS-48 | `GET /config` | Must answer `200` with the balance settings in force, including `shardId`, `origin`, `droneSpeedMetersPerSecond`, `droneStreamRatePerSecond`, `tickIntervalSeconds` and `towerLevels`. |
| GS-49 | `GET /shards/{shardId}/pools` | Must answer `200` with a list of `{"resourcePoolId", "geo", "xy", "radiusMeters"}`, and an empty list for a shard that is not the server's own. |
| GS-50 | `GET /shards/{shardId}/state-hash` | Must answer `200` with `{"shardId", "cursor", "hash"}`. Two servers with the same state must give the same `hash`. |
| GS-51 | `GET /shards/{shardId}/state-hash?replay=1` | Must build the state again from the log and add `replayCursor`, `replayHash` and `ok`, which is `true` when both agree. It must answer `409` when the log no longer reaches back far enough, and `413` with `span` and `maxSpan` when there is too much to replay. |

## Settings

These are the settings a client can notice. The server reads them from the environment.

| Setting | Default | Meaning |
| --- | --- | --- |
| `PORT` | `8787` | The port |
| `SPIKE_ACCOUNT_ISSUER`, `SPIKE_ACCOUNT_JWKS_URL`, `SPIKE_ACCOUNT_AUDIENCE` | none | All three together choose account mode |
| `SPIKE_AUTH_SECRET` | none | Chooses shared secret mode |
| `SPIKE_CONFIG_PATH` | none | The file with the balance settings. None: the values built into the source. See [Rules of the game](rules.md#the-settings) |
| `SPIKE_COMPRESS` | on | `0` turns gzip off |
| `EVENTS_MAX_BATCH` | `1000` | The cap on one page of events |
| `SPIKE_REPLAY_MAX_SPAN` | `20000` | The most events `state-hash?replay=1` replays |

| Id | Requirement |
| --- | --- |
| GS-52 | With one or two of the three account settings, or with all three and the shared secret, the server must refuse to start. |

## Not specified

- **Drones covered by a descriptor.** A calm patrol drone with no `x` and `y` is placed by a formula from its tower's `descriptor`. The formula is not on this site. A client without it gets no position for these drones, even with `full=1`.
- **How long a `commandId` is remembered.** The source states no limit.
- **How long events and deaths are kept.** Both have limits the running server can change or that may change with the code. Handle a resync at any time.
- **How often to poll.** The server sets no rate and no limit on callers.
- **The photo.** The server accepts any well-formed `photo`. What a real check will refuse is not decided in the source.
- **Not checked against a running server:** the `409` answer of GS-51, which was read from the source, and account mode with a good token, which rests on the source's own tests.
- **The settings' names** carry the game repository's working prefix, `SPIKE_`.
