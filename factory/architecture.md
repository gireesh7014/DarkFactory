# A1 · Three seats in one BAND room

**Decision.** Give one seat the authority to move the stage forward, one the authority to change the deliverable, and one the authority to reject it. This keeps the tested version stable and gives the Reviewer a reason to read the specification independently. The cost is serial implementation and a pause in editing during final review. Use that time for analysis.

## Decisions and ownership

| Seat and default handle | Required work and evidence | Limits |
| --- | --- | --- |
| [Coordinator](mandates/coordinator.md) · `@coordinator` | Add the entire configured roster before delegating. Open only the authorized stage. Extract obligations and dependencies, define a scoped plan, resolve conflicting interpretations with citations, track coverage and check the final Git state. Post the outcome. | No application edits or self-issued verification. Cannot override a rejection, skip missing checks or grant two writers the same scope. |
| [Implementer](mandates/implementer.md) · `@implementer` | Own the active folder, design, implementation, local tests, regression tests, packaging, run instructions and commits. Hand over a clean full revision with evidence. | No official check, self-acceptance, edits during review or changes outside the active folder. |
| [Reviewer](mandates/reviewer.md) · `@reviewer` | Derive an independent checklist and probes from the complete assigned requirements. Examine changes, reproduce startup, run probes and the official cumulative check, reject defects and recheck repairs. | Read-only result tree. Write scratch probes and reports outside it. No patching, waiving requirements or advancing the stage. |

The Coordinator's plan groups work by observable outcome and dependency, with one ordered implementation queue. For each item record its requirement, owner, allowed paths and evidence needed. Assign the whole current stage once to both workers with different responsibilities. The Implementer works through one item at a time and commits meaningful increments. The Reviewer plans independently against the same source text. Only the final candidate or a repair transfers control to review. A changed scope requires a new complete assignment.

## Control flow

```text
human dispatch
    Coordinator opens current spec and assigns the complete task to both seats
        Implementer builds and commits  ||  Reviewer prepares independent checks
                          READY or FIXED at full revision
                                     |
                         Reviewer checks frozen tree
                        /             |              \
                  REJECT            ACCEPT           BLOCK
                    |                 |                |
              repair and         Coordinator       Coordinator
              resubmit           checks proof      replans once
                                 and freezes       or reports stop
```

The room carries the decisions. Git identifies the candidate. Reports outside the result tree hold the evidence. No extra message broker, shared mutable task file, watcher or approval service is needed. A seat reconstructs current work from the last complete assignment, candidate and verdict before resuming. A new recipient always receives the complete task and specification directly.

- **Start.** The Coordinator checks room membership, absolute paths and the clean base. For an empty Git repository use `EMPTY` as the base only. A submitted candidate always needs a real full commit ID.
- **Review.** The Implementer stops writing at handoff. The Reviewer verifies the named commit, checks the actual working tree before and after, and reports the same ID. Rejection returns a bounded repair to the Implementer. A blocker suspends work.
- **Finish.** Acceptance requires the Reviewer's evidence and the Coordinator's reconciliation of every obligation and final tree. Record the accepted commit and folder tree ID. Only then may an authorized next stage begin. Copy the accepted folder forward, extend only the copy and preserve all prior folders. If blocked, report the last verified state and stop the chain.

## Contract with Aaditya

| Provision before practice | Least access needed |
| --- | --- |
| One BAND Desktop room, three distinct coding-agent identities | All can send and receive native directed messages and reply. Coordinator can add every configured seat. Test the actual handles before freezing settings. |
| Kickoff checkout and current task | Shared absolute path visible from each seat. Read-only organizer files. Only the Coordinator opens the current spec for dispatch. No seat previews later materials. |
| Result Git repository | All see the same checkout and commit IDs. Coordinator and Reviewer inspect. Implementer alone writes the active folder and commits with its configured identity. No nested repositories, links or submodules. |
| Check outputs and scratch area | Separate absolute root outside the result and kickoff trees. Reviewer creates unique output directories, retains failures and can run the supplied CLI, Docker and browser checks. Implementer needs local build and test tools. |
| Runtime and privacy | Configure seat-specific Git identities, unattended permissions limited to the required paths and tools, and model access before starting. Keep unrelated files and credentials out of view. Test path translation on the actual execution host. |

Aaditya owns setup, model selection, usage, cost and validation. Gireesh owns behavior and interpretation of the collaboration evidence. The official checker is a command the Reviewer runs, never a fourth seat. A Codex session doing graded work must be a configured BAND seat with a matching generic mandate and visible room activity.

## Human boundary

Practice can be interrupted, diagnosed and repeated in disposable rooms. For the submitted run, resolve questions beforehand, clear saved and shared memory, and inventory any global instructions or skills. Disable unnecessary ones. Any that remain are part of the mandates and must be generic and included. Do not load preparation notes into the seats.

Use one designated dispatcher. Give the task, locations and workflow once per authorized stage, or name the sequence of spec files once and let the lead open them in order. No design hints, approvals, follow-up messages, manual repairs, extra runs of a stage or outside agents. Observe and record. A blocker is an outcome. Preserve full room exports and agent history without rewriting commits.

## Check A1

Trace an accepted candidate, a rejected candidate and an unavailable Reviewer. Only the first permits progression. The second returns to a single writer. The third requires membership recovery or an explicit stop. In no case does a person supply the next decision.

Sources in the [participant guide](../starfield-buildathon-2026/docs/participant-guide.md) include [the gates](../starfield-buildathon-2026/docs/participant-guide.md#what-makes-an-entry-count), [stage boundaries](../starfield-buildathon-2026/docs/participant-guide.md#build-and-check-each-stage), [generic mandates](../starfield-buildathon-2026/docs/participant-guide.md#your-mandates-must-be-generic) and [teamwork evidence](../starfield-buildathon-2026/docs/participant-guide.md#agent-teamwork-evidence).
