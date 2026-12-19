# Dark Factory execution environment

This is Aaditya's preparation workspace. Toy and Exposure have separate private repositories. Keep credentials in the provider login flow and private evidence in ignored `.local/`. Start PowerShell in this directory. The parent repository must include the organizer's `starfield-buildathon-2026/` release.

**19 December 2026.** See [BAND handoff repairs and rehearsal evidence](handoff-recovery.md) for the current execution checks, interrupted runs and remaining limits. The older Toy score below belongs to a different room.

**Exposure, 17 December 2026.** [DF02 results and next steps](df02-results.md) include the room evidence, model usage, two isolated reports, presentation and video. The Coordinator stopped at Stage 1. Preserve this room and checkout. The team has no acceptance for the repair. See the [preparation plan](exposure-plan.md) and [operator notes](exposure-run.md).

**Verified on 16 December 2026.** The private Toy clone at `0508bfa` passed the official offline checker, all four isolated stages and the separate API and browser smoke checks. The original full BAND export matched the saved room and all four reviewed revisions. See [clean-clone results](infrastructure-test-results.md#clean-clone-validation-on-16-december) and [usage](execution-and-metrics.md). The three workers are stopped. Quota recovery and a late Stage 4 handoff still need attention in the next autonomous rehearsal.

## Start here

| Need | Procedure |
|---|---|
| Understand the whole rehearsal, why each tool was used and what went wrong | [Aaditya’s walkthrough](aaditya-walkthrough.md) |
| See the module acceptance tests | [Implementation plan](PLAN.md) |
| Set up Windows, BAND, OpenCode, Docker and WSL2 | [Machine setup](environment-setup.md) |
| Compare free hosted routes and limits | [Model trials](model-benchmark.md) |
| Provision the sample seats or recover a practice runtime | [Workspace](workspace-setup.md) |
| Run and interpret official checks | [Evaluation](evaluation-guide.md) |
| See what passed and where intervention was needed | [Measured results](infrastructure-test-results.md) |
| Rehearse the room download, packaging and clean clone | [Rehearsal](submission-rehearsal.md) |
| Account for OpenCode and archive the evidence | [Usage](execution-and-metrics.md) |

## Check an existing installation

```powershell
python -B bootstrap.py
python -B -m unittest -v test_infrastructure
band list
band room list
git -C .local/band-work/toy-result log -6 --oneline
wsl -d Ubuntu --exec bash toy.sh check
```

The commands above refer to the original Toy rehearsal. Do not replay delivered tasks. A failed offline check is expected until the complete room and other required files are present. Review the current HEAD and the independent verdict before opening another spec.

## Handoff to Gireesh

The replaceable pieces are the three owner instructions and their model headers. Gireesh owns mandate content, role design and verification strategy. Copy his approved instructions into a new practice environment and install them through BAND, then compare the installed text and settings. The sample-only switch script deliberately refuses modified mandate bodies. Keep the same WSL, Docker, release verification and reporting tools. Run the combined setup on a new Toy checkout before freezing any configuration.

This practice run used operator recovery. Keep its room, history, screenshots, usage and generated notes private. Use a separate empty workspace, fresh room and clean seat memory for the scored run. The team writes its own entry documents. No publishing or submission is automated here.
