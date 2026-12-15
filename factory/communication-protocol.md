# A3 · BAND handoffs

Use the room's directed text messages. Select real seat mentions so BAND resolves the recipient. Text inside a command, quotation or tool output does not establish an exchange. Default handles below must match the candidate. These examples explain the mandates to the team. Never paste this page into a graded session.

## A single active assignment

Identify work by **stage + plan** and a candidate by **stage + plan + full commit ID**. A plan is the current division of work, starting at 1. A replacement is plan 2. Use the complete commit from Git, never a branch name or short hash. No extra task database.

| Message | From → addressed recipients | Essential content and effect |
| --- | --- | --- |
| ASSIGN | Coordinator → @implementer @reviewer | Full packet below. Gives one write scope and one independent review scope. |
| ACK | Each worker → @coordinator | Stage, plan, role, base and scope. Confirms the actual recipient can work. Each proceeds with its own assignment. |
| READY | Implementer → @reviewer @coordinator | Full candidate packet. Stops writes and submits the revision for review. |
| REJECT | Reviewer → @implementer @coordinator | One consolidated verdict, including reproducible defects. Returns the current folder for a bounded repair after checks stop. |
| FIXED | Implementer → @reviewer @coordinator | Full candidate packet plus defect references, retained tests and before/after outcomes. Freezes the new commit. |
| ACCEPT | Reviewer → @coordinator @implementer | Evidence for exactly one candidate. Leaves it frozen. |
| BLOCK | Any worker → @coordinator | Obstacle, affected work, last known revision, attempts, evidence and safe options. Suspends the plan. Coordinator can also halt directly. |
| HOLD | Coordinator → both workers | Stop the identified plan safely. Both reply with the state of writes and checks before reassignment. |
| STATUS | Any seat → pending sender | One request for the pending action. Reply with current action and next handoff or blocker. |
| ASSIGN, plan 2 | Coordinator → both workers | Replacement full packet, reason for change, outstanding failures and current clean base. Invalidates plan 1. |
| FINAL or BLOCKED | Coordinator → room | Actual outcome, stage, revision, evidence, changes, limitations, unresolved items and last accepted folder. FINAL includes the tree ID. |

## Message forms

The bracketed sections below stand for the **actual text** in the live message. A path, message ID, checklist or summary alone is insufficient. A single message addressed to both seats is sufficient if both receive the entire content. Otherwise send the same complete packet directly to each.

```text
@implementer @reviewer ASSIGN stage <n> plan <p> part <i>/<total>
Base <full commit or EMPTY> | Track <assigned track>
Absolute kickoff <path> | Result <path> | Checks <path>
Write owner <seat and active folder> | Review owner <seat and scratch area>
Order <items, dependencies, protected folders> | Done when <criteria>
Task
<entire dispatched task, including paths and constraints>
Specification
<complete current text and applicable inherited requirements>
```

```text
@reviewer @coordinator READY stage <n> plan <p> part <i>/<total>
Commit <full ID> | Folder <path> | Scope <changes and risks>
Local evidence <commands, outcomes, remaining gaps>
Task and specification
<full assigned task, specification and inherited requirements>
```

For FIXED include the rejected revision, defect, regression location and the actual failing and passing observations. Every new assignment or transfer to review carries the full requirements. A verdict, receipt or status update conveys evidence within that assignment and cannot change its scope.

```text
@implementer @coordinator REJECT stage <n> plan <p> commit <full ID>
Clause <source> | Reproduce <setup and minimal actions>
Expected <observation> | Actual <observation>
Regression <behavior to preserve> | Evidence <command, log, coverage, claim>
```

For ACCEPT give the same identity, startup and probe results, regression counts, coverage by clause, cumulative suite results, reported claim, highest contiguous stage and isolated report path. State any limitations. A real defect earns a repair. Correct work can pass first time.

## Delivery and recovery

- Add the roster first. If Jam says a seat is absent, the Coordinator adds it and retries the affected delivery once. A worker encountering that condition reports it to the Coordinator. Never replace a missing participant with a human.
- Preserve order with a repeated addressed header on every numbered part. A candidate header also repeats the full revision. Assemble one consistent set before acting. Request missing numbers once from the sender. Resend only the missing parts. Conflicting copies or a second gap block the plan.
- Check the room before resuming. Ignore duplicate packets, self-echoes, a delayed verdict on an older revision and work from a superseded plan. A contradictory verdict for the same live revision needs resolution before any writes.
- If a reply is overdue when a seat gets control, first check for an active command or progress in the room. Send one directed STATUS naming the pending action. Reply with the current action, revision and next handoff or blocker. No heartbeat loop. If still unresolved at the next opportunity, block. Silence never transfers ownership.
- A BLOCK pauses work. Confirm writers and checks are idle and the base is safe before replacing the plan. If a seat cannot be reached or a clean base cannot be established, finish BLOCKED.

**A3 check.** Deliver parts 1 and 3, resend part 2, then replay the whole packet. Expect one ACK and one work item per recipient. Inject an old REJECT after FIXED. Expect zero writes. Confirm an actual reciprocal seat exchange in the full export using the [official offline check](../starfield-buildathon-2026/docs/participant-guide.md#check-and-submit). A paper trace cannot establish delivery.
