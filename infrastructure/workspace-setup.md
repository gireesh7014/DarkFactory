# B3 · Three-seat Toy workspace

Use [B1](environment-setup.md) first. The scripts resolve paths from this directory. The Windows absolute path is the BAND working directory, and its `/mnt/<drive>/...` equivalent is the same checkout in Ubuntu. Print the first with `Resolve-Path .local/band-work/toy-result` and the second with `wsl -d Ubuntu --exec realpath .local/band-work/toy-result`.

| Path under infrastructure | Purpose |
|---|---|
| `.local/starfield-buildathon-2026/` | Byte-verified organizer reference, mounted read-only for isolated evaluation |
| `.local/band-work/toy-result/` | Independent Git history shared by the three practice seats |
| `.local/band-work/scaffold/` | Untouched negative control, never copied into a graded repository |
| `.local/band-work/checks/` | Serialized checks with one directory per attempt |
| `.local/band-work/clones/` | Disposable fresh validation clones |
| `.local/bench/` | Generic model trials, isolated from the room |

The outer preparation repository ignores `.local/`. The inner Git repositories have their own staging areas. Never run a broad add from the preparation root. Keep all exports, session IDs and private reports local.

## Prepare and probe in PowerShell

```powershell
$options = @{Model='google/gemini-3.5-flash-lite'; GoogleFreeProject=$true}
.\seats.ps1 Prepare @options
.\seats.ps1 Probe @options
band list
.\seats.ps1 Create @options
band doctor
```

The example assumes you verified the Google project's free tier. Omit `@options` on all three calls to use `openrouter/nvidia/nemotron-3.5-super-vl:free` instead. Prepare installs the optional Toy scaffold and the three [organizer templates](../starfield-buildathon-2026/challenges/toy/mandates) into a fresh checkout. It preserves mandate body text and fills the real runtime and provider headers. No explicit reasoning-effort override was used. Prepare stops if it finds existing Toy history. Probe tests the runtime without creating a seat. Create provisions hosted identities with locally owned runtimes and installs the instructions via BAND. Existing names are skipped. Never repurpose unrelated library agents.

| Display name | Handle suffix | Local BAND session | Mandate in Toy result |
|---|---|---|---|
| Coordinator | coordinator | toy-coordinator | mandates/coordinator.md |
| Implementer | implementer | toy-implementer | mandates/implementer.md |
| Reviewer | reviewer | toy-reviewer | mandates/reviewer.md |

Verify each in [BAND → Agents](https://docs.band.ai/band-desktop/agents). Check the exact model, working directory and owner instructions. Use `band --session toy-reviewer agent instructions show`, `band --session toy-reviewer agent access show` and `band --session toy-reviewer status`, replacing the session for each seat. Confirm the runtime is OpenCode and the three identities are connected. Keep other teams out. Do not grant owner impersonation, credential management or unrelated chat access. The script restricts those BAND grants. OpenCode can still execute host programs and Docker is privileged. Keep the execution account isolated, never print credentials, and test all needed commands before the submitted run. Confirm the runtime's approval policy in Desktop. The practice run used its defaults.

Create a new room once. The CLI creates it as Coordinator. The human must also be added by the room owner before a dispatch. Store the returned ID privately.

```powershell
$me = band whoami --json | ConvertFrom-Json
$room = (band --session toy-coordinator chat new --with "$($me.handle)/implementer" --with "$($me.handle)/reviewer").Trim()
band --session toy-coordinator chat add $room $me.id
band room rename $room 'Dark Factory - Toy practice'
band room participants $room
```

For an existing room use `band room list` to recover its ID. Do not recreate it. The Desktop room card should show exactly three agents plus the signed-in human. In messages use BAND's participant picker or literal owner-qualified handles. A bare display name can look correct yet address nobody. Verify reciprocal replies with the complete download and `harness check`. CLI excerpts alone cannot pass that gate.

## Free project and recovery

After creating the private room, select the actual seat routes before dispatch. The following reproduces the recovered configuration. Use it only with a confirmed free Google project, with `$room` set as above. Confirm each session has a room binding. Save an aggregate usage snapshot before a restart if a seat has already worked.

```powershell
$flash = 'google/gemini-3.5-flash-lite'
python -B switch_practice.py $room --coordinator $flash --implementer $flash --reviewer $flash --google-free-project
```

To use the original mixed configuration, replace the Implementer argument with `openrouter/nvidia/nemotron-3.5-super-vl:free` while free capacity is available. The script checks room membership and sample bodies, remembers session IDs, archives the previous settings in ignored storage, and updates the mandate headers and BAND settings. It pins OpenCode's local model and small model and disables sharing in a Git-excluded configuration. It skips restarts when the local mandate and saved model already agree. Check the installed mandate and effective model separately. A stale worker may need `band --session toy-reviewer restart --host-session "default-$room"` with the affected session name. Check pending turns before sending any recovery request.

In practice only, interrupt a retry loop after a confirmed daily limit with `band --session toy-implementer runtime interrupt --host-session "default-$room"`. Preserve the last commit, room and session ledger. Record each intervention. Wait for a reset if there is no verified free alternative. Leave graded sessions untouched.

**Git attribution.** The first agent commit inherited the host identity despite BAND's Git flags. Explicit per-commit options such as `git -c user.name=Implementer -c user.email=implementer@example.test commit` worked. Use each actual seat name and a nonprivate email. Check `git log --format="%H %an %cn %s"` against room timestamps. Never rewrite a previous commit.

**Done when** distinct identities can read the same HEAD, exchange addressed replies, execute terminal and Docker commands, write their own work, and demonstrate a correctly attributed commit and independent check. Record which seats performed which operations. The Coordinator and Reviewer need no stage edits.

## Integration

Use fresh practice identities or replace owner instructions in Desktop for a new integrated run. Take the exact final package from Gireesh, verify real runtime headers, effort if applicable, grants and handles, then confirm the installed text matches the files that will be delivered. A copied mandate must be updated explicitly. Do not overload a team guideline, skill or persistent memory with hidden instructions. No runtime or harness change is needed to swap owner instructions. Keep preparation notes and benchmark artifacts outside the agents' working directory. Start graded work in an entirely fresh result repository, without the Toy scaffold or conversation history.
