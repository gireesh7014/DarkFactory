# Exposure DF02 results

**17 December 2026, India time.** The agents produced a Stage 1 API. The Coordinator stopped the room before acceptance. The team never opened Stages 2 through 4. Both Stage 1 revisions passed the eight shipped checks. The organizers have additional tests and determine which stages count. This is a private engineering record.

## Where the work went

The [initial dispatch](.local/runs/df02/dispatch-1.txt) and all three [configured mandates](.local/runs/df02/mandates/) direct the agents to use room messages and skip task boards. This explains the empty BAND **Work** tab. Open **Chat** in **Dark Factory - Exposure df02** to see the handoffs. The Implementer committed the [service and tests](.local/runs/df02/band-work/result/stage-1/) to a separate Git repository. The [startup instructions](.local/runs/df02/band-work/result/stage-1/RUN.md) belong to the agents. Stage 1 provides an HTTP API. There is no Stage 2 user interface.

| Module | Completion criterion | Evidence and outcome |
| --- | --- | --- |
| Host | Verify the official files, Docker bridge and isolated runner | Verified 54 manifest entries. The isolated harness ran twice against different revisions. |
| Runtime | Verify three seats and fallback on quota errors | All three ran OpenCode 2.5.1 and switched providers twice. No human approval or follow-up appeared in the room. |
| Practice | Rehearse the complete final workflow without intervention | Partial. The earlier [Toy rehearsal](infrastructure-test-results.md) reached 24/24 with recovery. The revised trial passed Stage 1 checks but failed strict message validation. The new packet helper had an offline test before DF02. |
| Room | Check fresh identities, empty history and full handoffs | One human dispatch. Three agents exchanged 30 texts with reciprocal mentions across all three pairs. Both peers received the multipart assignment, candidate and repair. |
| Delivery | Match reviewed commit, isolated report, ACCEPT and separate FINAL | Blocked. Two Implementer commits, no ACCEPT or FINAL. One dispatch receipt. |
| Packaging | Preserve authentic evidence, check the package and test a fresh public clone | Partial. Export, exact mandates, usage, local clone and media are available. The official offline checker reports two missing team documents. No public clone, publication or submission. |

## Why the room stopped

| IST | Recorded event |
| --- | --- |
| 00:20:11 | The operator sent Stage 1 once. Later stages depended on a completed review of the previous folder. |
| 00:38:04 | Implementer DF02 committed `1ec67a4` and sent the full handoff to both peers. |
| 00:44:41–00:45:02 | Reviewer DF02 ran the [isolated Stage 1 suite](.local/runs/df02/band-work/checks/20261216T191438-1-isolated-444/report.json). All eight passed. |
| 00:47:11 | The Reviewer rejected the commit. The initial note lacked a reproducible failure. A second message described passing checks. |
| 00:51:27–00:52:09 | The Reviewer invoked a previous-stage approval requirement during Stage 1. After the Implementer asked for examples, the Reviewer sent only the Implementer two reported issues concerning package and team ID validation. |
| 00:53:10–00:53:35 | The Coordinator issued HOLD and then BLOCKED. It lacked the defect details, and the checkout had changes. |
| 00:54:54–00:55:12 | The Implementer committed `89423b8` for team ID validation and sent FIXED after the hold. No room review verified either reported problem on this revision. |
| 00:56:14 | The Coordinator maintained the hold. No replacement assignment had cleared it. The checkout still contained an untracked Python cache. |

The original operator waited for plain `BLOCKED` and missed the bold marker. The operator wait was stopped without another room message. I added detection for formatted blockers in [band_run.py](band_run.py) after the run. Offline replay now stops on the original export. All 16 infrastructure tests and 14 tests on a disposable copy of the factory tools passed. No agent files, mandates or room history changed as part of this fix.

The strict checker also interpreted Coordinator status text starting with READY as another candidate. [protocol_review.py](protocol_review.py) is an offline diagnostic only. No message was removed from the export or used to waive review. For a future Toy rehearsal, test role-specific headers, a rejection addressed to both peers with a reproducible example, a hold arriving during a repair, and prevention of untracked test caches. Gireesh owns any mandate changes.

## What the checks prove

I verified the service separately on a [clean local clone](.local/runs/df02/diagnostic/fresh-clone/) of `89423b8e5833dd841c6f6309ae7ef0431fb6e8e5`. The [isolated report](.local/runs/df02/diagnostic/isolated/stage-1/report.json) shows 8/8 Stage 1 checks, no errors or skips, a claim of 1 and a highest contiguous stage of 1. The harness also tried its normal next-suite probe on the Stage 1 folder. That probe failed. No Stage 2 folder was dispatched or tested. The [Docker startup check](.local/runs/df02/diagnostic/startup.json) recorded HTTP 200 and status `ok` on `GET /health` over loopback. The container was stopped. These checks do not provide the missing in-room verdict.

## Provider usage

The [OpenCode totals](.local/runs/df02/metering/opencode-usage.json) cover four observed sessions across three seats. There were 259 unique assistant records after deduplication. Token counts below exclude the separately recorded reasoning and cache fields. A file-read probe measured the route once before launch. It does not estimate typical response time.

| Hosted model ID | File-read probe | Records with errors / total | Input | Output | Reported USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| `opencode/deepseek-v4.1-flash-free` | 7.04 s | 6 / 123 | 336,097 | 112,092 | 0 reported, 6 missing |
| `openrouter/nvidia/nemotron-3.5-super-vl:free` | 6.19 s | 6 / 57 | 371,270 | 13,410 | 0 reported, 6 missing |
| `github-copilot/mai-code-2-flash` | Auto route | 2 / 59 | 502,193 | 7,764 | 0.1038904, 1 missing |
| `github-copilot/gpt-6-luna` | Auto route | 0 / 20 | 60 | 2,751 | 0.0228406 |

The file-read probe for `github-copilot/auto` took 9.69 s. Both free routes reached limits. The configured adapter moved to included Copilot Auto access. It used the active OpenRouter login and did not rotate accounts. See [OpenRouter rate limits](https://openrouter.ai/docs/api_reference/limits). No recorded quota exhaustion on the last route caused the hold.

Total input was 1,209,620 tokens and output was 136,017. Separate fields recorded 196,935 reasoning tokens, 20,747,313 cache reads and 68,373 cache writes. OpenCode reported $0.1267 with 13 missing costs. Billing is unverified. The [official usage file](.local/runs/df02/band-work/result/usage.json) counted zero sessions because the supplied collector reads Claude Code and Codex logs. Include the OpenCode numbers separately when writing the team documents.

## Evidence and remaining work

The [full session](.local/runs/df02/band-work/result/room.json) has 856 events, including 246 tool calls and 246 results. Coordinator made 57 calls, Implementer 93 and Reviewer 96. All 31 texts matched live history. First to last agent text spanned 34 min 17 s. All agent events, including setup and stop, spanned 45 min 5 s. The full download and the saved copy share SHA-256 `7634bc87e1538b70f4d100dec21961ca36120822c25c20b3937f06912987a72b`.

The [69-second highlights](.local/runs/df02/output/video/Exposure-DF02.webm) and [five-page PDF](.local/runs/df02/output/pdf/Exposure-DF02.pdf) are drafts of this stopped run. The [private time-lapse](.local/runs/df02/room-timelapse-20261216T192800669015Z.mp4) uses 1,033 captured BAND frames. There is a 72-second gap between 00:52:08 and 00:53:20. Use the full session for that exchange. The highlights end with saved harness and startup log excerpts. They contain no live demonstration of a later stage.

1. Preserve DF02. Do not reopen the room to supply hints, override the hold or replay a dispatch. Check with the event lead before treating another run as a replacement entry.
2. The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md#check-and-submit) requires the participants to write `README.md` and `FACTORY.md`. Those are the two findings from `harness check`. The separate team workflow still lacks acceptance.
3. Review private paths, tool output and the room download under the [credential procedure](../starfield-buildathon-2026/docs/participant-guide.md#record-the-room). Preserve the exact mandate bytes, original history and agent-owned folders. Keep the untracked cache, runtime configuration and private preparation files out of any package.
4. An authorized publication would require a reviewed result repository, a fresh clone of its public URL, official offline and isolated checks, manual startup, the presentation and video, the event submission and a receipt. None has been published or submitted.
