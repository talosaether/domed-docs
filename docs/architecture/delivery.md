---
status: draft
sources:
  - repo: talosaether/domed-gate
    path: .github/workflows/ci.yml
    commit: 73414a1
  - repo: talosaether/domed-account
    path: .github/workflows/ci.yml
    commit: 22bfed7
---

# Delivery

Status: `draft`

How a change gets from a commit to a running environment.

## Principles

- **Deploy on a push to `main`.** There is no release ceremony.
- **Cattle, not pets.** A machine is provisioned from code and can be replaced. Nothing is configured by hand on a box.
- **No environment name in a setting's name.** The same settings exist in every environment with different values.
- **Run by digest.** A running container is always pinned to the exact image it was tested as, never to a moving tag.

## From commit to image

```mermaid
flowchart LR
  push[Push to main] --> checks[Checks and tests]
  checks --> build[Build image]
  build --> smoke[Start the image once and probe it]
  smoke --> publish[Publish: commit tag and main tag]
```

Each service repository publishes its own image after its own checks pass. Publishing changes no running service.

| Repository | Image | Probed before publishing |
| --- | --- | --- |
| `domed-account` | `ghcr.io/talosaether/domed-account` | Migrates a throwaway database, health answers `200`, the key set holds one Ed25519 key, a request for another host gets `400`, does not run as root |
| `domed-gate` | `ghcr.io/talosaether/domed-gate` | Liveness answers `200`, readiness answers `503` with no keys, does not run as root |

## From image to environment

The game's repository owns deployment. Its deploy takes the game's own images and, when the environment is armed, the account and gate images. What each side owes the other is the [Deploy interface](../interfaces/deploy.md). Only the sandbox can be armed today.

!!! note "Planned, not yet built"
    The deploy is to look up the newest published account and gate images when it runs, and start them by digest. No person or agent carries a digest from one repository to another. A deploy can pin an older digest for one run to roll back.

## Not yet on this site

- The game's own build and deploy pipeline in detail.
- How machines are provisioned.
- Backup and restore.
