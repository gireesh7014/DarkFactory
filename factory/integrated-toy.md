# Running the combined Toy factory

This is a private practice procedure for Windows, BAND Desktop, OpenCode and Ubuntu WSL2. Use the [participant guide](../starfield-buildathon-2026/docs/participant-guide.md) for the actual event. The scripts on this page target **Toy only**.

**The recorded four-stage room is finished.** Keep its checkout and history intact. The [results](workflow-practice-results.md) describe the temporary Copilot settings, final checks and private rehearsal clone. The three room overrides have been restored.

The dispatch below describes the original all-at-once practice instructions. Later local mandate edits require one dispatch per stage. Do not pair those texts with the original four-stage dispatch. Check the installed mandate versions and authorized stage sequence together before any new attempt.

## Check the current run first

From PowerShell in the preparation repository, as the Windows user running BAND, use the following read-only checks.

```powershell
python -B factory/toy_room.py status
git -C factory/.practice/infrastructure/.local/band-work/toy-result status --short --branch
Get-ChildItem -LiteralPath factory/.practice/infrastructure/.local/band-work/checks
```

The status command shows each seat's saved approval policy, running and requested configuration generations, and pending tool requests in this room. It never resolves them. Check recent activity for `ask_user` separately. A matching generation confirms that BAND applied the setting, while the room history shows how the seat actually behaved.

Open **Dark Factory - Integrated Toy** in BAND Desktop. Use the room ID in `factory/.practice/room-id.txt` to distinguish attempts with the same name. A saved `dispatch.txt` means delivery was attempted. Check the room before doing anything else. Do not resend or start another checker during a run. A local status query cannot grant a verdict.

## Where the two packages meet

| Component | Integration |
| --- | --- |
| [workspace.py](workspace.py) | Makes a private snapshot of selected [infrastructure tools](../infrastructure/README.md), normalizes and verifies the supplied release, prepares a fresh nested result Git repository and sets its local author to Implementer. The original scripts stay unchanged. |
| [practice_seats.py](practice_seats.py) | Uses [prepare.py](prepare.py) to render the actual owner-qualified mentions. Installs the three complete mandates as copied BAND instructions. Pins the primary and small models and restricts the OpenCode project to one explicitly free route. |
| [toy_room.py](toy_room.py) | Creates a room as Coordinator. Reuses Aaditya's participant check. Compares the stored instructions, executable, model, checkout and grants before allowing one human dispatch. All subsequent delegation and review happen in BAND. |
| [toy.sh](../infrastructure/toy.sh) | The Reviewer runs the copied wrapper through WSL from the shared checkout. It serializes Docker checks, keeps logs and supplies a new output directory. The model receives the wrapper command through the dispatch. |
| [test_integration.py](test_integration.py) | Exercises provider settings, file preservation, handle replacement, instruction comparison and preventing duplicate delivery after an uncertain send. No real messages are sent by these tests. |

The private snapshot is under `factory/.practice/`. Its `mandates/` are the practice texts, distinct from any manually prepared `factory/candidate/`. The checkout starts without a scaffold, sample mandates or commits. Git excludes the local provider settings. Only the Implementer writes stage files. Do not copy existing Toy history, agent memory or configuration into a graded result.

## Reproduce on a fresh machine

These commands assume the [host prerequisites](../infrastructure/environment-setup.md) are present and BAND is signed in. Use a dedicated execution account. The runtime is host-native and can use a shell and Docker. BAND grants and the working directory alone do not isolate a machine.

### 1. Setup and local validation

Use a fresh working copy with no existing practice room, checkout or conflicting BAND identities. Run setup under the same Windows identity that will run the seats. This avoids nested Git ownership errors. Scripts refuse to overwrite existing files that differ.

```powershell
python -B factory/workspace.py
python -B -m unittest discover -s factory -v
python -B -m unittest discover -s factory/.practice/infrastructure -v
Push-Location factory/.practice/infrastructure
npm.cmd install --prefix ./runtime --no-audit --no-fund --save-exact opencode-ai@1.19.6
wsl.exe -d Ubuntu --exec bash browser-libs.sh
wsl.exe -d Ubuntu --exec bash setup.sh
wsl.exe -d Ubuntu --exec bash toy.sh baseline isolated
Pop-Location
```

Check every exit code. Skip the browser libraries step if already present. The untouched organizer starter should produce two passing and six failing checks with no Stage 1 claim. That is the expected negative control. Do not use the starter as evidence of a working application.

### 2. Verify the free runtime and provision seats

```powershell
band preflight
band list
& ./factory/.practice/infrastructure/runtime/node_modules/opencode-ai/bin/opencode.exe models opencode
python -B factory/practice_seats.py probe
```

The tested route was `opencode/mimo-v2.6-flash-free`. Confirm it is still explicitly free, available and acceptable for the data before use. If unavailable, stop and re-evaluate during practice. No automatic provider switch is configured. No key belongs in a mandate or a checked-in file.

The following commands create real hosted practice seats and a new private room. Use them only on a fresh installation. If a partial creation failed, inspect the existing identities and settings before proceeding. Preserve all earlier evidence.

```powershell
python -B factory/practice_seats.py create
python -B factory/toy_room.py new
python -B factory/toy_room.py verify
```

Check that only the account owner and its three practice seats are present. The Coordinator must be able to manage the required membership. Confirm the delivery addresses with actual reciprocal replies. The probe tests startup and the verification command tests configured settings. Live runtime behavior still needs observation.

### Confirm the seats can work unattended

The [participant guide](../starfield-buildathon-2026/docs/participant-guide.md#build-and-check-each-stage) permits practice experiments. In the submitted run, the dispatch is the only human input for a stage. Any seat asking a human for a decision or waiting for a reply breaks that condition. An operator resolving the prompt through the CLI also counts as help.

Use a separate disposable practice room and a clean scratch checkout to exercise the exact runtimes before committing to a setup. Check each seat's active room settings as well as its template. For the integrated Toy room, use these read-only commands.

```powershell
$room = (Get-Content -LiteralPath factory/.practice/room-id.txt -Raw).Trim()
foreach ($seat in 'toy-coordinator', 'toy-implementer', 'toy-reviewer') {
    band --session $seat runtime settings --host-session "default-$room"
    band --session $seat runtime configuration --host-session "default-$room" --json
    band --session $seat permissions list --json
}
```

Keep command output private. A missing approval setting inherits provider behavior. In our Copilot SDK trial it resulted in manual prompts. Switching runtimes invalidates an earlier permissions test. Inspect room history for resolved prompts and questions too. A zero pending count only describes the current moment.

Check that `desired_generation` equals `effective_generation` and that no change is pending. During practice, the Coordinator still asked for permission while BAND showed the saved policy at generation 9 and the running process at 8. If a setting has yet to take effect during setup, finish or safely stop any active work, reload only the affected room session in BAND and check again before dispatch. Never restart a seat to steer a submitted stage.

Tool permissions and human questions are separate. For Copilot, `ask` can pause on individual tools, `deny-all` can prevent required actions and `approve-all` allows shell commands as the runtime account. A room override limits which sessions inherit the setting. It cannot confine shell commands to the working directory. The Docker harness isolates a test service, while the seat itself may still run on the host.

Rehearse reading a sample spec, a directed handoff and reply, editing a disposable file, running local tests, making a scoped Git commit, conducting a Docker and browser check through WSL, reading a report and sending a verdict. Check for zero human prompts, replies and operator actions throughout. Limit access to the required workspace and tools. Prefer a dedicated isolated environment for unattended execution. Avoid global permission changes and external approval bots. Restore any temporary practice overrides once the seats finish.

Validate WSL-generated reports using WSL. The command below checks the latest passing Stage 2 evidence against the current HEAD without launching tests. Replace the stage number as needed. Native Windows path sorting can change the suite digest for identical files.

```powershell
Push-Location factory/.practice/infrastructure
try {
    wsl.exe -d Ubuntu --exec bash toy.sh verify isolated 2
    if ($LASTEXITCODE -ne 0) { throw "Toy evidence verification failed" }
} finally {
    Pop-Location
}
```

### 3. Dispatch once

Only after setup, from a fresh room and fresh result repository, run the following once.

```powershell
python -B factory/toy_room.py dispatch
```

This sends a single Toy task naming the four files. Only the Coordinator opens each when authorized. Do not run Aaditya's sample `practice.py`, `seats.ps1 Prepare` or `switch_practice.py` alongside this flow. They assume the original sample instructions or scaffold and a different dispatch procedure.

### 4. Audit after the agents finish

Review the actual full handoffs, Git commits, reviewer commands, tested revisions, report files and human interventions. Record them in [the results sheet](workflow-practice-results.md). For OpenCode usage use the private v1 command shim. Run this within the same PowerShell session.

```powershell
$room = Get-Content -LiteralPath factory/.practice/room-id.txt
Push-Location factory/.practice/infrastructure
$priorPath = $env:Path
try {
    $env:Path = "$(Resolve-Path 'runtime/node_modules/.bin');$priorPath"
    python -B usage.py $room
} finally {
    $env:Path = $priorPath
    Pop-Location
}
```

The collector needs a session for each seat. A run that failed before delegation may only have Coordinator usage. Preserve that separately. OpenCode estimates and provider charges are distinct. A receipt or CLI history cannot stand in for the full BAND download.

### If a provider limit interrupts practice

Check the error and actual session before doing anything. A slow turn, failed tool call or missing reply is insufficient evidence of quota exhaustion. Keep the current runtime while it is working. This configuration restricts both model choices to the explicit free OpenCode route.

If an actual quota error stops progress, preserve the room, latest committed and working state, active checks, usage per seat and exact original mandate texts. The local 1.19.6 runtime and global 2.x runtime have separate credential stores on the execution machine. Do not copy keys between them. OpenCode 2 exports via `opencode.cmd session export --sanitize <session>`. The 1.x usage collector expects `opencode.cmd export`, so keep those snapshots separate.

After a practice recovery on OpenCode 2, use `python -B factory/practice_usage.py` to collect aggregate usage for the current room bindings. It records seats that have yet to wake and keeps only counts in the ignored workspace. Capture a snapshot before another recovery. Each snapshot is cumulative for its session. A provider invoice is the source for billed spend.

For a new practice configuration, check authenticated providers in the intended runtime. Use an explicit OpenRouter `:free` ID with no paid fallback. Google AI Studio and Groq also require confirmation that the selected project has no billable access. A stored login alone cannot establish that. Test the selected runtime and route on a disposable generic task, then verify the effective model, project settings, headers and room bindings together. An operator change must be recorded as assisted practice. Never switch models during a submitted stage.

Follow [the submission rehearsal](../infrastructure/submission-rehearsal.md) from the **private snapshot directory**. Use the actual integrated room, actual configured texts and new checkout. Run the full four-stage audit only if the four stages were genuinely completed. Verify each RUN.md independently. The earlier smoke script recognizes a specific launch recipe and may need a different check for another service. Keep private exports and logs out of the preparation repository.

## Before a graded run

Require evidence from an uninterrupted rehearsal. Freeze the verified settings, generic mandates and any other standing instructions. Provision a separate, empty repository and room with cleared memory, correct permissions and a recording plan. Use the official event commands for the graded track. Toy tools must stay out of that environment. The submitted run permits no operator debugging, model changes, approvals or repeated dispatches.
