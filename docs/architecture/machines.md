---
status: draft
sources:
  - repo: talosaether/domed
    path: infra/staging
    commit: 0ee08405
  - repo: talosaether/domed
    path: deploy/plygrnd/cloud-init.yml
    commit: 0ee08405
  - repo: talosaether/domed
    path: deploy/ops/cloud-init.yml
    commit: 0ee08405
  - repo: talosaether/domed
    path: deploy/fleet
    commit: 0ee08405
  - repo: talosaether/domed
    path: docs/plygrnd-sandbox.md
    commit: 0ee08405
---

# The machines

Status: `draft`

Each environment runs on one rented virtual machine. This page says how a machine is made, what keeps it as it should be, and what is lost when it is replaced.

Setting up a machine and deploying to it are separate jobs. Setup makes an empty machine that can run containers. A [deploy](delivery.md) puts Domed on it.

## The three machines

| Machine | Runs | How it is made |
| --- | --- | --- |
| Sandbox | The game, the tile pool, and the account services when armed | By hand, from a first-boot file and written steps |
| Staging | The game | By OpenTofu, from files in the game's repository |
| Operations | Monitoring of all three, and no part of the game | By hand, from its own first-boot file |

The sandbox and staging are meant to be the same size and run the same system. The sandbox's measurements are used to judge what goes to staging, and a different machine would give different numbers.

Production has no machine yet.

## What setup puts on a machine

A first-boot script runs once, when the machine first starts:

- Swap space, so running short of memory slows the machine down before anything is stopped.
- Docker, which runs everything else.
- An empty directory for the deploy to fill.

A firewall lets in SSH and web traffic only. On staging it stands in front of the machine, and on the other two it is on the machine itself. The game server, the web client and the monitoring exporters publish no port of their own, so the TLS front is the only way to them.

Setup leaves no password for the image registry on the machine. Each deploy brings a short-lived one and removes it.

## What each deploy puts right

A first-boot script never runs again, so it cannot correct a machine that is already running. Each deploy therefore checks some of the machine's own settings and corrects them:

| Setting | Machines | Why |
| --- | --- | --- |
| Security updates install at one fixed time of day | All | Installing them slows a small machine for several minutes. At a known time, nobody mistakes that for a fault in the game |
| How much the disk reads ahead | Sandbox, staging | The system's default reads far more than a small machine has room to keep |
| How the kernel chooses which memory to give up | Sandbox, staging | The default made both machines swap constantly |

A deploy to the sandbox or to operations also restarts the machine when an installed update needs it. Staging is restarted only when someone asks for it. Moving staging's Docker to a named version is a separate job too, and containers keep running through it.

Every deploy ends by recording what the machine runs: the versions of the system, the kernel and Docker, and the game's image and commit. That record is the `tuple` in a [measurement](delivery.md#the-measurement-record).

## Making a staging machine

OpenTofu makes the machine, a fixed public address, and the firewall. The address outlives the machine, so a replacement is found at the same place.

These stay outside it:

- The DNS record, which is made by hand and points at the fixed address.
- The name and address settings the deploy reads.
- The machine's SSH identity, which is new each time and has to be recorded again.
- Every secret. None is in the files.

!!! warning "Not ready to follow"
    The written steps for a new staging machine do not yet reach a working deploy. Tickets are open in the game's repository. Check them before replacing staging.

## Replacing the sandbox

The order matters. The old machine stays until the new one has proved itself, because it is the way back.

1. Create the new machine from the first-boot file, with the same system image as staging.
2. Check that first boot finished: Docker is there, the swap space is on, and the memory is what was asked for. If not, destroy it and start again.
3. Install the waiting updates and restart, so its kernel matches staging's.
4. Move the fixed address to the new machine.
5. Read the machine's SSH identity through both of its addresses and on the machine itself. All three must agree.
6. Clear the recorded identity and deploy once. This is the only deploy that should accept an identity it has not seen.
7. Record the identity from step 5 and deploy again. This deploy checks it.
8. Destroy the old machine.
9. Update the written record of the machine in the game's repository.

## What is lost with a machine

Everything that lives in an environment lives on its machine's disk:

| Lost | Then |
| --- | --- |
| The event log, and with it the world | The next deploy starts a new world |
| The accounts, if the environment was ever armed | Everyone registers again |
| The certificate | The TLS front orders a new one |
| The map tiles, where there is a tile pool | They are fetched again as players ask for them |

Copies the staging deploy makes of the event log are on the same disk and go with it. The staging world is disposable by decision.

## What is behind

- **Size.** The sandbox and staging were both given more memory, and the setup files still name the smaller size. Follow the machines, not the files, until that is fixed.
- **One way to make them all.** Making every machine from one recorded list of versions is planned and not built.
- **OpenTofu's own record** of what it made is not kept anywhere shared yet. Moving it is planned.

## What this draft rests on

It was written from the game's setup files, scripts and runbook. The scripts' own tests pass. The memory sizes were read from the latest sandbox deploy. No machine was made, changed or logged in to for this page, and the steps above were not followed to check them.

## Not yet on this site

- Backup and restore.
- How the operations machine watches the others.
