# A6 · Workflow practice results

**Status — live integrated Toy practice started on 16 December 2026.** The [integrated runbook](integrated-toy.md) describes the setup. This record is separate from [Aaditya's earlier sample-seat rehearsal](../infrastructure/infrastructure-test-results.md). No graded task was sent. Blank observations mean unmeasured.

## Preparation evidence

| Check | Finding | Limit |
| --- | --- | --- |
| Source review | Read the participant guide and all three official Toy mandates from the supplied checkout at `7b5023c`. Used only the Stage 1 Toy spec for the observer examples. | Later-stage behavior remains untested. |
| Offline preparation | `python -B -m unittest discover -s factory -v` ran twelve tests. The five infrastructure tests also passed in the private snapshot. | Exercises headers, qualified addresses, model restrictions, instruction comparisons, report checks, duplicate dispatch safety and the OpenCode 2 usage format. |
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

The Implementer committed Stage 2 and posted READY to both seats. The READY message carried the full revision but omitted lines from the Stage 2 specification. The Coordinator and Reviewer then received OpenRouter's daily free-model limit. An operator-only isolated diagnostic passed all 12 cumulative checks at the Stage 2 commit. The team still needs the complete review handoff and the Reviewer's independent verdict.

The free Groq account authenticated. A disposable GPT-OSS 20B task produced the correct file but timed out before it completed the turn. BAND's startup probe succeeded. The resumed Implementer then requested 21,474 tokens and Groq rejected it against the 8,000-token-per-minute allowance. Groq's Qwen route also rejected the disposable tool-use prompt at its 7,000-token allowance. Successful short tool probes are insufficient to establish capacity for the complete room context.

For each stage and repair, copy a row. Use the actual full commit ID and record an explicit reason if a check was not reached.

| Attempt, stage, plan | READY or FIXED commit | Reviewer evidence and verdict | Isolated claim / contiguous | Final tree ID or blocker |
| --- | --- | --- | --- | --- |
| 2, Stage 1, plan 1 | `075ff8aa4b02d6c378a37cebe18b39e12306d2e1` | Implementer authored the commit. Reviewer posted ACCEPT at 14:37:57 UTC after independent probes and the isolated run. The report validator confirmed the current SHA. | 8/8, claim 1, contiguous 1 | `411018bf30efc3350714c27b38a55edc68566743` |
| 2, Stage 2, plan 1 | `35326229d13c41d3a91fae8a46f8ea83df0dff1b` | Implementer authored the commit. Operator-only diagnostic passed. Reviewer hit OpenRouter's daily limit before giving a verdict. | 12/12, claim 2, contiguous 2 in the diagnostic | Complete READY and independent review pending. |

## Integrated rehearsal scorecard

| Measure | How to count | Target | Observed |
| --- | --- | --- | --- |
| Human intervention | Human inputs after the authorized dispatch, including hints and approvals | 0 | Attempt 2 required delivery corrections and a Stage 2 provider recovery. |
| Reciprocal delivery | Distinct seats active, actual addressed replies in both directions and offline gate result | 3 active seats, reciprocal exchange and gate pass | All three active. Reciprocal replies observed. Full export and offline gate still pending. |
| Handoff completeness | Complete delegated and review packets divided by all such packets | 100% | Stage 1 needed correction. Checked the Stage 2 specification against the delivered text and found no changes. |
| Independent evidence | Verified obligations divided by applicable obligations per accepted revision | 100%, including independent probes | — |
| Repairs | Rejections matched to a retained regression, new commit and independent recheck | Every resolved defect traceable, or unobserved if none | — |
| Conflicts and duplicate work | Concurrent writers, overlapping official checks, stale verdicts acted on and repeated assignments executed | 0 | — |
| Communication failure | Unresolved missing parts, retries that loop and silent stalls | 0 | — |
| Sequentiality | Early material access, edits to frozen folders and missing predecessor claims | 0 | — |
| Provenance | Agent commits under stage folders traceable to room work | All, no rewritten history | — |
| Timing | Last seat message minus first seat message, check duration and waiting intervals | Record observed values | — |
| Usage and costs | Link Aaditya's measured provider and runtime records | Measured or explicitly unavailable | — |

## Limits and decision

BAND delivery and resumption depend on actual seat availability. Mandates cannot wake a disconnected seat or enforce a wall-clock timeout. A dead room requires a failed practice record. Assess long-message splitting, local command access, the conservative acceptance policy and repair budget before freezing. Use another practice attempt to test any change.

**Release decision pending.** Freeze only after a satisfactory integrated run with the actual seat configuration. Successful Toy checks cannot predict held-back results.
