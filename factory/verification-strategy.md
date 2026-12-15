# A4 · Independent verification and repair

The Reviewer owns the expected results and the verdict. The Coordinator reconciles evidence with scope. The Implementer can demonstrate local behavior but cannot accept its own work.

## Start with the specification

Before inspecting the patch or public tests, split each normative clause into observable obligations. Carry earlier requirements forward unless the active text explicitly changes one. Keep a row per obligation in Reviewer scratch space. Summarize coverage and gaps in the room.

| Source and requirement | Setup and action | Expected result from text | Actual result and revision | Evidence | Decision |
| --- | --- | --- | --- | --- | --- |
| Section or exact clause | Initial state, inputs, order | Response, state and side effects | Observed value, full commit | Reproducible command or inspection and log | Pass / fail / unverified |

- Derive ordinary, boundary and negative cases independently. Vary inputs beyond examples. Check observable state before and after operations. Cover ordering, repeated operations, restart behavior, concurrency or browser interaction **when required**.
- Define what would falsify the requirement. Verify an unexpected success as carefully as a failure. For a qualitative criterion record the observation and rationale. Do not fail the candidate for a preference the specification does not require.
- Use the supplied checks to complement those rows. Never infer requirements from test identifiers or tailor behavior to fixtures. Resolve conflicting readings with the Coordinator using the relevant clauses. An unresolved required observation remains unverified.

## Bind checks to the commit

1. Match the complete handoff to the live plan. From the shared result root compare `git rev-parse HEAD` to the full candidate ID and require empty `git status --porcelain=v1 --untracked-files=all` output. Inspect the committed paths since the base. For an unborn base inspect the full first tree. Compare all earlier folder tree IDs to their recorded values. Verify the active folder contains tracked build inputs and no links or nested repositories. Never repair a dirty checkout by resetting it.
2. Keep writes frozen. Follow the folder's RUN.md using a clean build. Confirm it starts without manual fixes. Run independent probes, inspect the change and run the retained regressions. Use scratch copies or external build output if a test writes files. Record the revision, commands, environment, outcomes and evidence location. Stop temporary services before the official run.
3. Reviewer alone uses the supplied command from the kickoff directory. Substitute the actual track, absolute result path, current stage number and a **nonexistent** directory under the assigned checks root. Use a new directory for each attempt. Host mode is optional while diagnosing.

```sh
python -m harness run --track <track> --repo "<result>" --stage <n> --mode isolated --out "<new-output>"
```

4. Check the report and relevant logs. The current folder must satisfy earlier suites too. The harness can automatically probe the next suite. An expected failure of that probe is separate from an applicable failure. Never open its details, infer future requirements or deliberately break behavior to affect it. An unexpected overshoot requires a scope review against authorized text only.
5. Recheck the clean tree and full HEAD. A changed revision or scope invalidates the evidence. Keep each failed report. A later fix needs new results.

## Acceptance policy

The [guide](../starfield-buildathon-2026/docs/participant-guide.md#build-and-check-each-stage) distinguishes the folder's **claimed stage** from its **highest contiguous stage**. A shipped claim can survive partial failures. The latter counts consecutive suites fully passed against that folder. Neither predicts hidden results.

Our internal rule is stricter than the event's minimum. Require the correct isolated claim, every applicable test passing, successful clean startup, all obligation rows verified, and no outstanding regression, skip, deselection, empty suite or environment error. A green public run cannot cover a missing requirement. This conservative choice can cost time or stop progress. Measure the tradeoff on Toy.

## Reject, repair and recheck

| Observation | Next action |
| --- | --- |
| Reproducible implementation, packaging or documentation defect | Finish checks. Send one REJECT covering all independent defects with clause, minimal steps, expected and actual observations, evidence and required regression. |
| Mistake in a Reviewer probe | Correct the probe from the clause, preserve the original observation and explain the change. Recheck independently. Never manufacture an implementation rejection. |
| Failed startup or incomplete run | Distinguish a broken deliverable from unavailable tooling. Reject a demonstrated deliverable defect. BLOCK for an environment failure, unknown ownership or missing evidence. Never label a failed start a pass. |
| Stale verdict or changed checkout | Discard stale results. If the live state is inconsistent, suspend and BLOCK. No checkouts, force pushes or guessed ownership transfers. |
| Ambiguity or exhausted attempts | Give the Coordinator the competing readings or failed hypotheses, evidence and remaining safe options. Keep earlier folders frozen. |

On a valid REJECT the Implementer reproduces the failure at the rejected revision, adds a failing regression in the active folder, fixes the cause, runs the retained case and wider regression suite and commits. FIXED carries the old and new evidence. The Reviewer independently replays the original failure first, checks affected and inherited behavior, then repeats final verification. No weakening or deletion of tests to get a pass.

Allow two repair submissions after the initial candidate. If another repair is needed, BLOCK. The Coordinator may issue **one** complete replacement plan for a materially different approach with one further repair allowed. Never relabel the same unchanged failure to restart the budget. Report unresolved work as BLOCKED. A blind rerun is not a repair.

**A4 check.** Trace a case missing from the public suite through one rejection and a new revision. Require before/after evidence for the same case, a retained regression, a new isolated report and a verdict tied to the fixed revision. If no real defect occurs during practice, record the repair path as unobserved and rehearse it separately.
