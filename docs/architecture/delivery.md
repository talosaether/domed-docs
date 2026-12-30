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
    commit: 320dd5a0
  - repo: talosaether/domed
    path: .github/workflows/ci.yml
    commit: 320dd5a0
  - repo: talosaether/domed
    path: .github/workflows/deploy-staging.yml
    commit: 320dd5a0
  - repo: talosaether/domed
    path: .github/workflows/deploy-plygrnd.yml
    commit: 320dd5a0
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

!!! note "Planned, not yet built"
    The deploy is to look up the newest published account and gate images when it runs, and start them by digest. No person or agent carries a digest from one repository to another. A deploy can pin an older digest for one run to roll back.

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
```

### Before a merge

Every pull request runs two checks, and both must pass before it can merge:

| Check | What it covers |
| --- | --- |
| `pr-gate` | Documentation, deploy scripts and the repository's own rules |
| `docker-build` | The server and web images build and behave, and the account services work with accounts off and on. Nothing is published |

The full test suite and the type checks are not among them. They are run on the developer's side before a merge.

### What is built

| Part | Built | Named by |
| --- | --- | --- |
| Server | Once for each release, and published as `ghcr.io/talosaether/domed-server` with the commit id and `main` as tags | Its digest |
| Web client | Again in every deploy, because the environment's address is built into it | The commit it was built from |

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

A sandbox deploy is started by itself and not by a release. With no digest it runs what staging last deployed successfully. With a digest it also needs the commit to build the web client from, so that both halves of the game are known. A sandbox deploy also picks the game's settings and can empty the world first. Staging's world is never emptied by a deploy.

### Going back

A rollback is a staging deploy of an older server digest, taken from the recorded deployments. Three things to know before starting one:

- It skips the check that the commit is the newest.
- The digest names the server only. The web client is built again from the commit the rollback is started from.
- The world does not go back. The older server runs on the event log as it is now.

## Not yet on this site

- How machines are provisioned.
- Backup and restore.
- How a server image tried in the sandbox is promoted to staging with its measurements attached.
