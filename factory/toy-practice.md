# A6 · Official Toy practice

Use the [organizer's walkthrough](../starfield-buildathon-2026/docs/participant-guide.md#practice-on-the-toy-example). This is a human rehearsal plan. Keep the examples and assessment criteria out of the mandates and out of the agents' inputs.

## Two attempts

| Attempt | Purpose | Exit condition |
| --- | --- | --- |
| Gireesh's independent practice | Exercise membership, full handoffs, review and repair with Stage 1. Interrupt and diagnose if useful. | Trace one complete path or record the precise blocker. Change one thing between attempts and compare. |
| Integrated rehearsal with Aaditya | Use the proposed final seats and environment in a fresh practice room and repository. Authorize the four stages once. | Review the evidence for every reached stage and complete the submission rehearsal. If a stage blocks, stop, diagnose after the attempt and repeat practice in a new room. |

## Before dispatch

1. Get three working seat profiles and the shared **absolute** paths as the seats see them. On Windows use the prepared WSL2 environment for the official checks. Confirm all seats see the same kickoff checkout, separate disposable Toy Git repository and separate checks root. Begin with a clean, empty repository for this rehearsal. The guide's optional scaffold is unnecessary for this choice.
2. Prepare [the three mandates](README.md#prepare-a-candidate). Load the full text into the matching seats. Confirm the real mentions, model IDs, credentials outside the checkout, Git attribution, permitted paths, shell access, Docker, browser checks and sole check owner. Resolve prompts and permission problems before starting.
3. Test directed messages and replies in a disposable connectivity room. Confirm the Coordinator can add all seats. In the actual rehearsal use the intended room with empty memory. Require the real assignment and replies to establish reciprocal communication there.
4. Record the candidate hashes and settings reference in the [results sheet](workflow-practice-results.md). Keep private exports, tools' output, practice code and credentials out of this preparation repository.

## Independent practice dispatch

Replace every bracketed path and the handle if needed. Send this **once** to the Coordinator in the practice room. The guide allows a lead to open a named specification at stage start. The lead still pastes the full text into each delegation.

```text
@coordinator Build only Stage 1 of the unscored Toy track with the configured seats.
Track toy
Kickoff directory <absolute path to starfield-buildathon-2026>
Result repository <absolute path to toy-result>
Checks root <absolute path to practice checks>
Read <absolute path to starfield-buildathon-2026>/challenges/toy/spec/stage-1.md now.
Build what it specifies in stage-1/ with its source, Dockerfile and RUN.md.
Coordinate independent review of the committed revision. Report the result and stop.
```

For the **integrated** attempt, start over with fresh paths and use only this dispatch.

```text
@coordinator Build all four stages of the unscored Toy track in order with the configured seats.
Track toy
Kickoff directory <absolute path to starfield-buildathon-2026>
Result repository <absolute path to new toy-result>
Checks root <absolute path to new practice checks>
The specifications are under <absolute path to starfield-buildathon-2026>/challenges/toy/spec/
and are named stage-1.md through stage-4.md. Open each only when its stage starts.
Build stage-1/ from its specification. After each verified stage, keep its folder
unchanged and extend a copy in the next stage's folder. Each folder must stand
alone with source, Dockerfile and RUN.md. Coordinate independent review of every
committed candidate. Report each outcome. Stop on a blocker or after Stage 4.
```

## Observer's Stage 1 cross-check

These expectations come from the [current Toy Stage 1 specification](../starfield-buildathon-2026/challenges/toy/spec/stage-1.md). Use them **after** the Reviewer produces its own checks. Equivalent independent cases are fine. Do not supply these examples to the agents.

| Observation | Independent way to check | Expected |
| --- | --- | --- |
| Startup and packaging | Follow RUN.md from clean files. Check the default port, then configure a different port. Verify binding, offline operation, resource and time limits. | Default 8080, configured port respected, bind all interfaces, healthy within 60 seconds on 2 CPUs and 3 GiB. Requests within 5 seconds, reset within 10. |
| Health and fresh state | From a fresh start request health, read twice with separate clients. | Health is 200 with status ok. Both reads return 200 and value 0. JSON responses have the specified media type. |
| Shared state and body forms | Reset to 41, immediately read from another client, increment with an empty body and then with an empty object, then read again. | Reset returns 204 and no body. Reads see 41 then 43. Each increment returns 200 and the new value, first 42 then 43. |
| Replacement and boundaries | Reset to 1,000,000, read, reset to 0, then read from both clients. | The latest seed immediately replaces the previous state. Reads see 1,000,000 then 0. No residual state. |

The check is against the written contract. Avoid adding unspecified behavior to the verdict. For subsequent stages derive the checklist only when each becomes current.

## Watch the room

- Confirm the Coordinator adds every seat and sends the entire task and specification. Compare multipart handoffs to the original text. Look for useful work by all three seats and real reciprocal mentions.
- Confirm the Implementer posts a full commit ID, stops writing and retains regressions. Compare the Reviewer's expected observations, independent commands, recorded HEAD, startup, cumulative isolated results and final claim. Look for scope changes between the checks and the verdict.
- If a genuine failure occurs, trace the rejection, reproduction, new commit and recheck. Do not introduce a fake defect to make the room look active. If repair never occurs, mark it unobserved.
- Confirm there is no overlapping official execution. Check that each accepted folder was final before the next specification was opened. Preserve failed reports. A clean practice attempt has no human steering after dispatch.

## Evaluate and hand off

Gireesh audits collaboration using the [scorecard](workflow-practice-results.md). Aaditya checks the execution environment and rehearses the full session download, usage report, required files and fresh-clone checks. On the practice repository, use the official commands from the kickoff directory after the agents finish. Replace the paths and keep output directories unique.

```sh
python -m harness check "<absolute-toy-result>" --track toy
python -m harness run --track toy --repo "<absolute-fresh-clone>" --all --mode isolated --out "<new-check-directory>"
```

Inspect the claims in order from the first folder. Stop counting at the first missing or incorrect claim. The Toy harness probes the next suite for folders 1 and 3 and skips that probe for folder 2. An expected probe failure does not negate a valid claim. Toy ships its entire suite. Success here demonstrates the delivery workflow only.

Freeze the candidate after a satisfactory integrated rehearsal. Start the submitted run with a fresh room, empty result repository, empty memory and new check directories. Carry over the verified seat configuration and generic mandates only.
