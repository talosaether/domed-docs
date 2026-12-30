---
status: draft
sources:
  - repo: talosaether/domed
    path: packages/game/src/rules.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/game/src/levels.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/game/src/siphon.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/game/src/seed.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/contracts/src/config.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/sim/src/contact.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/sim/src/swarm.ts
    commit: 78aa7b2a
  - repo: talosaether/domed
    path: packages/server/src/adapters/sequencing-command-port.ts
    commit: 78aa7b2a
---

# Rules of the game

Status: `draft`

Players hold towers, towers make drones, and drones are the only currency: they pay for levels, guard towers and take them. This page says what each order costs, how much a tower makes, who wins a fight and when a tower changes level or owner. Requirement prefix: `RL`.

Orders are sent as [commands](game-server.md#sending-a-command). What happens is written down as [events](events.md). This page says when an event is made and with what numbers. The events page says what each one then does to the world.

!!! note "What this draft rests on"
    This page was written from the game's source. The rules below were then written again as a separate program, which predicted what servers started from that source would do. It matched them on production, travel times, landings, level changes, upgrades, captures and automatic defense, over more than 2,500 events and a set of exact boundary cases. How single drones see and chase each other was read from the source and not measured. The rest of what was not seen is under [Not specified](#not-specified).

## Words used here

| Word | Meaning |
| --- | --- |
| Inside | The drones in a tower that are not in its patrol: `droneCount` |
| Patrol | The drones flying guard around a tower: `patrolCount` |
| Stream | Drones on their way from one tower to another: a transfer |
| Neutral | A tower nobody owns |
| Rival | Any other player. There are no alliances |
| Tick | The moment all towers make drones, every `tickIntervalSeconds` |
| Sweep | The moment landings and automatic defense are worked out, about once a second |

## The numbers

The numbers belong to the running server and can change without the rules changing. Read them from [`/config`](game-server.md#other-reads). These are the values the source ships with.

| Setting | Value | Meaning |
| --- | --- | --- |
| `tickIntervalSeconds` | 15 | Seconds from tick to tick |
| `droneSpeedMetersPerSecond` | 10 | How fast a stream flies |
| `droneStreamRatePerSecond` | 10 | Drones leaving, and landing, each second |
| `autoPatrolOnThreat` | `true` | Whether towers [defend themselves](#automatic-defense) |

`towerLevels` has one row for each level:

| `level` | `minDrones` | `radiusMeters` | `bodyRadiusMeters` | `baseProductionPerTick` | `siphonRatePerTick` | `maxDrones` | `maxPatrol` | `basePatrol` | `upgradeCost` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 10 | 1 | 0 | 150 | 20 | 2 | 0 |
| 1 | 100 | 50 | 17 | 1 | 2 | 400 | 60 | 5 | 50 |
| 2 | 300 | 100 | 23 | 3 | 5 | 900 | 150 | 10 | 100 |
| 3 | 700 | 175 | 30 | 7 | 10 | 2,000 | 300 | 15 | 500 |

`upgradeCost` is the price of reaching that row's level. `maxDrones` and `maxPatrol` may be `null`, which means no limit. `/config` also serves `initialClaimDroneCount` and may serve `townId`. No rule reads either.

Distances are in meters on the flat plane that [tower positions](game-server.md#tower) use. From `origin`, one degree of latitude is 111,320 m, and one degree of longitude is that times the cosine of the origin's latitude.

## Giving orders

| Id | Requirement |
| --- | --- |
| RL-01 | Only a tower's owner may give it orders. |
| RL-02 | An order must never take a tower's last drone inside. A tower with `n` inside can spend at most `n` − 1. |
| RL-03 | An order must be judged against the world at the moment it is carried out, not the world the player last saw. |

## Claiming a tower

`claim_tower` asks for a tower at a place. The tower's id is `t-<lat>_<lng>`, with both rounded to five decimals, so one id covers about a meter.

| Id | Requirement |
| --- | --- |
| RL-04 | A claim must be accepted when no tower has that id, or when the one that has it is neutral. It costs nothing. |
| RL-05 | A claimed tower must start at level 0 with 1 drone inside, and belong to the player at once. |
| RL-06 | A claim on an owned tower must be refused: `already_claimed` to its owner, `owned_by_other_player` to anyone else. |

There is no least distance between towers, no limit on how many a player holds, and no rule against claiming beside a rival. The `photo` is checked before the claim is judged. Today that check accepts every photo.

## Making drones

At each tick a tower makes:

```text
baseProductionPerTick
  + for each resource pool:  floor( siphonRatePerTick × share × siphonMultiplier )
```

*Share* is the part of the pool's area that lies inside the tower's `radiusMeters`, from 0 to 1. Pools are in `/config` as `resourcePools`, and each has a `geo`, a `radiusMeters` and a `siphonMultiplier`.

| Id | Requirement |
| --- | --- |
| RL-07 | At each tick every owned tower must make the amount above, and a neutral tower must make nothing. |
| RL-08 | Each pool's part must be rounded down before the parts are added. |
| RL-09 | A tower without a rally must make no more than the room it has under `maxDrones`. A full tower makes nothing. |
| RL-10 | A pool must give each tower its whole share, however many towers reach it. Pools never run out. |
| RL-11 | A fight must not stop or slow production. |

### With a rally

`set_rally` gives a tower a point on the map. From then on it sends away what it makes.

| Id | Requirement |
| --- | --- |
| RL-12 | At each tick, a tower with a rally must send everything it makes at that tick to the tower nearest the rally point, as one stream. RL-09 does not limit it. |
| RL-13 | The nearest tower counts whoever owns it. A rally beside a rival's tower is a standing attack, and one beside a neutral tower takes it. |
| RL-14 | When the nearest tower is the sender itself, it must send nothing and make drones as if it had no rally. |
| RL-15 | A rally stream must leave at a rate that spreads it over one whole tick: its count divided by `tickIntervalSeconds`. |

## Levels

A higher level has a wider reach, makes more drones and holds more. Going up is bought. Going down happens by itself.

| Id | Requirement |
| --- | --- |
| RL-16 | A tower must go up only by `upgrade_tower`, one level at a time. Holding more drones never raises it. |
| RL-17 | An upgrade must take the new level's `upgradeCost` from the drones inside. |
| RL-18 | An upgrade must be refused with `insufficient_drones` unless the drones left after paying are at least 1 and at least the new level's floor. |
| RL-19 | An upgrade at the highest level must be refused with `top_tier`. |

A level's **floor** is the fewest drones inside that hold it. It is the larger of:

- the `minDrones` of the level below, and
- its own `minDrones` less its own `maxPatrol`.

With the values above:

| Level | Floor | Price | Drones inside needed to buy it |
| --- | --- | --- | --- |
| 1 | 40 | 50 | 90 |
| 2 | 150 | 100 | 250 |
| 3 | 400 | 500 | 900 |

| Id | Requirement |
| --- | --- |
| RL-20 | A tower must drop when its drones inside go below its level's floor, whatever took them: a stream, the patrol or an attack. |
| RL-21 | It must drop to the highest level whose floor it still holds, in the same moment as the cause. Level 0 has a floor of 0. |
| RL-22 | A drop must refund nothing. |

When the patrol is over the lower level's `maxPatrol`, the extra drones go [back inside](events.md#tower_tier_changed) and count toward the floor. Such a drop can come as more than one event.

A server started with changed level settings goes through its owned towers once and drops each one that is now below its floor. That drop lands by plain `minDrones` and carries the reason `config_reclassification`.

## Sending drones

`send_drones` starts a stream from one of the player's towers to any other tower.

| Id | Requirement |
| --- | --- |
| RL-23 | The first drone must arrive after the travel time: the distance between the two centers, less both towers' `bodyRadiusMeters` and never under 0, divided by `droneSpeedMetersPerSecond`, rounded up to a whole millisecond. |
| RL-24 | The travel time must be fixed when the stream leaves. Later changes to either tower do not move it. |
| RL-25 | The rest must follow one by one at the stream's rate, `droneStreamRatePerSecond` for a stream a player sent. |
| RL-26 | A stream must not be stopped or turned. It flies on when its sender falls. |
| RL-27 | A stream must pass over towers on its way without touching them. Only [a patrol or another stream](#fights-in-the-air) can stop its drones. |

Two towers 100 m apart, level 1 and level 2, are 100 − 17 − 23 = 60 m apart from edge to edge. The first drone is due after 6 seconds, and the last of 30 is due 2.9 seconds later. Each lands at the first sweep after it is due.

## Landing

Each sweep lands the drones that are due. What they do depends on who owns the tower at that moment, not on who owned it when they left.

| Id | Requirement |
| --- | --- |
| RL-28 | On a tower of the stream's owner, landing drones must join the drones inside. Those with no room under `maxDrones` are lost. |
| RL-29 | On a rival's tower, each landing drone must remove one drone and be lost itself: from the patrol first, then from inside. |
| RL-30 | When landing drones remove the last drone, the tower must become neutral. |
| RL-31 | When drones are left over after that, their owner must take the tower at level 0, with the number left over inside. One is enough. |
| RL-32 | On a neutral tower, the landing drones must take it in the same way, all of them left over. |
| RL-33 | Streams due in the same sweep must land in order of their first drone's arrival, and then of `transferId`. |

So a stream of 56 against a tower with 21 inside and 20 in its patrol leaves the attacker holding it with 15. A stream of exactly 41 leaves it neutral, for anyone to claim.

A tower that falls loses its level, its patrol, its patrol orders and its rally. The new owner gets none of them.

## The patrol

A patrol flies in a ring around its tower. The ring runs from 5 m outside the tower's body to 5 m inside its `radiusMeters`, and is at least 10 m wide. It fights what it [meets](#fights-in-the-air).

| Id | Requirement |
| --- | --- |
| RL-34 | `deploy_patrol` must move drones from inside to the patrol, up to the room under `maxPatrol`, and raise `patrolTarget` by the number moved. With no room it must be refused with `screen at capacity (<n>)`. |
| RL-35 | `set_patrol_target` must store the smaller of the number asked for and the largest `maxPatrol` of any level. |
| RL-36 | It must then at once move the patrol toward the stored target, or this level's `maxPatrol` if that is smaller, as far as the drones inside allow under RL-02. A patrol over it must be called back inside. |
| RL-37 | Both orders must move drones even when that drops the tower's level. |

Drones called back are never lost, so they can take a tower over its `maxDrones`. It then makes nothing, and no more can land, until it is under again.

## Automatic defense

At each sweep, after the landings, every owned tower looks after its patrol. Two amounts matter.

**The threat** is the sum of:

- the drones left in every rival stream on its way to this tower,
- the drones left in every rival stream whose straight path crosses this tower's `radiusMeters`, and
- the largest rival patrol that can reach this tower, or whose tower's radius overlaps this one's.

A patrol can reach a tower when the distance between the centers is at most the patrol's chase limit, given [below](#fights-in-the-air), plus this tower's `bodyRadiusMeters` plus 5 m. The tower is **in contact** when such a patrol exists or a rival stream is on its way to it.

**The allowance** is how many drones it may spend on this. It is the larger of the drones inside over its level's `minDrones`, and, in contact only, the threat less its patrol. RL-02 still holds.

| Id | Requirement |
| --- | --- |
| RL-38 | With `autoPatrolOnThreat`, a tower whose owner has never set its patrol target must raise that target to the larger of the threat and its level's `basePatrol`, limited by the allowance and by the room under `maxPatrol`, and move as many drones out. |
| RL-39 | Once its owner has used `set_patrol_target`, the server must never raise the target by itself, until the tower changes hands. |
| RL-40 | A tower whose patrol is under its target must refill it, limited by the allowance and the room. This must happen for an ordered target too, and with `autoPatrolOnThreat` off. |
| RL-41 | The server must never lower a target by itself. |
| RL-42 | Towers must be worked through in order of `towerId`, each seeing what the ones before it did. |

With `autoPatrolOnThreat` off, the threat counts as 0.

!!! tip "A patrol that does not refill"
    A tower between its floor and its `minDrones` has no allowance out of contact. An order fills its patrol once, and losses are then not replaced. The game's maintainers are tracking this as something to change.

## Fights in the air

Every fight is one for one. Level, stance and numbers change who meets whom, and never the exchange.

| Who meets | What is lost |
| --- | --- |
| Two rival streams | One drone of each |
| A patrol and a rival stream | One drone of each |
| Two rival patrols | One drone of each |
| A patrol and a rival tower | One patrol drone and one drone inside |
| A patrol and an empty neutral tower | Nothing. The patrol drone moves in and its owner takes the tower |

| Id | Requirement |
| --- | --- |
| RL-43 | Two rival drones that come within 5 m of each other must both be lost at once. One drone meets at most one other in a step. |
| RL-44 | Drones of one player must never fight each other. |
| RL-45 | A patrol drone within 2.5 m of a rival tower's body must be lost and remove one drone inside. The tower's own patrol does not shield it from this. |
| RL-46 | When a patrol drone removes the last drone inside, the tower must become neutral, and any patrol it still has is lost with it. |
| RL-47 | A patrol drone within 2.5 m of the body of a neutral tower with no drones must move inside, and its owner must take the tower at level 0. |

A tower with none inside and a patrol still flying is not hit by RL-45. Its patrol must be beaten first.

A patrol does not aim for towers. It wears down a rival tower only when its ring, or a chase, passes over it. A patrol that empties one this way usually takes it a moment later by RL-47.

The server moves drones ten times a second. A patrol drone behaves like this:

| | |
| --- | --- |
| It sees a rival drone | Under 35 m away |
| It warns its neighbors | Its own side's drones within 20 m, passed on from drone to drone and fading |
| How many give chase | As many as the rival drones within 35 m of the spot, and one more |
| How fast | 1.5 times `droneSpeedMetersPerSecond`, with up to 15% either way between drones |
| How far from its tower | The chase limit: the larger of `radiusMeters` and `bodyRadiusMeters` + 20 m, plus 65 m |
| It gives up | 1.5 to 2.1 seconds after the last sighting |

With the values above, the chase limit is 95, 115, 165 and 240 m for levels 0 to 3. The drones of a stream see nothing and never leave their path.

## Signs

`set_expression` gives a tower a sign to show. It is free and changes nothing else.

| Id | Requirement |
| --- | --- |
| RL-48 | `expressionId` must be one of `flag`, `crown`, `mask`, `star`, `anchor` and `bolt`. Any other must be refused with `unknown_expression`. |

## When things happen

| Moment | How often | In this order |
| --- | --- | --- |
| Tick | Every `tickIntervalSeconds` | Landings, automatic defense, production, rally streams, level changes |
| Sweep | About every second | Landings, automatic defense |
| Step | Ten times a second | Drones move, then fights |
| Order | When it arrives | One at a time, never in the middle of the others |

| Id | Requirement |
| --- | --- |
| RL-49 | Before production, a tick must make neutral any owned tower with no drones inside and none in its patrol. |

A tick or sweep that finds the server busy is skipped, not queued. The next sweep lands everything due since. A skipped tick's production is not made up.

## Not specified

- **Who wins a race.** Whether a patrol catches a stream before it lands depends on where each drone is flying. The one-for-one exchange makes the totals certain, and the place of the fight is not.
- **Not measured in a run:** RL-43's 5 m, the 2.5 m of RL-45 and RL-47, and the table of how a patrol drone behaves. These were read from the source, and the game's own tests of them passed.
- **Not seen on a running server:** RL-33 and the lost patrol of RL-46, which were checked by calling the rules directly, and the skipped tick, which was read.
- **What a real photo check will refuse.** None exists.
- **Two towers equally near a rally point.** Which one is picked is not promised.
- **How the two stances fly.** `gas` spreads the patrol over its ring and `perimeter` holds it near the edge. The paths are not on this site.
- **What may come.** This page gives only what the game does today.
