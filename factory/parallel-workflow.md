# A5 · Parallel work with one shared checkout

The room records ownership. Only the active folder has a writer. Only the Reviewer starts official checks. Keep the check machine free from competing builds, servers and other official runs. No filesystem lock service is required.

| Interval | Coordinator | Implementer | Reviewer |
| --- | --- | --- | --- |
| Dispatch | Admit seats, read authorized specification, assign scope and base | Confirm shared path and base | Confirm task, base and scratch paths |
| Build | Check dependency order, reconcile inherited clauses, prepare acceptance questions | Write the active folder, test locally and commit increments | Derive independent expectations and prepare probes outside the checkout |
| READY or FIXED | Compare committed scope with plan and earlier folder IDs | Stop local services, release writes and report full revision | Verify the frozen checkout, inspect changes and exercise the build |
| Official check | Review open evidence and current-stage risks | Remain read-only, analyze any known risks | Run a single check, collect evidence and finish coverage analysis |
| REJECT | Track the repair budget and remaining obligations | Reproduce, add regression, repair and commit | Preserve failure evidence and refine independent reproduction |
| ACCEPT | Match review evidence to HEAD and record FINAL | Preserve folder | Preserve reports |
| BLOCK | Halt, reconcile state and replace the plan once if safe, otherwise stop | Stop writes and report state | Stop checks and report state |

## Ownership rules

1. An assignment grants a single active path, for example `stage-N/` under the absolute result root. The Implementer alone uses the Git index. No shared checklist file, competing branches, cherry-picks or simultaneous stage copies.
2. The Reviewer can draft probes during implementation. Do not run them against an in-progress tree. READY or FIXED transfers control only after all parts arrive and the tree is clean. REJECT returns write authority only after checks finish and only for the exact outstanding candidate.
3. Treat any unrelated active official check as occupying the machine. Never launch another or terminate an unknown process. Resolve inside the room or block. On a machine hosting a local model, agree with Aaditya before dispatch how to avoid resource contention during checks.
4. The Coordinator compares `git rev-parse HEAD` and `git rev-parse HEAD:stage-N` with the accepted commit and folder record, substituting the actual folder number. A later stage can legitimately move HEAD. Earlier folder tree IDs must remain identical.
5. Open the next specification only after FINAL and only if authorized. Then copy the previous complete folder into a new one. Do not inspect later files for planning, testing or idle work. Once a later specification is open, earlier folders stay unchanged even if a defect surfaces.

## Recovery examples

| Unexpected event | Safe response |
| --- | --- |
| A READY arrives while an old check still runs | Hold review. Confirm process ownership and state. Never overlap checks or combine results. |
| Someone edited a tracked file during review | Invalidate the run and report the change. Do not restore another seat's files. |
| A delayed REJECT arrives after FIXED | Compare stage, plan and full revision. Ignore the old verdict. |
| A seat reconnects | Recover ownership from the latest complete room exchange and Git state. Request missing parts once. Do not restart completed work. |
| No safe independent work remains | Yield to the pending handoff. Avoid status chatter or speculative edits. |

**A5 check.** From the actual room timestamps, Git history and report times, verify overlap between independent analysis and implementation, zero concurrent official checks, zero unexpected writers and unchanged earlier trees. Measure waiting time separately from implementation. Parallel activity is useful only when it preserves evidence quality.
