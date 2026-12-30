---
status: draft
sources:
  - repo: talosaether/domed-gate
    path: .github/workflows/ci.yml
    commit: 73414a1
  - repo: talosaether/domed-account
    path: .github/workflows/ci.yml
    commit: 22bfed7
  - repo: talosaether/domed
    path: .github/workflows/pr-gate.yml
    commit: 0ee08405
  - repo: talosaether/domed
    path: .github/workflows/ci.yml
    commit: 0ee08405
  - repo: talosaether/domed
    path: .github/workflows/deploy-staging.yml
    commit: 0ee08405
  - repo: talosaether/domed
    path: .github/workflows/deploy-plygrnd.yml
    commit: 0ee08405
  - repo: talosaether/domed
    path: scripts/fleet-status/read.mjs
    commit: 0ee08405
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

The game's deploy starts these images when an environment is armed. What each side owes the other is the [Deploy interface](../interfaces/deploy.md). Only the sandbox can be armed today.

An armed deploy looks up the newest published account and gate images when it runs, and starts them by digest. No person or agent carries a digest from one repository to another. So a push to `main` in either repository reaches the sandbox at its next armed deploy, whatever that deploy was for. A deploy can be given an older digest for one run, to go back. See [which build a deploy takes](../interfaces/deploy.md#which-build-a-deploy-takes).

## The game

A merge to the game's `main` publishes nothing and deploys nothing. Someone starts a release.

```mermaid
flowchart TB
  pr[Pull request] -- "two required checks" --> main[main]
  main -- "a release is started" --> test[Checks, and trial builds of both images]
  test --> publish[Publish the server image]
  publish --> staging[Deploy to staging]
  publish -. "publish only" .-> digest[A digest to try in the sandbox]
  staging -. "no digest given" .-> sandbox[Deploy to the sandbox]
  digest -.-> sandbox
  sandbox -. "measured, then promoted" .-> staging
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
| Server | Once for each release, and published as `ghcr.io/talosaether/domed-server` with the commit id and `main` as tags | Its digest |
| Web client | Again in every deploy, because the environment's address is built into it, and in the sandbox the path of the tile pool | The commit it was built from |

So one server image can run in every environment, and a web client belongs to one.

### Releasing to staging

1. A release names a commit, which must be the newest on `main`. Any other is refused before anything is published.
2. The checks run and the server image is published.
3. The deploy checks again that `main` has not moved. If it has, the release fails and staging is left as it was. The release is then started again.
4. The deploy copies the event log, builds the web client, and starts the server by its digest.
5. A smoke test from outside must pass: the health answer, a world read, the web client with the right address and commit in it, and one command there and back.
6. The digest and the commit are recorded as a deployment.

Releases run one at a time and are never stopped halfway for a newer one. A release can also be told to publish and stop there, to try a server image in the sandbox before staging has it.

### Deploying to the sandbox

A sandbox deploy is started by itself and not by a release. With no digest it runs what staging last deployed successfully. With a digest it also needs the commit to build the web client from, so that both halves of the game are known. The commit must be new enough to hold the [tile pool](../interfaces/tile-pool.md), which runs from the server image. A sandbox deploy also picks the game's settings and can empty the world first. Staging's world is never emptied by a deploy.

### Promoting what the sandbox measured

A release puts the newest commit on staging. A promotion puts a server image there that the sandbox has already run and measured, even when `main` has moved on since.

1. **Publish.** Start a release that publishes and stops. It gives a digest and the commit it was built from.
2. **Try it.** Deploy that digest and commit to the sandbox, on a world made from one of the game's own sandbox profiles.
3. **Measure it.** Let the server settle, then take a measurement record with the game's status reader. Reading about five minutes after the deploy ends avoids counting the start-up work.
4. **Post the record** as a comment on an issue or pull request in the game's repository.
5. **Promote.** Start a staging deploy in promote mode, with the digest and the address of that comment.

The rest is an ordinary staging deploy, with the same copy of the event log and the same smoke test. The deployment is recorded with a link to the measurement.

#### The measurement record

It is one JSON block. The status reader prints it, and a person supplies the first two rows and the time the deploy ended.

| Field | What it says |
| --- | --- |
| `run` | Which sandbox deploy was measured |
| `board` | A signature of the layout of the world |
| `image`, `seed` | The server's digest, and the hash of the world it started from |
| `tuple` | What the machine was running: system and tool versions, the image and the commit |
| `cpu2m`, `step_ms`, `steal2m`, `majfault` | Processor load, the time one step of the world takes, processor time lost to other machines, and the rate of memory page faults |
| `hot` | Five counts of the busiest work in one step |
| `offset_s`, `read` | Seconds since the deploy ended, and when the reading was taken |

#### What is refused

All of these are checked before staging is touched:

- The comment is not in the game's repository, cannot be read, or was not written by an owner, member or collaborator.
- It does not hold exactly one JSON block.
- The record has a missing field or a value of the wrong kind. Records made before a field was required are refused too.
- The record's image is not the digest being promoted.
- The world was the server's built-in one, or a copy of staging's. A measurement must name a world that can be made again.
- The commit is not on `main`. It need not be the newest.

#### What is not checked

- **Whether the numbers are good.** A complete record of a slow server passes. A person reads the numbers and decides.
- **How old the measurement is.** Its age, and how many commits `main` has moved since, are written in the run's log and refuse nothing.
- **That the image was built from that commit.** Both are typed in when the sandbox is deployed, and nothing compares them. Take the pair from the same release.

#### What goes to staging

The server is the same image the sandbox ran. The web client is built again for staging's address, from the measured commit. Staging's deploy files and game settings also come from that commit, so promoting an older commit brings its older settings back. The sandbox's profile and world stay in the sandbox.

### Going back

A rollback is a staging deploy of an older server digest, taken from the recorded deployments. Three things to know before starting one:

- It skips the check that the commit is the newest.
- The digest names the server only. The web client is built again from the commit the rollback is started from. A promotion does not have this gap.
- The world does not go back. The older server runs on the event log as it is now.

## Not yet on this site

- Backup and restore.
