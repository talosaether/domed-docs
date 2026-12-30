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
    path: packages/server/src/config-file.ts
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
    This page was written from the game's source. The rules below were then written again as a separate program, which predicted what servers started from that source would do. It matched them on production, travel times, landings, level changes, upgrades, captures and automatic defense, over more than 2,500 events and a set of exact boundary cases. The [example](#an-example) settings were run too, and the numbers worked out from them were seen. How single drones see and chase each other was read from the source and not measured. What else was not seen is under [Not specified](#not-specified).

## Words used here

| Word | Meaning |
| --- | --- |
| Inside | The drones in a tower that are not in its patrol: `droneCount` |
| Patrol | The drones flying guard around a tower: `patrolCount` |
| Stream | Drones on their way from one tower to another: a transfer |
| Neutral | A tower nobody owns |
| Rival | Any other player. There are no alliances |
| Tick | The moment all towers make drones, every `tickIntervalSeconds` |
| Sweep | The moment landings and automatic defense are worked out, many times between ticks |

## The settings

The rules use numbers that whoever runs a server can change. This page names each one and does not give the values any Domed server plays by. Read those from [`/config`](game-server.md#other-reads) on the server in question.

### Where to change them

The settings are one JSON file. `SPIKE_CONFIG_PATH` tells the server where it is. Without it, the server uses the values built into its source, `packages/game/src/seed.ts`. An environment's own file is kept in the game repository with that environment's deploy files.

A change takes effect when the server is started again. A file that cannot be read, or that breaks a condition below, stops the server from starting.

### An example

!!! note "Made-up values"
    These values are valid and make the examples on this page easy to follow. They are not the game's balance.

```json
{
  "shardId": "region-1",
  "origin": { "lat": 0, "lng": 0 },
  "neighbors": [],
  "tickIntervalSeconds": 10,
  "droneSpeedMetersPerSecond": 20,
  "droneStreamRatePerSecond": 5,
  "autoPatrolOnThreat": true,
  "initialClaimDroneCount": 1,
  "towerLevels": [
    { "level": 0, "minDrones": 0, "radiusMeters": 0, "bodyRadiusMeters": 8, "baseProductionPerTick": 1, "siphonRatePerTick": 0, "maxDrones": 100, "maxPatrol": 10, "basePatrol": 1, "upgradeCost": 0 },
    { "level": 1, "minDrones": 50, "radiusMeters": 40, "bodyRadiusMeters": 12, "baseProductionPerTick": 2, "siphonRatePerTick": 4, "maxDrones": 300, "maxPatrol": 30, "basePatrol": 4, "upgradeCost": 40 },
    { "level": 2, "minDrones": 200, "radiusMeters": 80, "bodyRadiusMeters": 20, "baseProductionPerTick": 5, "siphonRatePerTick": 8, "maxDrones": 1000, "maxPatrol": 100, "basePatrol": 8, "upgradeCost": 150 }
  ],
  "resourcePools": [
    { "resourcePoolId": "pool-example", "geo": { "lat": 0.0005, "lng": 0 }, "radiusMeters": 50, "siphonMultiplier": 1 }
  ]
}
```

| Setting | What it changes |
| --- | --- |
| `shardId`, `origin`, `neighbors` | Which part of the world this is. Not balance |
| `tickIntervalSeconds` | Seconds from tick to tick. Lower makes every tower produce faster |
| `droneSpeedMetersPerSecond` | How fast drones fly |
| `droneStreamRatePerSecond` | How many drones of a stream leave, and land, each second |
| `autoPatrolOnThreat` | Whether towers raise patrols [by themselves](#automatic-defense) |
| `initialClaimDroneCount` | Required, but no rule reads it. A claim always starts with 1 drone |
| `resourcePools` | Where the pools are, how wide, and how rich (`siphonMultiplier`) |

`townId` may also be there. No rule reads it. Each row of `towerLevels` sets one level:

| Field | What it changes |
| --- | --- |
| `minDrones` | Sets the [floor](#levels) that holds the level, and what automatic defense may spend |
| `radiusMeters` | The tower's reach: the pools it draws on, and how far its patrol flies |
| `bodyRadiusMeters` | The size of the tower itself, where drones launch, land and hit |
| `baseProductionPerTick` | What it makes with no pool |
| `siphonRatePerTick` | The most it draws from one pool, before `siphonMultiplier` |
| `maxDrones` | The limit on drones inside. `null`: none |
| `maxPatrol` | The limit on its patrol. `null`: none |
| `basePatrol` | The patrol automatic defense keeps with no threat |
| `upgradeCost` | The price of reaching this level, in drones |

The file must meet these conditions:

- The first row is level 0 with `minDrones` 0. After it, `level` and `minDrones` rise from each row to the next.
- `basePatrol` is not over the same row's `maxPatrol`.
- Each level can be bought: its `upgradeCost` plus its floor is not over the `maxDrones` of the row before.
- `initialClaimDroneCount` fits the `maxDrones` of the highest row whose `minDrones` it reaches.

### What the file cannot change

Some values are fixed in the source, and changing one means changing the code. This page uses these names for them:

| Name here | Meaning | In the source |
| --- | --- | --- |
| Contact distance | How near two rival drones must come to meet | `CONTACT_METERS` |
| Sight | How far a patrol drone sees | `DETECT_METERS` |
| Warning distance | How far it warns its own side | `NEIGHBOR_METERS` |
| Chase limit | How far from its tower a patrol drone may go. It grows with the tower's `radiusMeters` | `chaseLeash` and `CHASE_STRETCH_METERS` |
| Chase speed | How much faster than a stream it chases | `CHASE_SPEED_FACTOR` |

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

With the [example](#an-example) settings:

| Level | Floor | Price | Drones inside needed to buy it |
| --- | --- | --- | --- |
| 1 | 20 | 40 | 60 |
| 2 | 100 | 150 | 250 |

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

With the example settings, two towers 100 m apart, level 1 and level 2, are 100 − 12 − 20 = 68 m apart from edge to edge. The first drone is due after 3.4 seconds, and the last of 30 is due 5.8 seconds after that. Each lands at the first sweep after it is due.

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

So a stream of 45 against a tower with 20 inside and 10 in its patrol leaves the attacker holding it with 15. A stream of exactly 30 leaves it neutral, for anyone to claim.

A tower that falls loses its level, its patrol, its patrol orders and its rally. The new owner gets none of them.

## The patrol

A patrol flies in a ring around its tower. The ring runs from just outside the tower's body to just inside its `radiusMeters`. A tower with little or no radius still has a narrow ring. It fights what it [meets](#fights-in-the-air).

| Id | Requirement |
| --- | --- |
| RL-34 | `deploy_patrol` must move drones from inside to the patrol, up to the room under `maxPatrol`, and raise `patrolTarget` by the number moved. With no room it must be refused with `screen at capacity (<n>)`. |
| RL-35 | `set_patrol_target` must store the smaller of the number asked for and the largest `maxPatrol` of any level. |
| RL-36 | It must then at once move the patrol toward the stored target, or this level's `maxPatrol` if that is smaller, as far as the drones inside allow under RL-02. A patrol over it must be called back inside. |
| RL-37 | Both orders must move drones even when that drops the tower's level. |

Drones called back are never lost, so today they can take a tower over its `maxDrones`. It then makes nothing, and no more can land, until it is under again.

## Automatic defense

At each sweep, after the landings, every owned tower looks after its patrol. Two amounts matter.

**The threat** is the sum of:

- the drones left in every rival stream on its way to this tower,
- the drones left in every rival stream whose straight path crosses this tower's `radiusMeters`, and
- the largest rival patrol that can reach this tower, or whose tower's radius overlaps this one's.

A patrol can reach a tower when the distance between the centers is at most the patrol's [chase limit](#what-the-file-cannot-change), plus this tower's `bodyRadiusMeters`, plus the contact distance. The tower is **in contact** when such a patrol exists or a rival stream is on its way to it.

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
| RL-43 | Two rival drones that come within the contact distance of each other must both be lost at once. One drone meets at most one other in a step. |
| RL-44 | Drones of one player must never fight each other. |
| RL-45 | A patrol drone within half the contact distance of a rival tower's body must be lost and remove one drone inside. The tower's own patrol does not shield it from this. |
| RL-46 | When a patrol drone removes the last drone inside, the tower must become neutral, and any patrol it still has is lost with it. |
| RL-47 | A patrol drone within half the contact distance of the body of a neutral tower with no drones must move inside, and its owner must take the tower at level 0. |

A tower with none inside and a patrol still flying is not hit by RL-45. Its patrol must be beaten first.

A patrol does not aim for towers. It wears down a rival tower only when its ring, or a chase, passes over it. A patrol that empties one this way usually takes it a moment later by RL-47.

A patrol drone behaves like this:

| | |
| --- | --- |
| It sees a rival drone | Within its sight |
| It warns its neighbors | Its own side's drones within the warning distance, passed on from drone to drone and fading |
| How many give chase | As many as the rival drones near the spot, and one more |
| How fast | At the chase speed, a little faster or slower from drone to drone |
| How far from its tower | Up to the chase limit |
| It gives up | A moment after the last sighting |

The drones of a stream see nothing and never leave their path.

## Signs

`set_expression` gives a tower a sign to show. It is free and changes nothing else.

| Id | Requirement |
| --- | --- |
| RL-48 | `expressionId` must be one of `flag`, `crown`, `mask`, `star`, `anchor` and `bolt`. Any other must be refused with `unknown_expression`. |

## When things happen

| Moment | How often | In this order |
| --- | --- | --- |
| Tick | Every `tickIntervalSeconds` | Landings, automatic defense, production, rally streams, level changes |
| Sweep | Many times between ticks | Landings, automatic defense |
| Step | Many times between sweeps | Drones move, then fights |
| Order | When it arrives | One at a time, never in the middle of the others |

| Id | Requirement |
| --- | --- |
| RL-49 | Before production, a tick must make neutral any owned tower with no drones inside and none in its patrol. |

A tick or sweep that finds the server busy is skipped, not queued. The next sweep lands everything due since. A skipped tick's production is not made up.

## Not specified

- **Behavior that may change.** Two results on this page look unintended and have been reported to the game: a recalled patrol can take a tower over `maxDrones`, as can one large landing that captures a tower (RL-31, RL-36), and a tower can fall while its patrol still flies (RL-46). Do not build on either.
- **Who wins a race.** Whether a patrol catches a stream before it lands depends on where each drone is flying. The one-for-one exchange makes the totals certain, and the place of the fight is not.
- **Not measured in a run:** the distances in RL-43, RL-45 and RL-47, and the table of how a patrol drone behaves. These were read from the source, and the game's own tests of them passed.
- **Not seen on a running server:** RL-33, which was checked by calling the rules directly, and the skipped tick, which was read. The lost patrol of RL-46 was seen only with settings made to force it.
- **What a real photo check will refuse.** None exists.
- **Two towers equally near a rally point.** Which one is picked is not promised.
- **How the two stances fly.** `gas` spreads the patrol over its ring and `perimeter` holds it near the edge. The paths are not on this site.
- **What may come.** This page gives only what the game does today.
