---
status: draft
sources:
  - repo: talosaether/domed
    path: packages/tiles
    commit: 320dd5a0
---

# Tile pool

Status: `draft`

The tile pool serves the map tiles under the game's viewport. It fetches a tile from an upstream archive the first time anyone asks for it and keeps it for everyone after. Requirement prefix: `TP`.

```mermaid
flowchart LR
  c([Client]) -- "GET /tiles/z/x/y.mvt" --> s[Tile pool service]
  s -- "held" --> p[(Pool on disk)]
  s -. "on a miss, by byte range" .-> a[(Upstream archive)]
```

!!! note "What this draft rests on"
    This page was written from the package's source and the scenario files beside its tests. The package's own tests passed at the commit named above. The health body of a service that has just started, the `503` body for an unreachable upstream, and the refusal of a bad setting were seen on a running service. Tile answers were not. The package is still being built, so the settings and limits here can change. See [Not specified](#not-specified).

## What is settled

| Decision | Value |
| --- | --- |
| How tiles are keyed | By tile address: zoom, column, row. Not by place or by player |
| Sharing | One pool for everyone. A tile one player fetched is served to the next |
| Access | Open. Tiles are not behind the gate |
| Freshness | A tile is refreshed after 30 days |
| Size | The pool has a ceiling, 1 GB to begin with. When full, the tile asked for longest ago is dropped |
| Where it ships | Inside the game's repository, as one of its packages |
| Upstream | One hosted tile archive in the PMTiles format, holding gzip vector tiles, read by byte range. The pool names itself `domed-tile-pool` to the upstream |

## Words used here

| Word | Meaning |
| --- | --- |
| Address | A tile's zoom, column and row: `z`, `x`, `y` |
| Held | The pool has an entry for the address: a tile, or an absence |
| Absence | A record that the archive covers the address's zoom and has no tile there |
| Cold | Not held. The upstream must be read to answer |
| Stale | Held, and fetched 30 days ago or more |
| Walk | The upstream reads that answer one address: the archive's header, its directories, then the tile |
| Turn | Leave to have one request open at the upstream. See [Turns at the upstream](#turns-at-the-upstream) |

## Routes

| Route | Purpose |
| --- | --- |
| `GET /tiles/{z}/{x}/{y}.mvt` | One vector tile |
| `GET /tiles/live` | Liveness: the process answers |
| `GET /tiles/health` | Health: whether the upstream and the pool work |

## How a request is judged

A request is judged by its path, then its method, then its address.

| Id | Requirement |
| --- | --- |
| TP-01 | A path that is not one of the three routes must answer `404`, whatever the method. `/tiles/1/0/0`, `/tiles/1/0/0.png` and `/tiles/1/0/0.mvt/` are not routes. |
| TP-02 | A route asked for with any method other than `GET` must answer `405` with the header `allow: GET`. This includes `HEAD`. |
| TP-03 | A query string must change nothing. `/tiles/1/0/0.mvt?v=2` must get the answer `/tiles/1/0/0.mvt` gets, and must cause no upstream request if the tile is held. |
| TP-04 | Every answer must carry `cache-control: no-store`, except a `200` from the tile route. |
| TP-05 | A `404`, a `405` and a `400` must cause no upstream request and must add nothing to the pool. |

## The tile address

| Part | Must be |
| --- | --- |
| `z` | A whole number from 0 to the deepest zoom, which is the `SPIKE_TILES_MAX_ZOOM` setting |
| `x` | A whole number from 0 to one less than 2 to the power `z` |
| `y` | A whole number from 0 to one less than 2 to the power `z` |

| Id | Requirement |
| --- | --- |
| TP-06 | Each part must be written in digits only. A sign, a fraction, an exponent or a leading zero must be refused: `-1`, `+1`, `1.0`, `01`. |
| TP-07 | A bad address must answer `400` with content type `application/json` and the body `{"wrong":"<part>","expected":"a whole number from 0 to <max>"}`. `wrong` must name the first bad part in the order `z`, `x`, `y`. |
| TP-08 | The `400` body must not repeat what the client sent. |

```json
{"wrong":"x","expected":"a whole number from 0 to 3"}
```

That is the body for `GET /tiles/2/4/0.mvt`.

## Tile answers

| Status | When | Body |
| --- | --- | --- |
| `200` | The archive holds the tile | The tile |
| `204` | The archive has no tile at the address | None |
| `400` | The address is bad | JSON, see [TP-07](#the-tile-address) |
| `503` | The tile could not be had | JSON, see [TP-14](#tile-answers) |
| `500` | Something unexpected failed | None |

| Id | Requirement |
| --- | --- |
| TP-09 | A `200` must carry `content-type: application/x-protobuf`, `cache-control: public, max-age=86400` and `vary: accept-encoding`. |
| TP-10 | For a client that accepts gzip, a `200` must carry `content-encoding: gzip`, and its body must be byte for byte what the archive stores for the address. |
| TP-11 | A client accepts gzip when its `accept-encoding` names `gzip` or `x-gzip`, or `*` when it names neither, with a weight above zero. A client that sends no `accept-encoding` does not accept gzip. |
| TP-12 | For a client that does not accept gzip, a `200` must carry no `content-encoding`, and its body must be the stored bytes with the gzip opened. |
| TP-13 | An address the archive does not hold must answer `204` with no body. This covers an address at a zoom the archive holds and one at a zoom it does not. |
| TP-14 | A tile that could not be had must answer `503` with content type `application/json` and the body `{"reason":"<reason>","upstream":"<host>:<port>"}`. When the reason is `pool` the body must be `{"reason":"pool"}` with no `upstream`. |
| TP-15 | `upstream` must be the archive's host and port only, with port 443 or 80 filled in when the address names none. No answer may hold the archive's path or its query. |
| TP-16 | A held tile that will not open for a client that does not accept gzip must answer `503` with the reason `archive`. The same tile must still answer `200` to a client that accepts gzip. |
| TP-17 | An error nothing else caught must answer `500` with an empty body, and the service must go on answering. |

The reasons:

| Reason | Meaning |
| --- | --- |
| `upstream` | An upstream read failed: no connection, a failing status, a redirect, an answer without a byte range, or an answer of the wrong length |
| `deadline` | The upstream did not answer within the deadline, or the time ran out while waiting for a [turn](#turns-at-the-upstream) |
| `archive` | The archive cannot be served, or one tile in it cannot: it is not PMTiles with gzip vector tiles, an answer has no strong ETag, something is over a [limit](#limits), or a tile does not open as gzip |
| `pool` | The pool could not be read or written |

```json
{"reason":"deadline","upstream":"example.test:443"}
```

## What is fetched and what is kept

| Id | Requirement |
| --- | --- |
| TP-18 | An ask for a held tile that is not stale must cause no upstream request. |
| TP-19 | Asks that arrive together for one cold address must share one walk. |
| TP-20 | A failure must never be kept. The next ask for the address must read the upstream again. |
| TP-21 | An absence must be kept and must answer `204` afterwards without an upstream request. |
| TP-22 | An absence must answer only for the archive that gave it. If the archive's address has changed, the address must be asked for again. Two archive addresses are the same when they match up to the query and the fragment. |
| TP-23 | A held tile must be served whichever archive gave it, and while the upstream is down. |
| TP-24 | A client that hangs up must not cancel the fetch it started. The tile must still be kept. |
| TP-25 | The pool must outlive the process. A tile kept before the process was killed must be served by the next process over the same pool, with the upstream down. |
| TP-26 | Bytes that do not open as gzip must never be kept. |

## Freshness

An entry is fresh for 30 days, 2,592,000,000 ms, counted from when it was fetched and not from when it was last asked for. This is not a setting.

| Id | Requirement |
| --- | --- |
| TP-27 | A stale entry must be answered at once from the pool. The answer must not wait on the upstream. |
| TP-28 | An ask for a stale entry must start one refresh behind the answer, unless TP-66 forbids it. Asks that arrive together for one stale entry must share one refresh. |
| TP-29 | A refresh that brings new bytes must replace the tile. The next ask must answer the new bytes with no upstream request. |
| TP-30 | A refresh that fails must change nothing. The entry stays stale, and the next ask must answer it and start a refresh again, within TP-66. |
| TP-31 | A refresh that finds the archive no longer holds a held tile must keep the tile, and the entry must be fresh again. |
| TP-32 | A stale absence must answer `204`, and its refresh must replace it with the tile if the archive now holds one. |
| TP-66 | No more than two refreshes may exist at once, counting ones that wait for a turn. A stale entry asked for while two exist must be answered from the pool, get no refresh and stay stale. |
| TP-67 | A refresh that ends, in success or failure, must make room for another. The next ask for an entry that is still stale must then start its refresh. |

Two is not a setting. Nobody waits on a refresh, so a map full of old tiles must not hold up the asks that have no tile to show.

## The ceiling

| Id | Requirement |
| --- | --- |
| TP-33 | After every write, what the pool holds must be at or under the ceiling, unless it holds only the entry just written. |
| TP-34 | A write that takes the pool over its ceiling must drop the entries asked for longest ago first. Entries asked for at the same time must leave by lowest zoom, then lowest column, then lowest row. |
| TP-35 | The entry just written must be the last to leave. |
| TP-36 | An absence must count toward the ceiling and leave in the same order as a tile. |
| TP-37 | A pool opened with a ceiling smaller than what it holds must be trimmed before the service answers. |

## What the pool sends the upstream

| Id | Requirement |
| --- | --- |
| TP-38 | Every upstream request must carry `User-Agent: domed-tile-pool` and a `Range` header. It must carry no `Referer`, `From`, `Cookie` or `Authorization`. |
| TP-39 | The pool must follow no redirect. A `3xx` answer must fail the ask with the reason `upstream`, and no request may go to the address it names. |
| TP-40 | An upstream answer without a strong ETag must fail the ask with the reason `archive`. A weak ETag, `W/"..."`, is not a strong one. |
| TP-41 | A `200` answer must be taken only when it declares a length no longer than the range asked for. Any other `200` must fail the ask with the reason `upstream`: the host serves no byte ranges. |
| TP-42 | A `206` answer longer than the range asked for, or a tile or directory answer shorter than it, must fail the ask with the reason `upstream`. |
| TP-43 | The deadline must cover the whole walk and not each read. When it passes, the ask must fail with the reason `deadline` and the open request must be dropped. |
| TP-44 | When the archive changes under the pool, shown by a new ETag or by a `416` for a range past the header, the pool must read the archive again from its header and answer from the new archive. A new ETag counts only on an answer that could otherwise be taken: one that fails under TP-39, TP-41 or with any other failing status must fail the ask with the reason `upstream`, whatever its ETag. |
| TP-45 | An archive whose header says its tiles are not gzip vector tiles must fail the ask with the reason `archive`, and no tile may be read from it. |

### Turns at the upstream

The pool holds back how much it asks of the upstream at once. A request that finds no turn free waits in one line.

| Id | Requirement |
| --- | --- |
| TP-63 | The upstream must never have more requests open from the service than `SPIKE_TILES_UPSTREAM_PARALLEL`, whatever they are for. Reads of the header and the directories, and refreshes, take turns too. |
| TP-64 | Turns must go in the order they were asked for. |
| TP-65 | The wait for a turn must count toward the deadline of TP-43. An ask whose time runs out in the line must answer `503` with the reason `deadline`, and the request that was waiting must never be sent. |

### Limits

| What | Limit | Over the limit |
| --- | --- | --- |
| Bytes one upstream request asks for | 4,194,304 | The request is not sent. Reason `archive` |
| Bytes a tile opens to | 8,388,608 | The tile is not kept. Reason `archive` |
| Bytes an archive directory opens to | 2,097,152 | Reason `archive` |

These are not settings.

## Liveness and health

`/tiles/live` says the process answers. `/tiles/health` says whether the upstream and the pool work. A check that restarts the service asks `/tiles/live`, because an upstream that is down is no reason to restart the service.

| Id | Requirement |
| --- | --- |
| TP-46 | `GET /tiles/live` must answer `200` with no body whenever the process is up, whatever the state of the upstream and the pool. |
| TP-47 | `GET /tiles/health` must answer `503` when `upstream.state` or `pool.state` is `down`, and `200` otherwise. Both carry the health body as `application/json`. |
| TP-48 | A health request must cause no upstream request. The states are what the last read and the last pool call said. |
| TP-49 | A service that has read nothing from the upstream must report `upstream.state` as `unknown` and answer `200`. |
| TP-50 | A walk that fails, other than as in TP-51 or TP-68, must set `upstream.state` to `down` with its reason, and the next walk that succeeds must set it to `up`. This includes a walk made for a refresh. |
| TP-51 | A failure that belongs to one tile must leave `upstream.state` alone: a tile over a limit, or one that does not open as gzip. It must still add one to `failures.archive`. |
| TP-52 | An ask answered without an upstream request must leave `upstream.state` and its `at` alone. |
| TP-68 | A walk whose time runs out while it waits for a turn must leave `upstream.state` alone. It must still add one to `failures.deadline` and to `lineDeadlines`. |
| TP-53 | A pool call that fails must set `pool.state` to `down`. It must stay `down` until the same kind of call succeeds: a failed store is cleared by a store that works, not by a read or a health check. |
| TP-54 | When the pool cannot say how much it holds, health must answer `503` with `pool.state` `down` and `held.bytes` `null`. |

The health body:

| Field | Type | Meaning |
| --- | --- | --- |
| `upstream.state` | `unknown`, `up` or `down` | What the last walk said |
| `upstream.reason` | `upstream`, `deadline` or `archive` | Present when the state is `down` |
| `upstream.at` | number | When the state was last seen, in ms since the epoch. Absent before the first walk |
| `pool.state` | `up` or `down` | What the last pool calls said |
| `pool.at` | number | When the state was last seen, in ms since the epoch |
| `held.bytes` | number or `null` | What the pool holds now |
| `held.ceilingBytes` | number | The ceiling, in bytes |
| `counts.asks` | number | Tile requests with a good address |
| `counts.held` | number | Asks answered from the pool, by a tile or an absence |
| `counts.stale` | number | Those of them whose entry was stale |
| `counts.fetches` | number | Walks started. Asks that share one count it once |
| `counts.failures` | object | Failures by reason: `upstream`, `deadline`, `archive`, `pool` |
| `counts.lineDeadlines` | number | Those of `failures.deadline` that waited for a turn on the way. It climbs when the line is long, and stands still when only the upstream is slow |
| `counts.evictions` | number | Entries the ceiling dropped |
| `counts.decodeFailures` | number | Held tiles that would not open for a client that does not accept gzip |
| `startedAt` | number | When the process started, in ms since the epoch |

Every count starts at zero with the process.

```json
{
  "upstream": {"state": "unknown"},
  "pool": {"state": "up", "at": 1798588800000},
  "held": {"bytes": 24576, "ceilingBytes": 1073741824},
  "counts": {
    "asks": 0, "held": 0, "stale": 0, "fetches": 0,
    "failures": {"upstream": 0, "deadline": 0, "archive": 0, "pool": 0},
    "lineDeadlines": 0, "evictions": 0, "decodeFailures": 0
  },
  "startedAt": 1798588800000
}
```

## Settings

The service reads its settings from the environment. A blank value counts as unset.

| Setting | Default | Allowed | Meaning |
| --- | --- | --- | --- |
| `SPIKE_TILES_ARCHIVE_URL` | required | An absolute `http` or `https` address with no user and no password. It may carry a query | The archive |
| `SPIKE_TILES_POOL_PATH` | `.data/tiles.db` | A file path | Where the pool is kept. The directory is made if it is missing |
| `SPIKE_TILES_POOL_CEILING_MB` | `1024` | A whole number from 16 to 1048576 | The ceiling, in MB of 1,048,576 bytes |
| `SPIKE_TILES_PORT` | `8791` | A whole number from 0 to 65535 | The port. At `0` the system picks one |
| `SPIKE_TILES_MAX_ZOOM` | `15` | A whole number from 0 to 26 | The deepest zoom the tile route accepts |
| `SPIKE_TILES_UPSTREAM_DEADLINE_MS` | `10000` | A whole number from 1 to 2147483647 | How long one walk may take, waits for a turn included |
| `SPIKE_TILES_UPSTREAM_PARALLEL` | `8` | A whole number from 1 to 64 | The most requests open at the upstream at once |

| Id | Requirement |
| --- | --- |
| TP-55 | With a setting it cannot use, the service must exit non-zero without listening, and its error must name the setting. |
| TP-56 | The error must never repeat a setting's value. |
| TP-57 | The service must refuse to start when the pool cannot be opened at its path or the port cannot be listened on. |
| TP-58 | The service must start while the upstream is away, and must serve tiles once the upstream answers, without a restart. |

## Starting, stopping and the log

The service listens on every interface.

| Id | Requirement |
| --- | --- |
| TP-59 | Once it listens, the service must print exactly one line that starts `[tiles] listening on port <port>`, naming the port it took. |
| TP-60 | On `SIGTERM` or `SIGINT` the service must print `[tiles] stopping on <signal>`, exit `0`, and print nothing after that line. It must not wait for an upstream read that is still open. |
| TP-61 | A change of `upstream.state` or `pool.state` must print exactly one line: `[tiles] upstream down: <reason>, <detail>`, `[tiles] upstream up`, `[tiles] pool down: <detail>` or `[tiles] pool up`. A state that stays must print nothing. |
| TP-62 | Nothing the service prints may hold the archive's query. The listening line names the archive's address up to its query. |

## Not specified

- **Limits on callers.** The service applies none: no rate limit and no check of who asks.
- **Cross-origin headers.** The service sends no `access-control-*` header. How a page on another origin reaches it is not stated in the source.
- **Conditional requests.** A tile answer carries no `ETag` and no `Last-Modified`.
- **Where it runs.** The public address of the tile pool, and what sits in front of it, are not on this site.
- **The settings' names.** They carry the game repository's working prefix, `SPIKE_`. The source does not say whether that prefix is permanent.
- **What is still being built.** The source's scenario files describe further work on how the pool reads its upstream. Requirements TP-38 to TP-45, TP-63 to TP-68 and the [limits](#limits) are the most likely to change.
- **The wording of each `<detail>`** in a log line. The scenario files beside the package's tests in the game repository are the source.
