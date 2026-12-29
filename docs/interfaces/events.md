---
status: draft
sources:
  - repo: talosaether/domed
    path: packages/contracts/src/events.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/contracts/src/hash.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/game/src/projection.ts
    commit: 78aa7b2a
---

# Event formats

Status: `draft`

Everything that changes the world is an event in its shard's log. This page gives each type's fields and what the event does to the world, so that a client can rebuild the world from the log. Requirement prefix: `EV`.

The [Game server](game-server.md#reading-events) serves the log at `GET /shards/{shardId}/events`. The words *shard*, *cursor* and *actor* are explained there, and so are the fields of a [tower](game-server.md#tower) and a [transfer](game-server.md#transfer).

!!! note "What this draft rests on"
    This page was written from the game's source. A separate replayer was then written from the rules below and run against servers started from that source. It rebuilt the same towers and transfers the server gave, at every point it compared, and its hashes agreed. All the types marked as sent were seen in those runs. What was not seen is under [Not specified](#not-specified).

## Every event

| Field | Type | Meaning |
| --- | --- | --- |
| `type` | string | Which event |
| `seq` | number | Its place in the shard's log. The first is 1 |
| `ts` | time | The server's clock when it was added |
| `causedBy` | string | The `commandId` of the command it came from. Absent when the server made it by itself |
| `prevHash` | string | The `hash` of the event before |
| `hash` | string | See [The hash chain](#the-hash-chain) |

Every time in an event is ISO 8601 in UTC with exactly three decimals, such as `2026-05-29T15:47:00.000Z`. Every count is a whole number. `geo` is `{"lat", "lng"}` in degrees.

| Id | Requirement |
| --- | --- |
| EV-01 | `seq` must rise by exactly 1 from one event to the next in a shard. |
| EV-02 | `ts` must never go back as `seq` rises. Many events may share one `ts`. |
| EV-03 | An event must never change once it is in the log. |
| EV-04 | The events of one command must be added all together or not at all, with nothing between them, and must share one `ts` and one `causedBy`. |

A page of events can end in the middle of such a group. A client that shows the world only between groups waits for a new `ts` or an empty page.

## The types

| About | Types |
| --- | --- |
| Holding towers | [`tower_claimed`](#tower_claimed), [`tower_founded`](#tower_founded), [`tower_possessed`](#tower_possessed), [`tower_occupied`](#tower_occupied), [`tower_captured`](#tower_captured), [`tower_neutralized`](#tower_neutralized), [`tower_tier_changed`](#tower_tier_changed) |
| Making and moving drones | [`production_tick`](#production_tick), [`drones_sent`](#drones_sent), [`drone_transfer_arrived`](#drone_transfer_arrived) |
| Patrols | [`patrol_deployed`](#patrol_deployed), [`patrol_reinforced`](#patrol_reinforced), [`patrol_recalled`](#patrol_recalled), [`patrol_target_set`](#patrol_target_set), [`patrol_stance_set`](#patrol_stance_set) |
| Fighting | [`stream_combat`](#stream_combat), [`patrol_intercepted`](#patrol_intercepted), [`patrol_clash`](#patrol_clash), [`patrol_siege`](#patrol_siege) |
| Owner's wishes | [`rally_set`](#rally_set), [`placement_set`](#placement_set) |
| Reserved, never sent today | [`resource_pool_*`](#reserved-types) |

## Rebuilding the world

Start from nothing, or from a `/world` answer and its `cursor`. Then apply each later event in `seq` order. *The tower* below is the one `towerId` names.

| Id | Requirement |
| --- | --- |
| EV-05 | Applying every event up to a cursor must give the towers and transfers that `/world` gives at that cursor, in the fields this page names. |
| EV-06 | An event must be applied from its own fields, the world so far and the level limits in `/config`, and from nothing else. No clock is read. |
| EV-07 | A tower's `cursor` must become the `seq` of each event that changes the tower. |

`/config` gives each level's limits in `towerLevels`: `maxPatrol` is the largest patrol and `maxDrones` is the most drones inside. A level without one has no limit.

Two parts of `/world` do not come from events: where single drones are, and the kills that `flashes` and `deaths` name. Events count drones and never name one.

If a client meets a type this page does not have, it cannot know the effect. It reads `/world` again and goes on from that cursor.

## Holding towers

### `tower_claimed`

A tower that stood in the world from its start. A player's `claim_tower` command does not make this event. It makes `tower_founded`.

| Field | Type | Meaning |
| --- | --- | --- |
| `towerId` | string | The tower |
| `ownerId` | string | Its owner |
| `geo` | place | Where it is |
| `initialDroneCount` | number, 0 or more | Drones inside |
| `homeShardId` | string | Its home shard. Absent when a server runs one shard |

| Id | Requirement |
| --- | --- |
| EV-08 | It must add the tower [as new](#a-new-tower), with that owner and `droneCount` set to `initialDroneCount`. It must change nothing when somebody already owns the tower. |

### `tower_founded`

A drone reached a place nobody owns.

| Field | Type | Meaning |
| --- | --- | --- |
| `towerId` | string | The tower |
| `founderId` | string | Whose drone it was |
| `geo` | place | Where it is |
| `count` | number, 1 or more | Drones to put inside. Absent: none |
| `fromTowerId` | string | The tower whose patrol gave the drone. Absent: no patrol did |
| `homeShardId` | string | As in `tower_claimed` |

| Id | Requirement |
| --- | --- |
| EV-09 | When the tower is not in the world, it must be added [as new](#a-new-tower), with no owner, `founderId` set, and `droneCount` set to `count`. |
| EV-10 | When the tower is there and nobody owns it, `founderId` must be set and `count` added to `droneCount`. |
| EV-11 | With `fromTowerId`, that tower's `patrolCount` must go down by 1. |
| EV-12 | The server must follow it at once with `tower_possessed` for the same tower and player. |

### `tower_possessed`

The founder now owns the tower. Fields: `towerId`, `ownerId`.

| Id | Requirement |
| --- | --- |
| EV-13 | It must set `ownerId` and set `founderId` to `null`. |

### `tower_occupied`

Drones from a patrol moved into a tower that was empty, or already theirs.

| Field | Type | Meaning |
| --- | --- | --- |
| `towerId` | string | The tower they went into |
| `fromTowerId` | string | The tower whose patrol they left |
| `ownerId` | string | Whose they are |
| `count` | number, 1 or more | How many |

| Id | Requirement |
| --- | --- |
| EV-14 | It must take `count` from the `patrolCount` of `fromTowerId`, add it to the tower's `droneCount`, set `ownerId`, and set `founderId` to `null`. |

### `tower_captured`

Arriving drones took the tower.

| Field | Type | Meaning |
| --- | --- | --- |
| `towerId` | string | The tower |
| `newOwnerId` | string | Its new owner |
| `occupyingDrones` | number, 1 or more | All the drones now inside |

| Id | Requirement |
| --- | --- |
| EV-15 | It must set `ownerId`, [clear the patrol and orders](#clearing-the-patrol-and-orders), and set `droneCount` to `occupyingDrones`. It replaces the count and does not add to it. |

### `tower_neutralized`

The tower lost its last drone and belongs to nobody. Fields: `towerId`, `previousOwnerId`.

| Id | Requirement |
| --- | --- |
| EV-16 | It must set `ownerId` to `null`, `droneCount` to 0 and `level` to 0, and [clear the patrol and orders](#clearing-the-patrol-and-orders). |
| EV-17 | When one attack takes a tower from another player, `tower_neutralized` must come first, then `tower_founded` and `tower_possessed`, then `tower_captured` if more than one drone is left. |

### `tower_tier_changed`

The tower's level changed.

| Field | Type | Meaning |
| --- | --- | --- |
| `towerId` | string | The tower |
| `fromLevel`, `toLevel` | 0 to 3 | The level before and after |
| `reason` | string | See the next table |
| `cost` | number, 1 or more | Drones the owner paid. Absent: none |

| `reason` | Meaning |
| --- | --- |
| `occupancy_threshold_crossed` | The number of drones inside no longer fits the level |
| `weak_foothold_seeded` | Not sent today. An old log may have it, for a level 0 tower that got drones |
| `upgrade_commanded` | The owner bought it with `upgrade_tower`. Only this one has a `cost` |
| `config_reclassification` | The server started with other level settings |
| `enemy_pressure` | Reserved. Not sent today |

| Id | Requirement |
| --- | --- |
| EV-18 | It must take `cost` from `droneCount` and set `level` to `toLevel`. |
| EV-19 | When `patrolCount` is then over the new level's `maxPatrol`, it must be cut to that limit. The drones cut go to `droneCount`, up to `maxDrones`, and the rest are lost. |

## Making and moving drones

### `production_tick`

The shard's towers made drones. `production` is a list of `{"towerId", "amount"}`, in order of `towerId`. A tower that made none is left out, and the list may be empty.

| Id | Requirement |
| --- | --- |
| EV-20 | It must add each `amount` to that tower's `droneCount`. |

A tower with a rally point sends what it made at once, as a `drones_sent` in the same group.

### `drones_sent`

Drones left a tower for another.

| Field | Type | Meaning |
| --- | --- | --- |
| `transferId` | string | The transfer. `tr-` and the `commandId` when a command sent it |
| `fromTowerId`, `toTowerId` | string | From where, to where |
| `ownerId` | string | Whose they are |
| `count` | number, 1 or more | How many |
| `arrivesAt` | time | When the first one arrives |
| `streamRatePerSecond` | number or `null` | Drones leaving each second. `null`: `droneStreamRatePerSecond` from `/config` |

| Id | Requirement |
| --- | --- |
| EV-21 | It must take `count` from the `droneCount` of `fromTowerId` and add a transfer with these fields, `remaining` equal to `count`, and `departedAt` equal to `ts`. |

### `drone_transfer_arrived`

Some drones of a transfer reached their tower. A long line arrives over many of these events.

| Field | Type | Meaning |
| --- | --- | --- |
| `transferId` | string | The transfer |
| `towerId` | string | Where they arrived |
| `ownerId` | string | Whose they are |
| `count` | number, 1 or more | How many arrived now |
| `overflow` | number, 0 or more | How many of those were lost because their own tower was full |

| Id | Requirement |
| --- | --- |
| EV-22 | It must take `count` from the transfer's `remaining`. |
| EV-23 | When `ownerId` owns the tower, `count` less `overflow` must be added to `droneCount`. |
| EV-24 | Otherwise each arriving drone must remove one drone: from `patrolCount` first, then from `droneCount`, and neither goes below 0. |
| EV-25 | A transfer whose `remaining` reaches 0, by this or any other event, must leave the world. |

EV-24 changes no owner. When the tower falls, the events that say so follow.

## Patrols

| Type | Fields beside `towerId` and `ownerId` | Why it happens |
| --- | --- | --- |
| `patrol_deployed` | `count`, 1 or more | Drones joined the patrol, and the owner wants it that much larger |
| `patrol_reinforced` | `count`, 1 or more | Drones joined to fill the patrol up to its target |
| `patrol_recalled` | `count`, 1 or more | Drones went back inside |
| `patrol_target_set` | `target`, 0 or more | The owner chose the patrol's size |
| `patrol_stance_set` | `stance`, `gas` or `perimeter` | The owner chose how it flies |

### `patrol_deployed`

| Id | Requirement |
| --- | --- |
| EV-26 | It must move `count` drones from `droneCount` to `patrolCount`, and add the number moved to `patrolTarget`. |

### `patrol_reinforced`

| Id | Requirement |
| --- | --- |
| EV-27 | It must move `count` drones from `droneCount` to `patrolCount`, and leave `patrolTarget` alone. |

### `patrol_recalled`

| Id | Requirement |
| --- | --- |
| EV-28 | It must move `count` drones from `patrolCount` to `droneCount`. When `patrolCount` reaches 0, `patrolGen` must go up by 1. |

### `patrol_target_set`

| Id | Requirement |
| --- | --- |
| EV-29 | It must set `patrolTarget` to `target` and `patrolOrdered` to `true`. It moves no drones. |

### `patrol_stance_set`

| Id | Requirement |
| --- | --- |
| EV-30 | It must set `patrolStance` to `stance`. |

## Fighting

Drones die one for one: each side loses `count`.

### `stream_combat`

Two transfers met in the air. Fields: `transferIdA`, `transferIdB`, `count`.

| Id | Requirement |
| --- | --- |
| EV-31 | It must take `count` from the `remaining` of both. |

### `patrol_intercepted`

A tower's patrol met a transfer on its way in. Fields: `towerId`, `transferId`, `count`.

| Id | Requirement |
| --- | --- |
| EV-32 | It must take `count` from the tower's `patrolCount` and from the transfer's `remaining`. |

### `patrol_clash`

Two patrols met. Fields: `towerIdA`, `towerIdB`, `count`.

| Id | Requirement |
| --- | --- |
| EV-33 | It must take `count` from the `patrolCount` of both. |

### `patrol_siege`

A patrol hit another player's tower. Fields: `towerId`, whose patrol attacked, `targetTowerId`, and `count`.

| Id | Requirement |
| --- | --- |
| EV-34 | It must take `count` from the `patrolCount` of `towerId` and from the `droneCount` of `targetTowerId`. When the target had no drones left at all, only the attacker loses `count`. |

## Owner's wishes

### `rally_set`

Fields: `towerId`, `ownerId`, and `geo`, a place or `null`.

| Id | Requirement |
| --- | --- |
| EV-35 | It must set `rally` to `geo`. |

### `placement_set`

A sign was put on a tower. Fields: `towerId`, `authorId` who put it up, `forHolderId` who held the tower then, and `expressionId`.

| Id | Requirement |
| --- | --- |
| EV-36 | It must be added to the end of the tower's list of signs. No event ever clears that list. |
| EV-37 | The sign a tower shows, `standingExpressionId`, must be the last one in the list put up by the tower's present owner. With none, or no owner, it shows none. |

So a player who takes a tower back sees their old sign again. `/world` gives the sign that shows and not the list, so a client that starts from `/world` learns a returning sign only by reading `/world` again.

## Shared effects

### A new tower

It has `level` 0, `patrolCount` 0, `patrolTarget` 0, `patrolStance` `gas`, `rally` `null`, and `patrolOrdered` not set. `patrolGen` is 0 and the list of signs is empty, unless the tower was in the world before: then it keeps both.

### Clearing the patrol and orders

`patrolCount` and `patrolTarget` become 0, `patrolOrdered` becomes `false`, `patrolStance` becomes `gas`, `rally` and `founderId` become `null`, and `patrolGen` goes up by 1.

## The hash chain

Each event's `hash` covers its content and the hash before it. A client that has checked one event can tell whether any later one was changed or left out.

| Id | Requirement |
| --- | --- |
| EV-38 | `prevHash` must equal the `hash` of the event with the `seq` before. For `seq` 1 it must be 64 zeros. |
| EV-39 | `hash` must be the SHA-256, in lowercase hex, of the UTF-8 bytes of the canonical text of `{"payload", "seq", "ts", "causedBy", "prevHash"}`. `causedBy` is left out when the event has none. |
| EV-40 | `payload` must be an object with the event's own fields and `type`, and without `seq`, `ts`, `causedBy`, `prevHash` and `hash`. |
| EV-41 | The canonical text must be JSON with the keys of every object sorted, no spaces, lists in their own order, and numbers and strings written as JavaScript's `JSON.stringify` writes them. |

To check an implementation, this event:

```json
{"type":"tower_claimed","ts":"2026-05-29T15:47:00.000Z","towerId":"t-north","ownerId":"p-alice","geo":{"lat":45.0009,"lng":-123.0004},"initialDroneCount":300,"seq":1,"prevHash":"0000000000000000000000000000000000000000000000000000000000000000","hash":"394d244b638e6ae1525ad679004487d0ca8fb81c79358a9f0eaeea36d5f639e5"}
```

has this canonical text, on one line:

```text
{"payload":{"geo":{"lat":45.0009,"lng":-123.0004},"initialDroneCount":300,"ownerId":"p-alice","towerId":"t-north","type":"tower_claimed"},"prevHash":"0000000000000000000000000000000000000000000000000000000000000000","seq":1,"ts":"2026-05-29T15:47:00.000Z"}
```

and its `hash` is the SHA-256 of that text.

## Examples

A `claim_tower` command makes two events, with the hashes left out here:

```json
{"type": "tower_founded", "ts": "2026-12-29T23:13:56.593Z", "towerId": "t-44.99990_-123.00070", "founderId": "p-bob", "geo": {"lat": 44.9999, "lng": -123.0007}, "count": 1, "causedBy": "k10", "seq": 22}
{"type": "tower_possessed", "ts": "2026-12-29T23:13:56.593Z", "towerId": "t-44.99990_-123.00070", "ownerId": "p-bob", "causedBy": "k10", "seq": 23}
```

A tick, and drones arriving:

```json
{"type": "production_tick", "ts": "2026-12-29T23:13:55.771Z", "production": [{"towerId": "t-east", "amount": 1}, {"towerId": "t-mid", "amount": 1}, {"towerId": "t-north", "amount": 7}, {"towerId": "t-south", "amount": 22}], "seq": 14}
{"type": "drone_transfer_arrived", "ts": "2026-12-29T23:13:58.775Z", "transferId": "tr-k9", "towerId": "t-mid", "ownerId": "p-alice", "count": 48, "overflow": 0, "seq": 63}
```

## Reserved types

`resource_pool_spawned`, `resource_pool_depleted`, `resource_pool_relocated` and `resource_pool_recharged` are named in the source for later use. The server does not send them, and they change nothing. Their fields are not specified here.

## Not specified

- **When the server makes an event.** How much a tower makes, who wins a fight and when a level changes are the game's rules, and need a page of their own.
- **Not seen in a run:** `homeShardId`, `tower_founded` without `count`, and `patrol_siege` on a tower with no drones left. These were read from the source.
- **What happens when the server's clock is set back.** `ts` is the machine's clock, and nothing in the source stops it going back, so EV-02 holds only while the clock does. When it fails, the server may apply events in order of `ts` and then `seq`, and a client that applies them by `seq` can get a different world. A client that sees `ts` go back should read `/world` again.
- **Old logs.** Some fields came later than others. A log written by an older server may lack `hash`, `prevHash`, `overflow` or `streamRatePerSecond`.
- **How a new type or field will be announced.** Events carry no version number.
- **How to check the chain after old events are deleted.** The first event still there names a `prevHash` the client may never have seen. The server's own starting point is not served.
