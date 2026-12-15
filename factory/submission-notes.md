# A7 · Gireesh's writing and presentation worksheet

The [guide](../starfield-buildathon-2026/docs/participant-guide.md#check-and-submit) asks the participants to write README.md and FACTORY.md themselves. Use these notes for collecting facts. Write the final account in your own words after the run. Keep this sheet outside the submitted repository and away from the seats.

## Architecture section of FACTORY.md

| Question to answer | Design rationale prepared now | Evidence to collect |
| --- | --- | --- |
| Why three seats? | Separate planning, production and independent acceptance. One writer limits merge conflicts. Independent review takes time but can catch a shared mistaken assumption. | Actual seat names, handles, Git identities, runtimes, models, effort, provider and mandate filenames. |
| How can another team reproduce it? | One room, one shared result checkout, read-only kickoff, separate reports. No custom orchestration. | Working path layout, seat permissions, tools, settings, command sequence, versions and sanitized dispatch. Include Aaditya's setup details in the document itself. |
| How was scope controlled? | One full assignment for both workers, separate responsibilities, one active folder, immutable predecessors. Repeated full handoffs cost context but reduce omissions. | Real assignment and reply times, part counts, acceptance records and corresponding commit and tree IDs. |
| How did independent review affect delivery? | Derive independent expectations before reading code. Bind results to the full commit. Reproduce failures, retain regressions and verify the changed revision. | One real example with clause, observation, verdict, any fix and retest. If nothing was rejected, state that and describe a meaningful check. |
| What changed during practice? | Test one change at a time. Separate communication failures from runtime and environment failures. | First observed failure, candidate versions, exact change, evidence from a later practice attempt and remaining limitations. Clearly separate practice and judged evidence. |
| What did the design cost? | Planning and probe design can overlap implementation. Official checks and final review serialize. The strict acceptance rule may stop a partially passing stage. | Measured delivery time, machine and model usage, spend, idle intervals, bottlenecks, highest consecutive verified folder and any blockers. |

For the README, identify the team, track, repository layout, actual completed folders and how to reproduce each run. Keep the project description consistent with the real outcome. Do not turn proposed behavior into a claim about the run.

## Evidence handoff

- **Gireesh** keeps the exact seat instructions and generic standing instructions, marks significant room events and reconciles them with the unmodified agent history. Check for global instruction files, skills or saved context. Preserve the original candidate texts. Never improve submitted instructions retrospectively.
- **Aaditya** supplies the full BAND session download, required usage.json, validation results, environment, elapsed time, model usage, spend and recording. For a runtime outside the usage collector, include model ID, provider, tokens or time, and cost in FACTORY.md. Include hardware for local inference. Still produce the required usage file.
- **Together** compare first and last seat-message timestamps, preserve the full export, review for sensitive material following the [guide's redaction procedure](../starfield-buildathon-2026/docs/participant-guide.md#record-the-room), and verify a fresh clone. Never squash, rebase or amend the agents' history. Humans leave stage folders untouched.

## PDF outline after the run

1. **What was delivered.** Identify the team and the highest consecutive stage actually verified. Show the evidence and any stop condition.
2. **Who owned each decision.** Draw the three seats and label arrows with a real assignment, revision and verdict.
3. **Where time went.** Use observed timestamps to show overlap and serial checks. Include a representative handoff and what each seat contributed.
4. **What the Reviewer learned.** Show a genuine failure and recovery if available. Otherwise demonstrate a real independent verification and its limitations.
5. **What it took to reproduce.** Summarize the environment, exact models, time, cost, measured result and remaining risks. Link to the public repository when available.

**A7 check.** A teammate can explain and reproduce the setup from the final FACTORY.md and submitted mandates alone. Every number and outcome has an evidence source. The PDF agrees with the repository and authentic room video. A slide deck cannot substitute for footage of the working factory.
