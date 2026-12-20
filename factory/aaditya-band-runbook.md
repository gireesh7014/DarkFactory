`# Aaditya’s BAND runbook for Exposure

**From Gireesh · For the human operator · Based on DarkFactory `60e72f6`**

Aaditya, you can run Exposure from your own BAND account. The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md#eligibility) lists no requirement to finish [Toy](../starfield-buildathon-2026/docs/participant-guide.md#practice-on-the-toy-example) or reuse my account. Keep the machine setup that worked for you. Bring over the three generic mandate templates. Give the graded team a **fresh room, empty Git repository and empty memory**.

**Keep this guide out of the seats’ instructions.** It contains practice examples and operator decisions. Install only the matching, rendered mandate on each seat. The authorized task and current specification travel through the room.

[What we learned](#1-what-we-learned) · [How the seats work](#2-how-the-seats-work) · [Setup](#3-prepare-your-machine) · [Go or stop](#4-decide-whether-to-start) · [Run](#5-run-and-observe) · [Submission](#6-package-the-graded-run)

### If you have one minute

| Do | Avoid |
|---|---|
| Use your own handles, provider access and a clean workspace. | Reusing a Toy room, its saved context, output folders, dispatch or credentials. |
| Rehearse both a normal handoff and a rejection with the revised mandates. | Assuming the old sample run proves the new automation works. |
| Start recording before the first graded dispatch. Let the seats work. | Sending hints, approving tools, repairing code yourself or replaying a stage. |
| Keep each earlier folder frozen. Compare the Reviewer’s commit, report and Coordinator’s FINAL. | Reading ahead, checking two stages at once or using Work percentages to decide readiness. |
| Export the actual full session and test a fresh clone. | Publishing this preparation repository as the graded result. |

## 1. What we learned

Your [sample-mandate rehearsal](../infrastructure/infrastructure-test-results.md) proved that the machine could build, test, export and reproduce a result. My [integrated rehearsal](workflow-practice-results.md) tested how the seats shared work, checked each other and recovered. **Both reached 24/24 on Toy. Both needed operator help.** We still need to demonstrate an uninterrupted run with the revised instructions.

| What happened | What to carry into your run |
|---|---|
| Your Stage 1 claimed its stage at 7/8, yet a persistent connection failed. The fix reached 8/8. | Compare the claimed stage, highest contiguous stage, individual failures and independent observations. A claim alone can hide a defect. |
| Your Stage 3 passed 14 checks while its `RUN.md` still built Stage 2. | Have the Reviewer follow the current folder’s actual launch instructions from a clean build. Check which image and code served the request. |
| Both rooms lost parts of long handoffs. In mine, quotes disappeared in Stage 1. Stage 4 agents noticed truncation and exchanged follow-ups, yet 13 of 19 nonblank specification lines were still missing verbatim from the combined READY. | Require the complete original task and specification in each handoff. Verify delivered text, including quotes, tables and the final lines. An ACK alone cannot prove delivery. |
| My Coordinator got stuck on an optional progress lookup. Later, Work showed 43% and 60% even after completion. | Trust directed chat, the committed revision and its isolated report. The Work tab counted old personal checklist items. Leave it alone during execution. |
| You verified a full export and clean clone. My final practice clone still lacked the participant documents and full export. | Reuse your packaging discipline. Collect new evidence from the graded room. Neither Toy export belongs in it. |

### What the Implementer built in Toy

Each commit added one self-contained folder. The Implementer copied the accepted predecessor, then changed only the new folder. The Reviewer checked the full commit and compared earlier folder tree IDs. A Git tree ID identifies a folder’s tracked contents, so it lets you confirm a frozen folder stayed identical.

| Stage and original commit | What changed and why | Isolated checks |
|---|---|---|
| [1](toy-result/stage-1/) · `075ff8a` | A Python HTTP service held one shared counter. A lock protected reads and updates. Tests checked ordinary requests, resets and error handling. | 8/8 |
| [2](toy-result/stage-2/) · `3532622` | A browser page read the value from the service and displayed the result of a click. Reloading checked that clients shared the same state. | 12/12 |
| [3](toy-result/stage-3/) · `01a2825` | Intermittent failures appeared with simultaneous clients. The Implementer raised the connection queue to 64 and added repeated 20-client tests from two starting values. Tests checked each response as well as the final total. | 14/14 |
| [4](toy-result/stage-4/) · `23091de` | Validated each requested amount before changing state, then added it under the lock. Invalid input left the value unchanged. Concurrent amounts 1 through 20 had to add exactly 210. The page stayed unchanged. | 24/24 |

To study a complete change, compare [the final server](toy-result/stage-4/server.py), [its regression tests](toy-result/stage-4/tests/test_server.py), [the page](toy-result/stage-4/static/index.html), [Dockerfile](toy-result/stage-4/Dockerfile) and [RUN.md](toy-result/stage-4/RUN.md). The reusable lesson is to turn each requirement into an observable outcome, preserve earlier behavior, and verify the exact artifact a judge will start. Leave all Toy code and examples behind.

From Stage 3 assignment through Stage 4 FINAL, the team took **21 minutes 48 seconds**. The recorded segment contained 29 text messages, 98 tool calls and zero human messages or approval prompts. Earlier operator interventions still count. This timing is only for that Toy segment.

## 2. How the seats work

The [organizer’s sample mandates](../starfield-buildathon-2026/challenges/toy/mandates/) already divide the roles and prohibit human help. Our [generic mandates](mandates/) add explicit write ownership, independent test design, exact handoffs, repair limits and a separate stage-closing message. The [genericity rule](../starfield-buildathon-2026/docs/participant-guide.md#your-mandates-must-be-generic) also applies to standing instructions, global agent files and loaded skills. Disable unnecessary inherited instructions and account for any that remain.

| Seat | Work in parallel | Evidence before moving on |
|---|---|---|
| [Coordinator](mandates/coordinator.md) | Checks the base, opens only the authorized specification, assigns both workers and tracks missing coverage. | Confirms the Reviewer accepted the current revision. Sends a standalone FINAL with the full commit, folder tree ID and report directory. |
| [Implementer](mandates/implementer.md) | Sole writer under the active folder. Builds, tests, documents startup and commits as the seat. | Checks the changed paths and clean checkout. Sends READY to both peers and stops writing. |
| [Reviewer](mandates/reviewer.md) | Derives expected outcomes from the text before reading the patch or supplied tests. Uses separate scratch space. | Independently checks startup, regressions, boundaries and applicable UI or quality goals. Runs the official check alone. Sends ACCEPT or a reproducible REJECT to both peers. |

```text
Operator       DISPATCH for one stage
Coordinator    ASSIGN to both workers with full task and specification
Workers        ACK role, base and scope
Implementer    READY with full commit, full requirements and test evidence
Reviewer       If rejected, REJECT → regression, repair, new commit, FIXED → fresh review
               If accepted, ACCEPT → Coordinator verifies evidence and posts FINAL
Next stage     Eligible for its own DISPATCH only after that FINAL
```

A real rejection carries the clause, reproduction, expected outcome, observed outcome and requested regression. Recheck the original failure first and then the wider suite on the new commit. Our mandates allow two repairs under plan 1 and one under a materially different plan 2. An unresolved problem ends in BLOCKED. Never invent a rejection for the video.

**Important change since my run.** The [event rules](../starfield-buildathon-2026/docs/participant-guide.md#build-and-check-each-stage) allow either separate dispatches or one authorized sequence. My rehearsal used the latter. The current templates and [sequence.py](sequence.py) use **one dispatch per stage**. My Coordinator sometimes announced a freeze inside a later assignment. The new [stage_gate.py](stage_gate.py) requires a separate FINAL. The old room cannot certify this new workflow.

For speed, let the Reviewer design independent checks while the Implementer builds. Let the Coordinator track gaps while both work. Keep one writer and one official check at a time. Avoid repeating acknowledgements, progress-board calls and idle updates. Each costs context and can trigger another turn.

## 3. Prepare your machine

These commands assume Windows PowerShell at the [DarkFactory preparation repository](https://github.com/gireesh7014/DarkFactory/tree/60e72f627334f1c8b8b8a9eaf12ee38779561486) root, WSL2 with a distro named `Ubuntu`, and BAND signed in as you. Use the same Windows user for setup and BAND. See [your environment notes](../infrastructure/environment-setup.md) for installation issues. Stop at a failed command and diagnose it **before dispatch**.

### A. Check the host and identify your seats

```powershell
git status --short --branch
python --version
git --version
band preflight
band whoami
band list
wsl.exe -d Ubuntu --exec python3 --version
wsl.exe -d Ubuntu --exec docker version
wsl.exe -d Ubuntu --exec flock --version
python -B -m unittest discover -s factory -v
```

Use Python 3.12+ and a running Linux Docker daemon. Your earlier rehearsal used a Windows Docker bridge. [check_stage.sh](check_stage.sh) calls the harness directly and does **not** source the old `infrastructure/env.sh`. Confirm that Docker is reachable from the exact noninteractive WSL command above. Check browser startup from the Reviewer’s environment too.

Copy the seat configuration once. Keep it private.

```powershell
if (-not (Test-Path -LiteralPath factory/seats.local.json)) {
    Copy-Item -LiteralPath factory/seats.example.json -Destination factory/seats.local.json
}
```

Edit all three entries using [the example structure](seats.example.json). Keep the role keys. For `handle`, use the actual owner-qualified address, for example `@your-owner/reviewer` with both parts replaced as needed. Set `harness` to its BAND display name, `model` to the exact ID and `effort` and `provider` to the applicable runtime values. Use empty strings for inapplicable optional fields. Keep keys in the provider login flow. Git does not transfer live seats, logins, room access, permissions or quotas.

### B. Choose one run

A complete Toy rerun is optional under the event rules. **I recommend rehearsing this revised workflow end to end** because the new handoff checks are stricter than either previous run. For practice, set these two variables.

```powershell
$run = 'aaditya-rehearsal-01'
$track = 'toy'
```

Only after the rehearsal, for the real setup, use a **different** pair and repeat the remaining setup in a new room. Never change an existing run’s track.

```powershell
$run = 'aaditya-graded-01'
$track = 'exposure'
```

Choose **only one** of the two blocks above for this session. Run this setup block once for the selected pair. It prepares local files without messaging a seat. It refuses an existing run directory.

```powershell
python -B factory/sequence.py $run init --track $track
if ($LASTEXITCODE -ne 0) { throw 'Initialization failed' }
$base = (Resolve-Path "factory/.runs/$run").Path
$result = Join-Path $base 'band-work/result'
$kickoff = Join-Path $base 'starfield-buildathon-2026'
Get-Content -LiteralPath "$base/track.txt"
Get-ChildItem -LiteralPath "$base/mandates" -File | Get-FileHash -Algorithm SHA256
git -C $result status --short --branch
Write-Output $result
```

`init` verifies the release and uses [prepare.py](prepare.py) to render the three files under `$base/mandates/`. It creates an empty Git repository under `$result`. Keep the printed hashes privately. Do not also load the blank templates, sample mandates, Gireesh’s old Copilot files or a different `factory/candidate/` set.

Prepare the harness in a per-run WSL environment. Use the available Python 3.12+ interpreter. Each command must succeed. Install missing browser system libraries during setup using the [organizer’s instructions](../starfield-buildathon-2026/docs/participant-guide.md#prepare).

```powershell
Push-Location $base
try {
    wsl.exe -d Ubuntu --exec python3 -m venv venv
    if ($LASTEXITCODE -ne 0) { throw 'WSL environment failed' }
    wsl.exe -d Ubuntu --exec ./venv/bin/python -m pip install -r starfield-buildathon-2026/harness/requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Harness dependencies failed' }
    wsl.exe -d Ubuntu --exec ./venv/bin/python -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw 'Browser installation failed' }
} finally {
    Pop-Location
}
```

### C. Configure BAND Desktop

1. Create three distinct seats with display names **Coordinator**, **Implementer** and **Reviewer**. Our helper expects precisely the signed-in owner plus these three seats in one room. The event minimum is three distinct configured seats.
2. Point each runtime’s working directory to the same absolute `$result` path. Install only the corresponding rendered file from `$base/mandates/`. Confirm each seat’s Git identity. Test author attribution on a disposable commit in a scratch repository.
3. Allow only the Coordinator to manage chat participants. Disable sending as the owner for all three. Give the seats the minimum access needed for the checkout, authorized specification, reports, Git, Docker and browser checks.
4. Confirm native tool permissions **and** actual agent behavior. Our helper checks for `approve-all` on Copilot and `never` on Codex. These are local helper assumptions. Copilot’s setting grants shell access as the runtime user. Use a dedicated isolated environment, never global blanket approval on a personal account. Docker test isolation alone does not isolate a seat. Verify other runtimes with real practice tools too.
5. For the graded run, clear saved and shared memory, start fresh sessions and use an empty room. Do all test messages in a different room. Confirm the Coordinator can reach both peers and receive replies. Save the graded room ID privately.

## 4. Decide whether to start

**Proceed only when you can tick every item for the chosen setup.**

- [ ] The three seats exchange real directed mentions in practice. Every seat sees the same commit and checkout. The Implementer’s commit has its own identity.
- [ ] A practice handoff with quoted JSON, tables and multiple parts survives delivery exactly. The recipient checks the last line and every part. The Coordinator issues a separate FINAL.
- [ ] A full practice cycle exercises reading, writing, Git, Docker, browser interaction, report reading and a verdict with no human questions or approvals. Test all three seats together.
- [ ] No pending runtime change or permission request remains. In Gireesh’s run, BAND saved generation 9 while the Coordinator still ran 8. Reload affected sessions **during setup** and check again.
- [ ] Provider capacity covers long prompts, parallel seats and repairs. Free-only means billing is disabled for the selected project and paid fallback is off. A startup probe or a zero-dollar display cannot prove capacity.
- [ ] The graded checkout has no previous commit, scaffold, Toy files or room history. The challenge package, credentials, reports and scratch files are outside it. The recorder is ready.

**Why capacity matters.** Our practice routes hit free limits on MiMo and OpenRouter. Groq received a 21,474-token request against an 8,000-token-per-minute allowance. Google returned both availability and rate-limit errors. Native Copilot Auto worked after the permission change. Treat these as historical observations. Test your own available routes with a representative workload. Changing models during practice invalidates the previous readiness test.

## 5. Run and observe

### Bind the empty room without sending work

In the same PowerShell session, get the correct room ID from BAND. Check the room name and owner. These commands read settings and save the local binding. Keep output private.

```powershell
band room list
$room = Read-Host 'Enter the fresh BAND room ID'
$seats = Get-Content -LiteralPath "$base/seats.json" -Raw | ConvertFrom-Json
foreach ($role in 'coordinator', 'implementer', 'reviewer') {
    $handle = $seats.$role.handle.TrimStart('@')
    band --as $handle runtime settings --host-session "default-$room"
    band --as $handle runtime configuration --host-session "default-$room" --json
    band --as $handle permissions list --json
}
python -B factory/sequence.py $run bind $room
if ($LASTEXITCODE -ne 0) { throw 'Binding failed. Do not dispatch.' }
python -B factory/sequence.py $run status
if ($LASTEXITCODE -ne 0) { throw 'Room status failed. Do not dispatch.' }
```

Expect `Fresh room bound. No task sent.` followed by `Verified 0 consecutive stages.` Check that `desired_generation` and `effective_generation` match with no pending change. Confirm zero outstanding requests in this room. Binding checks names, instructions, grants, runtime and model settings. It cannot prove that the provider will stay available or that every command will run unattended.

### Dispatch once

**This next block sends real work.** Keep test and graded room IDs distinct. Before launching, compare the path, track and room with your intended run. Start recording the room, including a handoff and the running result. Use one operator. If any check above failed, stop here.

```powershell
Write-Output $result
Get-Content -LiteralPath "$base/track.txt"
$binding = Get-Content -LiteralPath "$base/room.json" -Raw | ConvertFrom-Json
Write-Output $binding.room
if ($binding.room -ne $room) { throw 'Wrong room' }
if ((Get-Content -LiteralPath "$base/track.txt" -Raw).Trim() -ne $track) { throw 'Wrong track' }
```

Once the values match and recording is running, launch a single dispatcher.

```powershell
python -B factory/sequence.py $run run --through 4
```

The helper sends one stage at a time. It waits for the Coordinator’s separate FINAL and validates the handoffs, Git history and reports before sending the next authorized dispatch. The default observation budget is 14,400 seconds for the whole command. This is a local timer, unrelated to event deadlines. The helper runs on the operator machine. Leave it running and prevent sleep.

**Never combine this command** with the old `toy_room.py dispatch`, `practice.py`, a manual message, a parallel dispatcher or another `run` process. A `dispatch-N.txt` receipt is reserved **before** sending. After a timeout or ambiguous delivery, preserve it. Deleting it to force a retry risks sending the same stage twice.

### What you should see

- The Coordinator sends both peers the full dispatch and current spec. Each part begins with both real mentions and the exact header from the [Coordinator mandate](mandates/coordinator.md). Parts are numbered and split between lines. The [Implementer mandate](mandates/implementer.md) requires the same complete content at READY or FIXED. Full Git commit IDs have 40 hexadecimal characters.
- The Reviewer derives expected behavior independently, follows `RUN.md`, checks earlier behavior and runs one isolated check at a time. The command comes from the dispatch. Allow the Reviewer to run it. Running a competing check can consume resources and invalidate timing.
- [check_stage.sh](check_stage.sh) locks the check, uses the selected track and prints a new directory under `$base/band-work/checks/`. The report must name the committed revision. Read WSL reports using WSL. We saw a digest mismatch from Windows path ordering on the same files.
- For stage N, our policy requires claim N, highest contiguous N, all applicable suites passing, independent coverage and clean startup. An expected failing next-suite probe is separate. Keep later materials closed. The organizer’s [shipped checks](../starfield-buildathon-2026/docs/participant-guide.md#do-not-write-to-the-tests) cannot predict all graded results.

### If something looks wrong

| Observation | Operator action during the graded run |
|---|---|
| Work still shows old tasks or an incomplete percentage | Observe the chat and commit history. Leave task statuses unchanged. |
| A READY is cut off or the Reviewer rejects a change | Let the seats request missing text, repair and verify. Do not paste the missing text or debug for them. |
| A request asks you to approve, confirm, choose or clarify | Do not answer it in the room, Desktop or CLI. Preserve the event. A seat asking for help already compromises that stage’s autonomy. |
| Provider limit, disconnect, long silence, BLOCKED or helper timeout | Preserve the room, log, receipts and last verified revision. Do not switch models, restart a seat, send “continue”, send hints, or dispatch the same stage again. A timeout alone does not prove the seats stopped. Resolve environment issues in separate practice. |
| ACCEPT appears without the Coordinator’s FINAL | Keep the next stage closed. Do not send a reminder or manufacture evidence. The helper should wait or stop. |

For a read-only check from the preparation root, run `python -B factory/sequence.py $run status` and `git -C $result log -4 --oneline`. Status validates completed stages and can report a missing FINAL during active work. It does not grant permission to advance. Git has no log until the first commit.

## 6. Package the graded run

After the final seat turn, preserve the room and stop the recording. The [rubric](../starfield-buildathon-2026/docs/participant-guide.md#rubric) weights Factory 25%, Agent Teamwork 25%, Exposure score 30% and App 20%. Show what actually happened. Never add artificial chat or rejections.

1. **Export the correct room.** In BAND Desktop open the graded room, choose **⋮ → Open in Band**, then **⋮ → Download → Download full session**. Save the original as `$result/room.json`. The file `$base/room.json` is a local room binding. It is **not** a session export. Keep both separate. Never reconstruct a transcript. Review the full export for private data and follow the [organizer’s credential procedure](../starfield-buildathon-2026/docs/participant-guide.md#record-the-room) if needed.
2. **Preserve the real instructions.** Copy the exact three rendered mandates from `$base/mandates/` into `$result/mandates/`. Preserve any other standing instructions as the guide requires. Never improve the submitted text after the run.
3. **Collect usage.** Run the official collector on the machine and OS where the seat logs live. The Windows example below assumes Windows-hosted seats. Check which sessions were included. OpenCode and Copilot are outside this collector’s Claude Code and Codex coverage. Record their actual model, provider, time or tokens and spend separately. Zero supported sessions does not establish zero cost.
4. **Write the two documents yourselves.** In `$result`, write `README.md` for the team, track and folder layout, and `FACTORY.md` for reproducible setup, ownership, costs, elapsed time, failures and recovery. Use the [worksheet](submission-notes.md) to collect facts. Keep this guide out of the submission.

```powershell
Push-Location $kickoff
try {
    if (Test-Path -LiteralPath "$result/usage.json") { throw 'Review existing usage before replacing it' }
    python -B -m harness usage "$base" --out "$result/usage.json"
    if ($LASTEXITCODE -ne 0) { throw 'Usage collection failed' }
    python -B -m harness check "$result" --track exposure
    if ($LASTEXITCODE -ne 0) { throw 'Review all offline findings before publishing' }
} finally {
    Pop-Location
}
```

5. **Inspect before publishing.** Check the exact files, credentials, reciprocal mentions, agent authors and unmodified stage trees. Commit only reviewed submission materials in the result repo. Keep every agent commit intact. Avoid amend, squash, rebase, nested repositories and broad staging of local files. Run `python -B factory/sequence.py $run audit` from the preparation root **after** packaging is committed and the result tree is clean. It checks the full export, mandate bytes and stage evidence. Resolve any findings honestly.
6. **Validate a fresh clone.** Publish only the reviewed graded result repository. Clone its actual public URL into a new directory. From the prepared kickoff directory in WSL, with its virtual environment active, replace the example paths below. Use an output directory that does not yet exist.

```bash
python -m harness check "/path/to/fresh-clone" --track exposure
python -m harness run --track exposure --repo "/path/to/fresh-clone" --all --mode isolated --out "/path/to/new-check-directory"
```

7. Follow every submitted folder’s `RUN.md` by hand and inspect the actual UI. Confirm the [final checklist](../starfield-buildathon-2026/docs/participant-guide.md#before-you-submit), submit the graded repository URL, presentation and video through the announced channel, and keep the receipt.

**The decision before kickoff** is whether this exact room configuration has demonstrated hands-off delivery. We validated the revised setup and simulated a repair offline. Neither earlier Toy room proves the current helper and mandates work through a complete live run on your machine. Use practice to remove avoidable causes of interruption before the graded dispatch.
