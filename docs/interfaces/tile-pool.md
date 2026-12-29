---
status: stub
sources:
  - repo: talosaether/domed
    path: packages/tiles
    commit: b0a3b620
---

# Tile pool

Status: `stub`

!!! warning "Stub"
    The tile pool is being built. This page records what is settled about its design. It is not yet a specification, and nothing here should be tested against until the page is marked `draft`.

The tile pool serves the map tiles under the game's viewport. It fetches a tile from an upstream archive the first time anyone asks for it and keeps it for everyone after. Requirement prefix, reserved: `TP`.

## What is settled

| Decision | Value |
| --- | --- |
| How tiles are keyed | By tile address: zoom, column, row. Not by place or by player |
| Sharing | One pool for everyone. A tile one player fetched is served to the next |
| Access | Open. Tiles are not behind the gate |
| Freshness | A tile is refreshed after 30 days |
| Size | The pool has a ceiling, 1 GB to begin with. When full, the tile asked for longest ago is dropped |
| Where it ships | Inside the game's repository, as one of its packages |
| Upstream | A hosted tile archive, read by byte range. The pool names itself `domed-tile-pool` to the upstream |

## Routes

| Route | Purpose |
| --- | --- |
| `GET /tiles/{z}/{x}/{y}.mvt` | One vector tile |
| `GET /tiles/live` | Liveness |
| `GET /tiles/health` | Health, including whether the upstream can be reached |

## To be specified

- Status codes and bodies for a miss, a tile outside the archive, and an upstream that is down.
- Caching headers.
- The settings and their defaults.
- Limits on callers.

Until then, the scenario files beside the package's tests in the game repository are the source.
