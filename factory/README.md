# BAND factory · Setup and runbooks

This package defines the Coordinator, Implementer and Reviewer roles for BAND Desktop. It includes reusable mandates, practice results and the four builds from the Exposure room. To run the application, open the [dashboard demo](dashboard-demo.md). To set up the seats for a new task, start with [Prepare a candidate](#prepare-a-candidate).

## Completed builds

| Run | Stage 1 | Stage 2 | Stage 3 | Stage 4 | Evidence |
| --- | --- | --- | --- | --- | --- |
| [Toy practice](toy-result/) | [Start](toy-result/stage-1/RUN.md) | [Start](toy-result/stage-2/RUN.md) | [Start](toy-result/stage-3/RUN.md) | [Start](toy-result/stage-4/RUN.md) | [Practice results](workflow-practice-results.md) |
| [Exposure](exposure/) | [Start](exposure/stage-1/RUN.md) | [Start](exposure/stage-2/RUN.md) | [Start](exposure/stage-3/RUN.md) | [Start](exposure/stage-4/RUN.md) | [BAND run record](https://github.com/gireesh7014/DarkFactory-Exposure/blob/main/FACTORY.md) |

The Toy folders preserve the original history through `23091de`. The Exposure folders match the accepted tree at `203a6a6`. Stage 4 passed 32/32 during BAND review and 31/32 on two fresh clones due to request timeouts. See the [verification notes](../README.md#verified-results) for details.

Use [DarkFactory-Exposure](https://github.com/gireesh7014/DarkFactory-Exposure) for the event submission. The application was built in that separate repository. Both sets of stage folders here are for browsing and local use. Keep them outside any new run.

## Reusing the workflow

The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md) governs the hackathon run. The [organizers’ Toy mandates](../starfield-buildathon-2026/challenges/toy/mandates/) were the starting point for the workflow.

Start with [Aaditya’s BAND runbook for Exposure](aaditya-band-runbook.md). It compares both Toy rehearsals, walks through the revised one-stage dispatch process and lists what to preserve for submission. Keep it with the human operator.

The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md#eligibility) describes [Toy as unscored practice](../starfield-buildathon-2026/docs/participant-guide.md#practice-on-the-toy-example). It lists no prerequisite to finish Toy or reuse its account. Aaditya can host the team's run with his own BAND and provider access. Git transfers the templates and code. It does not transfer live seats, room access, credentials or provider quotas.

1. Keep this preparation repository separate from the new result repository. Use a fresh BAND room and an empty result checkout with no saved or shared practice memory. Leave the Toy folders, history and room export here.
2. Configure three distinct seats named Coordinator, Implementer and Reviewer. Follow [Prepare a candidate](#prepare-a-candidate) with Aaditya's actual owner-qualified handles, harnesses and model IDs. Install each rendered file on the matching seat and keep an exact copy for submission.
3. Before dispatch, test reciprocal mentions, checkout access, Git commits, container and browser checks, and uninterrupted tool use on a disposable task. Check the active settings on each seat. Use an isolated environment for unattended execution. Start recording before the graded work begins.
4. The [current templates](mandates/) use **one dispatch per stage**. Wait for the Reviewer's ACCEPT and a separate Coordinator FINAL on the same revision before dispatching the next stage. Use the [stage rules](../starfield-buildathon-2026/docs/participant-guide.md#build-and-check-each-stage). The old all-at-once Toy dispatch used earlier instructions. The [installed Exposure mandates](https://github.com/gireesh7014/DarkFactory-Exposure/tree/main/mandates) show the actual settings for the four-stage run.
5. Keep the team's graded work in the fresh room and result repository. Preserve the agents' commits, download the [full graded session](../starfield-buildathon-2026/docs/participant-guide.md#record-the-room) and collect usage on the execution machine. Only the graded run's evidence belongs in the submission.

## Implementation plan and completion criteria

Each module has its own check. A document can be ready before its behavior has been demonstrated in a room.

| Module | Work product | Done when |
| --- | --- | --- |
| A1 | [Architecture](architecture.md) | Each decision, file, handoff and stop condition has an owner. Practice and graded boundaries are explicit. |
| A2 | [Coordinator](mandates/coordinator.md), [Implementer](mandates/implementer.md), [Reviewer](mandates/reviewer.md) | Each seat can operate from its mandate and room input alone. Before use, match all three headers and handles to live seats and review for genericity. |
| A3 | [Communication protocol](communication-protocol.md) | Full requirements reach both recipients. A missing part, duplicate, absent seat and stale revision each have a bounded response. |
| A4 | [Verification and repair](verification-strategy.md) | Each applicable obligation has independent evidence. A failed case can travel from rejection through a retained regression to a fresh verdict. |
| A5 | [Parallel workflow](parallel-workflow.md) | Only one writer and one official check can be active. Every seat has useful work before the first commit. Acceptance freezes the correct tree. |
| A6 | [Toy rehearsal](toy-practice.md) and [results](workflow-practice-results.md) | An independent practice and an integrated rehearsal have real room, Git and check evidence. Failures and any interventions are recorded. |
| A7 | [Documentation and presentation worksheet](submission-notes.md) | The team can write its own reproducible account from the observed run and measured costs. Final submission text and slides require actual evidence. |

## Integration sequence

1. Gireesh reviews the mandates. Aaditya supplies the actual seat details, shared absolute paths, per-seat Git identities, permissions and working check environment described in [A1](architecture.md).
2. Prepare one candidate using the instructions below. Load **only the matching complete mandate** as each seat's standing instructions. These design notes, practice examples and worksheets are for people. No background process, custom BAND plugin or additional seat is required.
3. Rehearse on Toy. Inspect real replies, full handoffs, the tested revision, preserved failures, and the final isolated report. Record the candidate and evidence in A6. Change mandates only between attempts.
4. After a successful integrated rehearsal, freeze the exact texts, roster, tools and runtime settings. Use a fresh room, empty saved/shared memory, fresh result repository and fresh check outputs for the submitted run. Do not carry over practice artifacts.

## Prepare a candidate

The files under `mandates/` deliberately begin with empty `Harness:` and `Model:` lines. **Do not dispatch with these templates.** Keep the seat display names Coordinator, Implementer and Reviewer so the mandate filenames match.

From the preparation repository root, copy [seats.example.json](seats.example.json) to `factory/seats.local.json` once. In PowerShell, use the following command.

```powershell
if (-not (Test-Path -LiteralPath factory/seats.local.json)) {
    Copy-Item -LiteralPath factory/seats.example.json -Destination factory/seats.local.json
}
```

Fill in the actual handles including `@`, harness names as shown by BAND and exact model IDs. Record effort if the runtime exposes it and provider/location for open weights. Leave inapplicable optional fields empty. Never put credentials in this file. Then generate the candidate.

```sh
python -B factory/prepare.py
```

The optional offline helper fills headers and handles in `factory/candidate/mandates/` and prints file hashes. It does not contact BAND, choose models, run checks against a service or change the result repository. Keep the local settings and candidate private. Archive each candidate with its practice evidence before generating another. Compare what is loaded in Desktop to those exact files and recheck all settings before dispatch. Only the actual instructions used belong in the eventual submission.

For manual preparation, copy all three templates, fill the same header lines, add `Effort:` and `Provider:` where applicable and replace every literal handle consistently. Keep the body unchanged. A syntactically valid header cannot prove a seat actually used that model.

Run `python -B -m unittest discover -s factory -v` from the preparation root to check the helper and integration without BAND, credentials or Docker. The [manual Toy rehearsal](toy-practice.md) is an alternative to the integrated dispatch. Use only one dispatch procedure per attempt.
