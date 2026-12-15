# B7 · Usage and evidence

The [official collector](../starfield-buildathon-2026/harness/usage.py) reads Claude Code and Codex session logs. It reported **zero supported sessions** for this OpenCode run. Keep that report unchanged. The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md#the-repository-you-submit) asks for the other runtime's model, tokens or time, and spend in FACTORY.md.

## Collect

Use PowerShell in `infrastructure/`. Select the existing private practice room ID shown by `band room list`.

```powershell
band room list
python -B usage.py <room-id>
wsl -d Ubuntu --exec bash toy.sh usage
```

Run the first command that collects metrics before restarting a worker and after the last turn. It reads BAND's active room bindings and keeps earlier OpenCode IDs in ignored `.local/sessions-<room-id>.json`. It rejects duplicate seat attribution, reads sanitized exports in memory and deduplicates message IDs per seat. It writes a date-stamped JSON and Markdown table to `.local/opencode-*`. Do not add snapshots together. Each includes all remembered sessions. If an old session was never captured, reconcile it against BAND before reporting the totals. Keep the session ledger private.

The JSON has per-seat observed spans, per-route tool-loop step counts, reported errors and steps without a completion timestamp. The table separates input, output, reasoning, cache reads and writes. Do not add cache reads to fresh input. An interruption can leave steps without an end time. OpenCode pricing is an estimate. Keep missing costs unknown. Check the actual account against provider billing before claiming a spend figure. No paid fallback or credit purchase was authorized.

## Reconcile

- Re-run the official collector at the end, in the environment where any supported runtime logs live. Review the session list. Include the genuine usage.json even for an all-OpenCode roster.
- Review the [latest rehearsal measurements](infrastructure-test-results.md) alongside [model trials](model-benchmark.md). Do not mix synthetic benchmark tokens with seat usage.
- Download the full session as described in [B6](submission-rehearsal.md). Run `python -B room_audit.py` against the original download. Delivery time is the span between the first and last agent events, including pauses. Runtime spans overlap and cannot be summed for this purpose.
- Compare the posted revisions to `git -C .local/band-work/toy-result log --reverse --format="%H %aI %an %s" --stat`. Preserve who did what, including the first host-attributed commit, quota interruptions, operator interventions, independent results and all recovery commits.
- Record the actual BAND room, a visible handoff and the running result for the final video. A CLI message dump, test screenshot or recreated conversation cannot replace that footage. Review all recordings and exports for credentials and private material. Never publish this practice run.

**Completion criteria.** Verify the complete session, provider totals, authentic footage and final clean-clone results. Supply the execution measurements to Gireesh. Write the actual entry documents together from the judged run. Keep any graded run isolated from this practice history.

## Completed Toy session, 15–16 December 2026

The original full BAND download matched the selected room ID. It contained 1,422 distinct events, 1,411 from agents. All three pairs exchanged reciprocal mentions. Implementer and Reviewer both quoted the final revision of each stage. First and last agent events were 15 December at 20:44:31 and 16 December at 00:25:21 IST. The elapsed span was **3 h 40 min 49.865 s**, including recovery and idle periods. Export took place at 00:32:34 IST, after the final verdict. The clone preserved the original SHA-256 digest, `fa4385e451d2e3e8de5a96b9c0ae4a0f9395c5daeb19c31816175188bfb5ada9`.

The last usage snapshot was `.local/opencode-20261215T185539Z.json`. The official usage file recorded zero supported sessions. The following table covers two Coordinator sessions, three Implementer sessions and two Reviewer sessions.

| Seat | Model | Input | Output | Reasoning | Cache read | Cache write | Runtime USD |
|---|---|---:|---:|---:|---:|---:|---:|
| Coordinator | `google/gemini-3.5-flash-lite` | 464,727 | 10,130 | 0 | 4,572,865 | 0 | 0.30192905 |
| Coordinator | `opencode/hy4-flash-free` | 122,152 | 13,624 | 0 | 3,008,768 | 0 | 0.00000000 |
| Implementer | `google/gemini-3.5-flash-lite` | 567,360 | 6,273 | 0 | 2,701,630 | 0 | 0.26693940 |
| Implementer | `opencode/hy4-flash-free` | 101,419 | 10,732 | 0 | 2,748,416 | 0 | 0.00000000 |
| Implementer | `openrouter/nvidia/nemotron-3.5-super-vl:free` | 153,454 | 12,262 | 9,109 | 1,799,440 | 0 | 0.00000000 |
| Reviewer | `google/gemini-3.5-flash-lite` | 914,710 | 4,710 | 0 | 3,211,439 | 0 | 0.38253117 |
| Reviewer | `opencode/hy4-flash-free` | 35,597 | 4,371 | 0 | 676,352 | 0 | 0.00000000 |

Across the seven sessions, OpenCode reported 2,359,419 input tokens, 62,102 output tokens, 9,109 reasoning tokens, 18,718,910 cache reads and a catalog estimate of USD 0.95139962. Three recorded steps had no completion timestamp. These figures exclude generic model trials and remain subject to provider reconciliation. Only free routes and a confirmed free Google project were used. Neither paid fallback nor credit purchases were enabled.

The official credential scanner and an additional local pattern check found no matches for common credentials. The export still contains local paths, email-like strings, internal identifiers and raw agent activity. It stays in the ignored, local-only rehearsal repository. No room footage was recorded or published.
