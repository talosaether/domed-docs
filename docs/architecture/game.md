---
status: draft
sources:
  - repo: talosaether/domed
    path: README.md
    commit: b0a3b620
  - repo: talosaether/domed
    path: docs/architecture.md
    commit: b0a3b620
---

# The game

Status: `draft`

!!! warning "Draft"
    This page gives the game's shape from above. It has not been checked line by line against the game repository, and the game's own interfaces are not yet specified on this site.

Domed is a tower defense game laid over a map of the real world. Towers produce drones over time and players route them across the map. The game is local-first: a client changes its own state at once, and an authoritative sequencer puts every player's changes in one order.

## The flow of a change

```mermaid
flowchart TB
  client[Client: local state and an outbox of commands]
  seq[Sequencer: one order per shard, duplicates dropped, changes fanned out]
  hot[(Hot event log)]
  origin[(Origin archive)]

  client -- commands --> seq
  seq -- ordered events --> client
  seq --> hot
  hot -- batches, safe to repeat --> origin
```

| Stage | What it guarantees |
| --- | --- |
| Client | A player's action shows at once, before the network answers |
| Sequencer | Within one shard, every command gets one place in one order, and a repeated command is applied once |
| Hot event log | What the sequencer accepted survives a restart |
| Origin archive | The long-term record. Batches arrive by a key of shard and sequence number, so a repeated batch changes nothing |

**Consistency.** Ordering is strong inside a shard. Across shards, and between the sequencer and the origin, it is eventual.

## What the repository holds

| Part | What it is |
| --- | --- |
| Web client | The page a player opens: the map, the towers, the drones |
| Server | The sequencer and its HTTP interface |
| Game rules | What a command means and what it changes |
| Simulation | How drones move and what happens over time |
| Contracts | The types and ports the other parts share |
| Tile pool | Map tiles on demand. See [Tile pool](../interfaces/tile-pool.md) |

## How the game meets accounts

The game does not sign anyone in. In an armed environment every request passes the gate proxy first, and the game learns who is calling from the verified token. See [An environment](environment.md) and the [Handshake contract](../interfaces/handshake.md).

## Not yet on this site

- The server's HTTP interface: commands, reads, health.
- The command and event formats.
- The rules of the game as a specification.

Until then, the game repository's own `docs/` directory is the source.
