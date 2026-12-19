# BAND handoffs and recovery checks

This is an operator record for Aaditya. Keep it outside the submitted repository and the seats' instructions. Changes are confined to infrastructure. No Exposure code or mandate was edited.

## Why stages stopped

| Run | Evidence | Outcome |
| --- | --- | --- |
| DF02 | The repair evidence was incomplete and Python left an untracked cache. | A HOLD remained in effect. Two passing checks did not establish acceptance. |
| DF05 | READY named one revision, a subsequent amend changed it and a repair used a third revision. | The seats disagreed about the candidate. The Coordinator stopped the run. |
| DF06 | OpenCode denied both inline `ASSIGN` shell calls with `Permission denied: external_directory`. Reproducing locally against OpenCode 2.5.1 showed the trigger is Unicode smart dashes/quotes (U+2013, U+2014, U+2018, U+2019, U+201C, U+201D) in Windows PowerShell shell commands, which fail OpenCode's shell scanner and fall back to `external_directory: *` (and PowerShell 5.1 mutates them even when allowed). `stage-1.md` through `stage-4.md` titles contain U+2014. | The first assignment failed. |
| Toyfix05 | Reviewer ran `band send` directly with an em-dash (`DRILL VERIFIED` + U+2014 + `Q9`), triggering `Permission denied: external_directory` twice. | Drill stayed open; fixed by routing all notes via `band_packet.py` and keeping shell commands plain ASCII. |
| Toyrelay / Toyclose / Toynote | `Toyrelay` sent a `NOTE` drill that Implementer blocked as not a `DISPATCH`/`ASSIGN`. `Toyclose` used invalid target `room` in `band_packet.py NOTE`. `Toynote` prompted ambiguous wording so Reviewer pasted the `band_packet.py` command into `band send` directly. | Drill instructions updated to require executing `python -B band_packet.py NOTE` directly with valid role names (`implementer reviewer`) and never calling `band send`. |
| Toyfix01 | Two ASSIGN parts, both ACKs and READY were confirmed through BAND. A worker initially saw only the first notification. The room entered HOLD. The Reviewer later encountered an OpenCode streaming error at 10,485,760 bytes. | The operator stopped polling after inactivity. Commit `77dff5f` has no independent acceptance, isolated report or FINAL. The stage was never dispatched again in that room. |
| Toyfix02 | The shorter assignment arrived in one message and both workers acknowledged. The Reviewer wrote the literal placeholder `band-ACTION.txt` at the repository root. | All three seats confirmed HOLD with no commits. The operator stopped polling after all three turns finished. The next setup lists the exact filenames and reserves the old placeholder at the root only. |
| Toyfix03 | The owner sent the task before ASSIGN, but the workers could see only the copy inside ASSIGN in their local timeline. Both workers blocked on plan 2. | The operator retired the failed rehearsal and interrupted pending turns in that room. The Coordinator recorded BLOCKED. Commit `2c78f18` was never accepted. |

The Work board can be empty. Gireesh's mandates use direct messages in Chat and skip board tools. Check directed handoffs, Git and independent reports for progress.

## Exposure readiness on 19 December

The corrected shell instructions use plain ASCII. The local helper reads UTF-8 files and supplies the full text and directed mentions to BAND. This keeps smart punctuation out of PowerShell command strings. The workspace permission boundary stays in place. An agent can still ignore instructions.

The one-question check asks which of Q7 and Q9 remains after Q7 is withdrawn. The Reviewer must deliver Q9 with the original question to the Coordinator. The Coordinator must check that answer and send a separate close to both peers. The checker requires both local helper reservations and matching delivered BAND messages in order. A prompt pasted back into chat cannot qualify. No Toy stage is dispatched.

The following command ran from `infrastructure` on 19 December. Both destination names are now in use. Do not repeat it.

```powershell
python -B -u start_exposure.py toynote toyascii df07 --wait-seconds 240
```

The wait period applies only to read-only BAND availability checks. After an interrupted setup, inspect the local run directories and BAND state before doing anything else. A directory, launch file or send reservation is insufficient evidence of delivery. Never delete receipts or repeat an attempted dispatch.

The operator prepares a fresh diagnostic on the free OpenCode route, synchronizes the model headers before binding and preserves the mandate bodies. Only a confirmed close permits a separate Exposure workspace. The three private identities can retain their DF06 display suffixes. The new room must have no previous messages. For each seat the operator requires either a unique session with an empty OpenCode export or an explicit dormant, detached, never-used BAND entry with no session ID. Missing entries fail. The temporary diagnostic repository and transcript never enter the Exposure checkout.

The disposable offline preflight verified all four ASCII dispatch templates, the organizer release, empty Git history, identical mandate bodies, runtime settings, helper bytes and Git hook. A separate simulated delivery preserved UTF-8 punctuation. These checks cannot establish live BAND delivery, model capacity or stage completion.

The [free OpenCode command checks](opencode-routing.md#free-route-recheck-on-19-december-evening-ist) succeeded for both senders with network delivery disabled. Ubuntu reached Docker Server 29.5.3, found `flock`, passed `pip check`, loaded the official harness CLI with isolated mode and started headless Chromium 153.0.8010.12 at `about:blank`. No application or stage check was run for this host test.

Starting around 19:33 IST on 19 December, BAND returned HTTP 500, 502 and 503 on reads of the account or earlier room. All three local seat processes reported reconnecting. Some reads succeeded intermittently. This failure happened before any model turn in the proposed new room. A provider change cannot repair a failed BAND API read.

At 19:56 IST the first two waits had ended without creating either room. BAND responded again on the next attempt at 20:43 IST. The live question in `toyascii` closed in 47.558 seconds with the required directed messages and both local receipts. The three DeepSeek sessions reported USD 0.00 in the diagnostic snapshot. Exclude this practice usage from the Exposure total.

The fresh Exposure room is **Dark Factory - Exposure df07**. The three empty BAND entries had no previous OpenCode session. The Stage 1 owner dispatch arrived at 20:45:16 IST, the three-part assignment finished at 20:46:27, the Reviewer acknowledged at 20:46:52 and the Implementer acknowledged at 20:48:58. No human reminder was sent. Read Chat and use `python -B band_run.py df07 progress` for local evidence. Keep video production on hold until all four stages have passed.

## Fixes and completion criteria

1. **Send the seat's message without shell quoting.** The seat writes its own UTF-8 body to the exact ignored draft filename printed by STATE, such as `band-ASSIGN.txt`, `band-IACK.txt` or `band-RACK.txt`. The local helper sends it directly to BAND, adding the correct mentions and header. ASSIGN includes the full dispatch and current specification. READY and FIXED include the same text. A delivery counts only after every directed part from the correct seat matches room history. A reserved send cannot send twice.
2. **Handle delayed notifications.** For long packets, the first part supplies an INBOX command. The command waits up to 40 seconds for a verified delivery and returns only the corresponding BAND messages. It checks the SHA-256 and message IDs. The full text still travels through BAND. A partial notification cannot establish delivery. STATE shows the commit, tree, lock, actual acknowledgments and recent headers. A newer HOLD or BLOCK in the room takes precedence.
3. **Protect the revision.** The private Git reference hook blocks changes to main during review and rejects rewrites. A matching confirmed REJECT releases the revision for a separate repair commit. A confirmed successor assignment releases the previous stage's lock. Git cannot prevent an editor from writing to disk. The helper checks the working tree before forwarding a candidate or verdict. The stage checker validates earlier folder trees.
4. **Check the review.** A REJECT needs the clause, reproduction, expected and observed results and regression evidence. FIXED needs evidence before and after the repair. ACCEPT must cite the submitted revision and an isolated pass in its review window. FINAL must independently agree on the commit, folder tree and report. The original stage checker still validates packet contents, revisions and the official report. A separate parser distinguishes narrowly recognized single-line delivery questions and confirmations from real commands only after matching packet evidence. It does not edit room history or supply a verdict.
5. **Observe without steering.** The dispatcher can retry a failing room history read twice. No retry is applied to dispatches. A terminal block, unresolved permission, failed provider turn or unfinished check is a reason to preserve the room. Leave the runtime and the result alone. Prepare a new, empty practice room for the next test.
6. **Prove dispatch order.** Future runs compare the reserved task against the original directed user message read back from BAND. STATE displays the original delivery time and message ID separately from ASSIGN. The assignment also includes a delivery timestamp before the verbatim copy. The local reservation alone never establishes delivery. A replay using temporary copies verified both the exact sender and the order in Toyfix02 and Toyfix03. Neither original room was changed.

## Verification

On 19 December 2026, all 44 infrastructure tests passed. The 14 factory tests also passed in a separate temporary copy under `infrastructure/.local/tmp`.

From PowerShell in `infrastructure`, run the offline tests with the following command.

```powershell
python -B -m unittest -b test_infrastructure test_band_run test_handoffs test_checkout_history test_quota_acp test_relay_check
```

The four-stage simulated test includes a rejection, a new repair commit, stale verdict and report checks, an interrupted delivery and attempted Git changes during review. Tests use temporary repositories under `.local/tmp`. The [operator procedure](exposure-run.md) covers setup and launching a fresh room.

Each run has a private folder under `.local/runs/<name>/`. The repository is `band-work/result/`, verification reports and handoff receipts are in `band-work/checks/`, and usage snapshots are in `metering/`. Raw evidence stays private. Snapshots cover the observed sessions and may omit disconnected ones. An OpenCode cost estimate does not show whether a charge was billed.

For the Toy rehearsal only, the existing private BAND identities were reused with a new room, new sessions, an empty checkout and unchanged mandates. The display name suffixes can refer to older rooms. `toy_rehearsal.py` verifies the stopped source and matching templates, then changes the working directory for future sessions only. Run transport, room and bind for the new name before one launch. Do not use this reuse path for a graded run.

Use `progress` offline for a summary of saved dispatches, receipts, isolated results and the next expected handoff. The local receipts cover helper sends only. Use `watch` for the live text history and pending permissions. Run `status` only after the Coordinator's separate FINAL. A usage snapshot writes local accounting files.

```powershell
python -B band_run.py toyfix04 progress
python -B band_run.py toyfix04 watch
python -B band_run.py toyfix04 meter
git -C .local/runs/toyfix04/band-work/result log --all --oneline -5
```

## Recovering the local observer in Toy

Toyfix04 is archived. The owner stopped the Coordinator in BAND after a provider stream failure. Do not resume this room. The `resume-toy` command is limited to an active Toy run where only the observer exited, the task was delivered once and the original seats remain active.

The operator locks the run, verifies all previous dispatches against the owner, room, recipient, task text, timestamp and message ID, and keeps the original four-hour observation deadline. It refuses archived or blocked runs and unconfirmed delivery. No prompt or reminder is sent for an existing dispatch. A launch receipt alone is insufficient. Never remove a receipt, restart a seat or change the active workspace to force progress.

## Toyfix04 evidence on 19 December 2026

This unscored rehearsal used a fresh room and empty checkout. The original task was delivered to the Coordinator at 07:35:53 UTC. The verified timeline showed that event before the assignment at 07:36:44 UTC. The Reviewer and Implementer each acknowledged plan 1. After the local observer exited, the original task was still in the room. Reconnecting the observer preserved the sole Stage 1 dispatch. The dispatcher released Stage 2 at 07:43:53 UTC after checking the earlier FINAL.

| Stage | Agent commit | Isolated report | Passed | Room evidence, UTC |
| --- | --- | --- | ---: | --- |
| 1 | `fc3a23d286` | `20261219T074152-1-isolated-450` | 8/8 | ACCEPT 07:43:02, FINAL 07:43:36 |
| 2 | `3ff0d2ea01` | `20261219T075156-2-isolated-451` | 12/12 | ACCEPT 07:54:57, Coordinator stopped 09:29:22 before FINAL |

Both isolated reports identify the submitted Git commit, with all applicable suites passing and no skipped checks. At the two-stage checkpoint, an independent local clone at `.local/runs/toyfix04/diagnostic/clone-2-3ff0d2ea` passed `git fsck --strict`. Both reviewed trees matched. No operator scripts or message drafts were tracked. The isolated runs above were the Reviewer's runs in the original checkout.

The organizer's offline `harness check` on this partial clone reported four packaging gaps. They were the participant-written `README.md` and `FACTORY.md`, the exact seat mandates under `mandates/` and the unchanged BAND full download as `room.json`. Keep the working repository untouched while the seats are active. Usage reporting is separately required. This checkpoint is incomplete for submission.

The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md) and [runbook](../factory/aaditya-band-runbook.md) govern stage inputs and evidence. A new graded run still needs clean memory, its own empty repository and room, full unchanged BAND download, usage reconciliation, fresh-clone validation and participant-written documents. Defer video production until all four stages are verified.
