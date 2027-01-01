---
status: draft
sources:
  - repo: talosaether/domed-gate
    path: .github/workflows/ci.yml
    commit: 26d131d
  - repo: talosaether/domed-account
    path: .github/workflows/ci.yml
    commit: 121adc2
  - repo: talosaether/domed
    path: .github/workflows/pr-gate.yml
    commit: 8d5eb241
  - repo: talosaether/domed
    path: .github/workflows/ci.yml
    commit: 8d5eb241
  - repo: talosaether/domed
    path: .github/workflows/deploy-plygrnd.yml
    commit: 95092142
  - repo: talosaether/domed
    path: .github/workflows/staging-ops.yml
    commit: 8d5eb241
  - repo: talosaether/domed
    path: docs/deployment-pipeline.md
    commit: 95092142
  - repo: talosaether/domed
    path: scripts/fleet-status/read.mjs
    commit: 8d5eb241
---

# Delivery

Status: `draft`

How a change gets from a commit to a running environment.

## Principles

- **Publishing is not deploying.** A new image changes no running service. A deploy is always started on purpose.
- **Cattle, not pets.** A machine is provisioned from code and can be replaced. Nothing is configured by hand on a box.
- **No environment name in a setting's name.** The same settings exist in every environment with different values.
- **Run by digest.** The game server, the account service and the gate each run from one exact image, named by its digest and never by a moving tag.

## The account service and the gate

A push to `main` in either repository publishes its image, after its own checks pass.

```mermaid
flowchart LR
  push[Push to main] --> checks[Checks and tests]
  checks --> build[Build image]
  build --> smoke[Start the image once and probe it]
  smoke --> publish[Publish: commit tag and main tag]
```

| Repository | Image | Probed before publishing |
| --- | --- | --- |
| `domed-account` | `ghcr.io/talosaether/domed-account` | Migrates a throwaway database, health answers `200`, the key set holds one Ed25519 key, a request for another host gets `400`, does not run as root |
| `domed-gate` | `ghcr.io/talosaether/domed-gate` | Liveness answers `200`, readiness answers `503` with no keys, does not run as root |

The game's deploy starts these images when an environment is armed. What each side owes the other is the [Deploy interface](../interfaces/deploy.md). The sandbox and staging are both armed today.

An armed deploy looks up the newest published account and gate images when it runs, and starts them by digest. So a push to `main` in either repository reaches the sandbox at its next armed deploy, whatever that deploy was for. A deploy can instead be given a digest for each, for that one run. That is how staging gets the pair the sandbox ran, and how to go back to an older one. See [which build a deploy takes](../interfaces/deploy.md#which-build-a-deploy-takes).

## The game

A merge to the game's `main` publishes nothing and deploys nothing. A person starts each step after it.

```mermaid
flowchart TB
  pr[Pull request] -- "two required checks" --> main[main]
  main -- "a publish is started" --> test[Checks, and trial builds of both images]
  test --> publish[Publish the server image: a digest and its commit]
  publish -- "a deploy is started" --> sandbox[Sandbox]
  sandbox --> walk[A person signs in and plays]
  walk -- "a deploy is started, with the same digests" --> staging[Staging]
```

### Before a merge

Every pull request runs two checks, and both must pass before it can merge:

| Check | What it covers |
| --- | --- |
| `pr-gate` | Documentation, deploy scripts and the repository's own rules |
| `docker-build` | The server and web images build and behave, the account services work with accounts off and on, and the tile pool runs within its memory limit. Nothing is published |

The full test suite and the type checks are not among them. They are run on the developer's side before a merge.

### What is built

| Part | Built | Named by |
| --- | --- | --- |
| Server | Once for each publish, and published as `ghcr.io/talosaether/domed-server` with the commit id and `main` as tags | Its digest |
| Web client | Again in every deploy, because the environment's address is built into it | The commit it was built from |

So one server image can run in every environment, and a web client belongs to one.

### Publishing a server image

A publish takes the newest commit on `main`. The checks run first. If `main` has moved on by the time they pass, nothing is published and the publish is started again. Otherwise the image is published, and the run prints its digest and its commit. Nothing is deployed.

### Deploying to the sandbox

One workflow deploys both environments, and the person who starts it names which. It is given the digest and the commit it was built from, so that both halves of the game are known: the server runs from the digest, and the web client is built from the commit. With neither, the sandbox takes what staging last deployed successfully. The commit must be new enough to hold the [tile pool](../interfaces/tile-pool.md), which runs from the server image.

A deploy also picks a profile, which is a set of game settings and a starting world. With none it keeps the game settings and the world that are there. A profile's starting world is used only when the event log is empty. A deploy can empty it first.

The deploy checks its own work from outside before it records anything: the page, the health answer, the tile pool, and, when armed, that a command with no account is refused. The [Deploy interface](../interfaces/deploy.md#checks-after-a-deploy) lists the checks. No check signs in, so a person does that in the sandbox before the build goes further.

A deploy that passes is recorded as a deployment, with the commit, the digests of all the images, and the profile.

### Releasing to staging

1. Deploy the build to the sandbox, and have a person sign in and play.
2. Find the sandbox's deployment record. It holds the server's digest, its commit, and the digests of the account service and the gate.
3. Start the same workflow for staging with those four values.

Staging then runs the same server, account and gate images as the sandbox did. The web client is built again for staging's address, from the same commit. The service definitions and routes come from the game's `main` at the time of each deploy, and not from the commit being deployed.

Three things to know:

- **Nothing checks step 1.** The deploy refuses a staging run without a digest and a commit, but not one whose digest the sandbox never ran. Taking the build straight from the sandbox's record is planned and not built.
- **The account and gate digests can be left out**, and staging then takes whatever is newest, which the sandbox may not have run.
- **Staging's world stays.** Emptying it, or laying a copy over it, needs the word `staging` typed as a confirmation.

### Going back

The first answer to a bad deploy is a fix, published and deployed the same way.

There is no separate way back. To return to an older build, start an ordinary deploy with the digests and the commit from that build's deployment record. Before starting one:

- The service definitions and routes still come from `main`, so the older images run under today's. A build too old to hold the tile pool is refused. One that holds it, but whose page still drew its own map, is not: the deploy fails after the machine has changed, and the way out is a newer build.
- Take the account and gate digests from the same record. An older account image beside a newer gate can [lock every player out](../interfaces/deploy.md#settings) with every check passing.
- The world does not go back. The older server runs on the event log as it is now.
- The accounts do not go back. Every armed deploy runs the account service's migrations first, so an older account image can meet a newer database. See [Going back](../interfaces/deploy.md#going-back) on the deploy page.

### Keeping a copy of the world

No deploy copies the world before it changes anything. A copy is taken only when someone starts one, so take it before the deploy it is meant to protect, and let it finish first.

| | |
| --- | --- |
| What it holds | The event log and the origin archive. Not the accounts, and not the game settings |
| Taken from | Staging or the sandbox, while the server goes on running |
| Kept | For seven days with the run that made it. On request it is also published as a release file in the game's repository, which does not expire |
| Laid back by | A deploy that is given the copying run's number. It empties the world, lays the copy in, and then starts the server |

What the way back does not cover:

- Only a copy of staging can be laid back, onto either environment.
- After seven days no deploy can lay the copy back, even when the release file still exists.
- Nothing copies the account database. A migration that goes wrong there has nothing behind it.

The game's maintainers are tracking the last two.

## Measuring an environment

The game's repository has a status reader that takes a measurement of a running environment, to compare two builds or two settings. No deploy needs one or reads one.

### The measurement record

It is one JSON block. The status reader prints it, and a person supplies the first two rows and the time the deploy ended. Reading about five minutes after the deploy ends avoids counting the start-up work.

| Field | What it says |
| --- | --- |
| `run` | Which deploy was measured |
| `board` | A signature of the layout of the world |
| `image`, `seed` | The server's digest, and the hash of the world it started from |
| `tuple` | What the machine was running: system and tool versions, the image and the commit |
| `cpu2m`, `step_ms`, `steal2m`, `majfault` | Processor load, the time one step of the world takes, processor time lost to other machines, and the rate of memory page faults |
| `hot` | Five counts of the busiest work in one step |
| `offset_s`, `read` | Seconds since the deploy ended, and when the reading was taken |

## Not specified

- **Production.** It does not exist yet, so neither does the step after staging.
- **A report when a deploy fails.** A failed deploy leaves no deployment record. Only its run says so.
