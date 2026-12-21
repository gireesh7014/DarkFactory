# Dark Factory · Exposure

**Dark Factory Hackathon 2026** &nbsp;·&nbsp; Starfield Labs × BAND &nbsp;·&nbsp; Gireesh Mishra & Aaditya

Three coding agents in one BAND Desktop room built **Exposure**, a service that helps operations teams decide what to patch when maintenance time is limited. The agents delivered four independently runnable versions. This repository contains the factory, its Toy rehearsal and all four Exposure builds.

**[Try the dashboard](#quick-start) · [Follow a repair](#a-bug-the-reviewer-caught) · [See results](#verified-results) · [Open the submission repository](https://github.com/gireesh7014/DarkFactory-Exposure)**

[![Exposure dashboard on day 6 showing four open advisories across catalog, checkout, gateway and inbox](factory/assets/exposure-dashboard.png)](factory/dashboard-demo.md)

*Stage 4 running locally with synthetic data. [Reproduce this view](factory/dashboard-demo.md) or [browse the four stage folders](factory/exposure/).*

## What Exposure does

A scanner reports what is running. An advisory names affected versions. Operations has a limited number of upgrade slots. Exposure connects those records to answer three questions.

- **What is exposed?** Trace affected packages to deployments, including dependencies, and see deadlines and risk on the dashboard.
- **What can we patch today?** Rank eligible upgrades against maintenance windows, freezes, dependencies and available slots.
- **What did we know then?** Compare `as_of=6&known=6` with `as_of=6&known=20`. Both describe day 6. The second includes evidence that arrived up to day 20.

## Quick start

You need Git and a running Docker daemon. On Windows, use WSL2 for the Bash examples. The application runs without a BAND account or model key.

```bash
git clone https://github.com/gireesh7014/DarkFactory.git
cd DarkFactory
```

**For a populated dashboard**, follow the [sample fleet walkthrough](factory/dashboard-demo.md). It starts a disposable container and creates four fictional deployments. Switch between `wren` and `plain` to filter the table, then compare day 4 with day 6.

**For an empty service with persistent storage**, run these commands from the repository root.

```bash
docker build -t exposure-stage-4 factory/exposure/stage-4
docker run --rm -p 127.0.0.1:8080:8080 -v exposure-stage-4-data:/data exposure-stage-4
```

Open [health](http://127.0.0.1:8080/health) and look for `{"status":"ok"}`. The [dashboard](http://127.0.0.1:8080/dashboard) needs the operations token configured when a fleet is loaded. Press Ctrl+C to stop the service. The named volume keeps its SQLite database. Use a different volume for each stage.

## How the factory works

The team dispatched one specification per stage. The Coordinator sent the full assignment to both peers. While the Implementer built the service, the Reviewer derived independent checks from the specification. The mandates assigned all edits to the Implementer to prevent file conflicts.

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant I as Implementer
    participant R as Reviewer
    C->>I: Assign the stage and its scope
    C->>R: Share the same specification
    par Build
        I->>I: Implement and run local tests
    and Plan review
        R->>R: Derive independent checks
    end
    I->>R: READY with a commit
    loop For each rejected revision
        R->>I: REJECT with a reproducible failure
        I->>R: FIXED with a new commit and regression test
    end
    R->>C: ACCEPT the verified commit
    C->>C: Record FINAL and freeze the folder
```

The [generic mandates](factory/mandates/) define each seat’s responsibilities. The [installed mandates](https://github.com/gireesh7014/DarkFactory-Exposure/tree/main/mandates) record the exact settings used in the room. The [communication protocol](factory/communication-protocol.md) explains how seats handle missing messages, duplicate assignments and conflicting revisions.

### A bug the Reviewer caught

A scan taken on **day 6** arrived on **day 20**. The service counted from the arrival date and set the fix deadline to day 110. The correct deadline was **day 96**. All 27 local tests had passed.

The Reviewer rejected [the candidate](https://github.com/gireesh7014/DarkFactory-Exposure/commit/00137de6c7eee09dedfc0d4cc77e0fdf09a1e873). The Implementer [replayed the deployment’s events in date order and added a regression test](https://github.com/gireesh7014/DarkFactory-Exposure/commit/203a6a6532740878e1fad2745d993add294a0505). The Reviewer checked the new revision before the Coordinator froze Stage 4. Download the [room export](https://github.com/gireesh7014/DarkFactory-Exposure/blob/main/room.json) and search for `REJECT stage 4` to follow both repairs.

## Verified results

Each folder has its own Dockerfile, source, tests and startup guide. The counts below are **cumulative published checks** from the organizer’s isolated harness.

| Build | What changed | Accepted commit | BAND review | Fresh clones |
| --- | --- | --- | ---: | ---: |
| [Stage 1](factory/exposure/stage-1/RUN.md) | Fleet records, advisories, scans and daily patch plans | [`30f9702`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/30f97026820102d3a889a278b68ec608d7da9cd2) | 8/8 | 8/8 |
| [Stage 2](factory/exposure/stage-2/RUN.md) | Four package ecosystems, shared upgrade slots and the dashboard | [`9a2f3f5`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/9a2f3f544d7c3aeb5911e1db82a035991faef50c) | 20/20 | 20/20 |
| [Stage 3](factory/exposure/stage-3/RUN.md) | Dependencies, exposure paths and historical queries | [`766a3ee`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/766a3eedeed40fb56a398649aa1471b785cd262b) | 26/26 | 26/26 |
| [Stage 4](factory/exposure/stage-4/RUN.md) | Advisory revisions, late scans, risk acceptance and failed upgrades | [`203a6a6`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/203a6a6532740878e1fad2745d993add294a0505) | 32/32 | 31/32 |

> [!IMPORTANT]
> **Stage 4 is timing-sensitive.** Two fresh clones passed through Stage 3. A different request exceeded the one-second limit in each Stage 4 run, first `POST /acceptances` and then `GET /deployments/d021`. The original agent commits remain unchanged. The organizers determine the competition score with their full suite.

### Time, cost and autonomy

| Measure | Recorded result |
| --- | --- |
| Room duration | 1 h 59 min 55 s from the first to the last agent event |
| Collaboration | 3 seats, 4 human stage dispatches, 7 candidate commits and 3 rejections |
| Runtime | BAND Desktop with GitHub Copilot Free, model selection `auto` on all three seats |
| Cost | BAND displayed **$0.00**. The [official usage collector](https://github.com/gireesh7014/DarkFactory-Exposure/blob/main/usage.json) does not report Copilot token counts. |

During Stage 4 the operator restarted a stalled BAND service. The same room resumed without a new dispatch. The [factory record](https://github.com/gireesh7014/DarkFactory-Exposure/blob/main/FACTORY.md) describes the interruption, other operator actions and review decisions. The organizers assess how these affect autonomy.

## Technology

| Layer | Tools |
| --- | --- |
| Coordination | BAND Desktop, three seat mandates, directed messages and Git commits |
| Application | Python 3.12 standard library, threaded HTTP server and SQLite |
| Dashboard | HTML, CSS and JavaScript using the service’s HTTP API |
| Verification | Python `unittest`, Docker, Playwright, WSL2 and the organizer’s isolated harness |

## Run the checks

With Python 3.12 or later, run these commands from the root of this repository. The factory has 20 tests. The four service folders have 73 local tests in total.

```bash
(
  set -e
  python -B -m unittest discover -s factory -q
  for stage in 1 2 3 4; do
    (cd "factory/exposure/stage-$stage" && python -B -m unittest -q test_server.py)
  done
)
```

<details>
<summary><strong>Verify a fresh clone with the organizer’s harness</strong></summary>

Follow the [environment setup](starfield-buildathon-2026/docs/participant-guide.md#prepare) first. With the harness environment active, start in the root of `DarkFactory`. The result repository and check output go alongside this checkout. Choose unused destinations.

```bash
git clone https://github.com/gireesh7014/DarkFactory-Exposure.git ../DarkFactory-Exposure
cd starfield-buildathon-2026
python -m harness check ../../DarkFactory-Exposure --track exposure
python -m harness run --track exposure --repo ../../DarkFactory-Exposure --all --mode isolated --out ../../exposure-checks
```

The offline check validates packaging and room evidence. The isolated run builds and exercises each service over HTTP. Compare the highest consecutive stage with the failures in each report.

</details>

## Repository guide

| Path | What you’ll find |
| --- | --- |
| [factory/exposure/](factory/exposure/) | The four original Exposure folders preserved at the accepted revisions |
| [factory/toy-result/](factory/toy-result/) | Four unscored practice builds and their [rehearsal findings](factory/workflow-practice-results.md) |
| [factory/](factory/) | [Agent architecture](factory/architecture.md), [verification strategy](factory/verification-strategy.md), [learning guide](factory/learning-guide.md) and [setup runbook](factory/aaditya-band-runbook.md) |
| [infrastructure/](infrastructure/) | [Environment setup](infrastructure/environment-setup.md), [model trials](infrastructure/model-benchmark.md) and [evaluation guide](infrastructure/evaluation-guide.md) |
| [starfield-buildathon-2026/](starfield-buildathon-2026/) | Starfield and BAND’s [participant guide](starfield-buildathon-2026/docs/participant-guide.md), challenge specifications, harness and [release license](starfield-buildathon-2026/LICENSE) |

**For judges** · [DarkFactory-Exposure](https://github.com/gireesh7014/DarkFactory-Exposure) is the public result repository. Its root contains `README.md`, `FACTORY.md`, `mandates/`, `room.json`, `usage.json` and `stage-1/` through `stage-4/`, following the [required layout](starfield-buildathon-2026/docs/participant-guide.md#the-repository-you-submit).

## Team

| Contributor | Responsibility |
| --- | --- |
| [Gireesh Mishra](https://github.com/gireesh7014) | Agent architecture, generic mandates, task delegation, independent review and recovery |
| [Aaditya](https://github.com/Aaditya210905) | Execution environment, model evaluation, harness setup and testing infrastructure |

Built for the **Dark Factory Hackathon** organized by Starfield Labs and BAND.
