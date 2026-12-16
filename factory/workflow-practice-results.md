# A6 · Workflow practice results

**All four Toy stages passed on 16 December 2026.** This was an assisted rehearsal. From the Stage 3 assignment through the Stage 4 final report the three seats continued without human messages or approvals. The [integrated runbook](integrated-toy.md) describes the setup. This record is separate from [Aaditya's earlier sample-seat rehearsal](../infrastructure/infrastructure-test-results.md). No graded task was sent. Blank observations mean unmeasured.

## Preparation evidence

| Check | Finding | Limit |
| --- | --- | --- |
| Source review | Read the participant guide and all three official Toy mandates from the supplied checkout at `7b5023c`. Used only the Stage 1 Toy spec for the observer examples. | Later-stage behavior remains untested. |
| Offline preparation | `python -B -m unittest discover -s factory -v` passed 14 tests after adding the read-only seat status checks. The five infrastructure tests also passed in the private snapshot. | Exercises headers, qualified addresses, model restrictions, instruction comparisons, report checks, duplicate dispatch safety, room-specific permissions, pending runtime settings and the OpenCode 2 usage format. |
| Organizer mandate checks | The organizer's mandate check found six missing headers in the source templates as intended. It found zero issues in the configured practice texts for both Toy and the graded track. | The full offline check still needs genuine result files and the room export. Vocabulary screening cannot prove genericity. |
| Accessible tools | BAND 0.6.3, private OpenCode 1.19.6, WSL2 Ubuntu, Linux Docker 29.1.3 and Chromium 153 launched. The release matched all 54 hashes. | Docker is available inside WSL. The global OpenCode 2 installation stays unchanged. |
| Model trial | The free MiMo route completed the generic SQL task in 41.14 s, with a failing check followed by a passing one. Input 4,036, output 632 and cache reads 22,784. Runtime reported USD 0. | A single benchmark cannot predict three-seat throughput or provider billing. |
| Official isolated baseline | The untouched organizer scaffold reported two passes, six failures and no claim, exactly as expected. | This validates the test setup only. |
| WSL stress checks | All eight checks passed, including command failure, short timeout, bad Docker build, resource limits, internal network, no default route, health and restart. | The restart check ran on the organizer scaffold. |
| Seat readiness | Three runtime probes succeeded. BAND returned each installed mandate unchanged apart from Windows line endings. All three templates used `opencode/mimo-v2.6-flash-free` and the same private checkout. The Coordinator created the room and added both peers. | These observations precede actual delegation. |

## Paper walkthrough

These are reasoning checks of the protocol, separate from observed seat behavior.

| Scenario | Expected decision |
| --- | --- |
| A worker receives parts 1 and 3 of 3 | Request part 2 once. Assemble in order. No early work and no second job on replay. |
| Stage 1 Toy reset to 41, two valid increments, second read shows 42 | The written expectation is 43. Reject with the observed sequence, reproduce and retain the case. Require a new full revision and independent replay before acceptance. This is a hypothetical defect. |
| Delayed verdict for the previous commit | Ignore the obsolete verdict. Keep the new commit frozen until matching review arrives. |
| No browser or unavailable check environment | Report the missing capability. Halt both seats before any reassignment. No stage claim based on incomplete verification. |
| Same failure persists after both initial repairs | Reassess once. If a materially different approach is unavailable, stop. Never open the next specification on failure. |

## Live attempt register

Use [the rehearsal plan](toy-practice.md). For each attempt record the date, configuration reference, three mandate hashes, actual handles, runtime and model per seat, revision history, room evidence and report locations. Keep raw artifacts private during preparation. Add rows rather than overwriting failed attempts.

| Attempt | Scope | Configuration and evidence | Outcome | Change for next attempt |
| --- | --- | --- | --- | --- |
| Integrated 1 | Stages 1–4 authorized | Original practice texts and receipt preserved privately | Stopped manually during Stage 1 before any handoff or commit. The Coordinator repeatedly sent a non-null cursor to the optional BAND ProgressRead tool. | Remove optional progress lookups from the workflow. Direct the Coordinator to send the full assignment immediately after the required checks. |
| Integrated 2 | Stages 1–4 in order | Fresh room, updated and reverified mandates, initially empty checkout | Assisted practice. File-based delivery was refused. The operator sent a delivery correction, interrupted a stalled turn and requested repair of quote loss. | Use inline argument lists and check delivered text. Repeat unassisted in a fresh room before freezing. |

### First handoff in integrated attempt 2

On 16 December the Coordinator's first inline assignment reached both peers at 14:13:53 UTC. The Implementer and Reviewer replied with real mentions at 14:14:40 and 14:14:50. The original task matched exactly. The specification lost the double quotes in four table lines even though both peers acknowledged receipt. The Coordinator sent a correction to both at 14:18:17. All original specification lines were present across those messages. This was a repaired delivery. The next attempt must deliver the complete text before work starts.

The first private usage snapshot at 14:20:26 UTC confirmed the selected free MiMo model for each seat. The runtime reported USD 0 for those records. Two steps were still in progress. The snapshot excludes the interrupted first room and is not a final cost measurement.

During diagnosis the Coordinator attempted to inspect environment variables and workspace locations. Keep the room private and review tool output for sensitive information. Future practice dispatches explicitly prohibit environment and account inspection. Restrict host access independently of prompts.

### Transition to Stage 2 and model recovery

The Coordinator posted FINAL for Stage 1 at 20:12:24 IST, then sent Stage 2 at 20:14:50 IST. The Stage 2 handoff contained the unchanged specification and mentions for both seats. Both acknowledged the Stage 1 base. The Implementer began editing only the copied Stage 2 folder.

A later model turn stopped emitting events. The first retry used the same model because the session export lacked an error. The OpenCode log subsequently confirmed the free usage limit for both stalled calls. The operator saved the previous usage, checked the free OpenRouter route on a disposable coding task, and ran BAND's runtime probe. At 20:33 IST the operator switched all three practice seats to global OpenCode 2 with `openrouter/nvidia/nemotron-3.5-super-vl:free` and resumed the existing assignment. The Implementer produced tool results on the new route and the first OpenCode 2 usage snapshot reported USD 0. The two other seats still awaited a new turn at that snapshot.

The Implementer committed Stage 2 and posted READY to both seats. The READY message carried the full revision but omitted lines from the Stage 2 specification. The Coordinator and Reviewer then received OpenRouter's daily free-model limit. An operator-only isolated diagnostic passed all 12 cumulative checks at the Stage 2 commit.

The free Groq account authenticated. A disposable GPT-OSS 20B task produced the correct file but timed out before it completed the turn. BAND's startup probe succeeded. The resumed Implementer then requested 21,474 tokens and Groq rejected it against the 8,000-token-per-minute allowance. Groq's Qwen route also rejected the disposable tool-use prompt at its 7,000-token allowance. Successful short tool probes are insufficient to establish capacity for the complete room context.

On the confirmed free Google AI Studio project, Gemini 3.5 Flash-Lite returned repeated service-unavailable responses and the Gemini 2.5 Flash-Lite route returned an availability error. Gemini 3 Flash Preview passed the disposable coding check and BAND startup probe. The resumed BAND turn returned HTTP 503. A later disposable probe returned HTTP 429. A separate DeepSeek Flash free route timed out after 180 seconds without completing a step.

### Stage 2 permission diagnosis

Native GitHub Copilot Auto completed a file and test exercise in a separate BAND room. The operator moved all three practice seats from OpenCode to the Copilot SDK. The Implementer's replacement READY still omitted specification lines. The operator supplied the original assignment and specification to the Reviewer.

The active Copilot threads had no explicit approval policy. BAND recorded interactive mode and manual permissions. The Reviewer requested separate approvals for reads, Git, tests and the isolated check, including two requests for the same WSL command in one turn. The operator allowed scoped checks and declined a mistyped path outside the workspace. The Coordinator also escalated requests to the human. This attempt cannot demonstrate autonomy. A successful tool probe must include absence of permission requests and human replies.

The Reviewer's own isolated run completed at 17:19:21 UTC. The private report is `checks/20261216T171856-2-isolated-1021/report.json`. It recorded 8 Stage 1 and 4 Stage 2 passes in about 23 seconds. WSL verified the 54 release files and the report against HEAD. Windows Python computed a different suite digest because the harness sorts paths using platform ordering. A diagnostic using POSIX ordering on the same bytes matched the report. Use the WSL verifier for WSL runs.

### Room settings and Stage 3 handoff

The operator cancelled an obsolete approval question and saved a temporary Copilot `approve-all` override for the three existing practice threads. This allowed shell commands as the Windows user. BAND grants and other rooms were unchanged. The Coordinator initially still had generation 8 running with 9 requested. The Implementer had 8 running with 10 requested. The operator reloaded the three room sessions and confirmed matching generations for all seats. The operator woke the interrupted Coordinator at 17:30:26 UTC. This remains an assisted attempt.

At 17:30:57 UTC the Coordinator assigned Stage 3 to both seats and identified Stage 2 as accepted and frozen. Record that statement separately from the protocol's expected standalone FINAL.

The Implementer initially described itself as Coordinator, then acknowledged the correct role and scope at 17:31:25 UTC. Both the assignment and the Implementer's READY carried the complete Stage 3 specification verbatim. The Implementer reproduced intermittent local failures, increased the HTTP server's connection queue to 64 and added a regression that starts 20 clients together, repeating three times each from 0 and 7. The Implementer committed only `stage-3/`. The Reviewer accepted the commit at 17:40:28 UTC. The Coordinator verified the same isolated report at 17:40:51 UTC.

### Stage 4 and the final audit

At 17:41:23 UTC the Coordinator delivered the complete Stage 4 specification to both seats. The Implementer committed the chosen-amount changes in `stage-4/` only. The first READY stopped midway through a line. The Coordinator and Reviewer both requested the missing text. The Implementer sent a supplement and continuation without human input. The assignment contained the exact specification, but 13 of its 19 nonblank lines did not appear verbatim in the combined Implementer handoff. This failed our literal handoff requirement.

The Reviewer reported 15, 26, 27 and 30 passing local tests in the respective stage folders, plus three extra runs of the weighted concurrency test. The isolated run reported 8, 4, 2 and 10 passing checks. The Reviewer accepted at 17:52:16 UTC. The Coordinator posted FINAL at 17:52:45 UTC, or 23:22:45 IST.

From Stage 3 ASSIGN through the final seat turns, the BAND CLI returned 29 text messages and 98 tool calls. There were zero human text messages, permission notices, `permission_request` calls or `ask_user` calls. The Reviewer invoked the isolated wrapper once per remaining stage. The installed instructions matched all three saved Copilot mandates. After the seats stopped, the operator restored the previous per-room policies, verified matching runtime generations and found no pending tool requests. No global policy changed.

### Revision register

| Attempt, stage, plan | READY or FIXED commit | Reviewer evidence and verdict | Isolated claim / contiguous | Final tree ID or blocker |
| --- | --- | --- | --- | --- |
| 2, Stage 1, plan 1 | `075ff8aa4b02d6c378a37cebe18b39e12306d2e1` | Implementer authored the commit. Reviewer posted ACCEPT at 14:37:57 UTC after independent probes and the isolated run. The report validator confirmed the current SHA. | 8/8, claim 1, contiguous 1 | `411018bf30efc3350714c27b38a55edc68566743` |
| 2, Stage 2, plan 1 | `35326229d13c41d3a91fae8a46f8ea83df0dff1b` | Reviewer posted ACCEPT at 17:22:47 UTC after running unit tests and the isolated check with operator assistance. Stage 1 tree unchanged. | 12/12, claim 2, contiguous 2 | `c905d59274b77bf0944ccfa560e936561e43cc4f`. Coordinator confirmed the freeze in the Stage 3 assignment. |
| 2, Stage 3, plan 1 | `01a28254a7b281c7603b15466ceda6f852f0061a` | Reviewer ACCEPT. Both earlier tree IDs match. Private report in `checks/20261216T173919-3-isolated-1006/`. | 14/14, claim 3, contiguous 3 | `b9d9f331a347abecd6e31593284d23e24bdf7b6f` |
| 2, Stage 4, plan 1 | `23091de7e175b2865ba7a7cb708c61142dae40cc` | Reviewer ACCEPT and Coordinator FINAL. Private report in `checks/20261216T175046-4-isolated-1027/`. | 24/24, claim 4, contiguous 4 | `1683fa81e5f00e40a202697e8194c65e4e95eb5a` |

### Local verification after the final report

Paths below are relative to `factory/.practice/infrastructure/.local/band-work/`. Keep them private.

- The agent checkout `toy-result/` remained clean with four Implementer commits. Each original stage tree still matches the final checkout. The separate WSL command `bash toy.sh all isolated` verified the claim chain through 4 at the final commit. The summary is `checks/20261216T175432-all-isolated-1344/summary.json`. Each folder claimed its own stage with 100% of the applicable suites.
- The original offline packaging check lacked the two participant documents, mandates and full BAND download. The private clone `clones/rehearsal-23091de-dca860/` preserves all four commits. It also contains uncommitted copies of the exact final Copilot mandates and a WSL usage report. The official collector counted zero supported sessions. It cannot measure this OpenCode and Copilot run. Total tokens and spend remain unknown.
- The clone passed mandate checks. The offline check still needs participant-written `README.md`, `FACTORY.md` and the unmodified [full BAND download](../starfield-buildathon-2026/docs/participant-guide.md#record-the-room) as `room.json`. CLI messages cannot replace the download. No practice files were published.

## Integrated rehearsal scorecard

| Measure | How to count | Target | Observed |
| --- | --- | --- | --- |
| Human intervention | Human inputs after the authorized dispatch, including hints and approvals | 0 | Attempt 2 required delivery corrections, provider changes, a replacement handoff and permissions. |
| Reciprocal delivery | Distinct seats active, actual addressed replies in both directions and offline gate result | 3 active seats, reciprocal exchange and gate pass | All three active. Reciprocal replies observed. Full export and offline gate still pending. |
| Handoff completeness | Complete delegated and review packets divided by all such packets | 100% | Stage 1 needed correction. Stages 2 and 4 had incomplete READY text. Stage 3 ASSIGN and READY both reproduced the specification. |
| Independent evidence | Verified obligations divided by applicable obligations per accepted revision | 100%, including independent probes | — |
| Repairs | Rejections matched to a retained regression, new commit and independent recheck | Every resolved defect traceable, or unobserved if none | — |
| Conflicts and duplicate work | Concurrent writers, overlapping official checks, stale verdicts acted on and repeated assignments executed | 0 | — |
| Communication failure | Unresolved missing parts, retries that loop and silent stalls | 0 | — |
| Sequentiality | Early material access, edits to frozen folders and missing predecessor claims | 0 | — |
| Provenance | Agent commits under stage folders traceable to room work | All, no rewritten history | Four Implementer commits. Frozen trees matched in a fresh local clone. Full export audit remains open. |
| Timing | Last seat message minus first seat message, check duration and waiting intervals | Record observed values | Stage 3 ASSIGN to Stage 4 FINAL took 21 min 48 s. The whole-run span requires the full export. |
| Usage and costs | Link Aaditya's measured provider and runtime records | Measured or explicitly unavailable | Partial OpenCode snapshots only. Full provider cost unavailable. |

## Limits and decision

BAND delivery and resumption depend on actual seat availability. Mandates cannot wake a disconnected seat or enforce a wall-clock timeout. A dead room requires a failed practice record. Assess long-message splitting, local command access, the conservative acceptance policy and repair budget before freezing. Use another practice attempt to test any change.

**Further rehearsal required before a graded run.** Start with an isolated execution account, a clean room, empty memory and a fresh checkout. Recheck the actual mandate versions and matching runtime generations before dispatch. Verify full handoffs and separate stage reports throughout without any approvals or operator recovery. Successful Toy checks cannot predict held-back results.
