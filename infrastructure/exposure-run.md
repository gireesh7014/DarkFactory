# Exposure operator notes

Read [the current handoff procedure and Toy results](handoff-recovery.md) before starting a new room. The changes apply to newly prepared workspaces only.

See the [DF02 results](df02-results.md) for the earlier review failure. The original room and DF04 both stopped and must be preserved. Use the commands below for a fresh Toy rehearsal. For the revised operator and DF05 see [OpenCode availability and BAND handoffs](opencode-routing.md).

The private run `df02` was authorized once for stages 1 through 4 on 17 December 2026, India time. The first dispatch was at 00:20:11 IST. The dispatcher waits for a matching review, standalone FINAL, exact task and specification handoffs, clean Git history and a validated isolated report before each subsequent dispatch. Never send a duplicate dispatch, follow-up, approval, retry prompt or recovery hint. Do not alter active runtime settings.

## Private locations

All paths below are relative to `infrastructure/.local/runs/df02/`. Keep the parent preparation repository private.

| Path | Contents |
| --- | --- |
| `band-work/result/` | Separate Git repository for the BAND output. Only the Implementer writes stage folders. |
| `band-work/checks/` | Independent probes, assignment receipts and fresh official check directories. |
| `starfield-buildathon-2026/` | Verified organizer release with LF line endings. |
| `mandates/` and `seats.json` | Configured instructions and runtime details. Display names have the suffix DF02 because the old Toy identities are still registered. |
| `room.json` | Private binding for the dispatcher. The authentic full download belongs at `band-work/result/room.json`. |
| `launch.json` and `dispatch-N.txt` | Authorization and attempted stage dispatches. Preserve them even if a send times out. |
| `metering/` and `providers-*.jsonl` | Private cumulative usage snapshots and any quota routing events. Never add overlapping snapshots together. |
| `recording/` | Window-specific PNG sequence. The recorder skips a minimized window or an absent room header. Repeated identical frames are omitted. |
| `room-timelapse-*.mp4` | Silent, accelerated private clips, encoded from real room captures at six distinct frames per second. Review for sensitive information before use. |

## Reproduce the setup on Toy

Use [machine setup](environment-setup.md) first. Start BAND Desktop with the signed-in profile, Docker Desktop using Linux containers and the OpenCode connections from [the measured run](df02-results.md#provider-usage). Check that OpenCode 2 is installed under the current user's npm directory. Confirm that Copilot paid usage is disabled before enabling `--auto`. Use a unique, unused run name. From PowerShell in `infrastructure`, stop at the first nonzero exit or unexpected output.

```powershell
python -B bootstrap.py
python -B -m unittest -b test_infrastructure test_band_run test_handoffs test_checkout_history test_quota_acp
docker version
wsl.exe -d Ubuntu --exec bash -lc 'source ./env.sh && docker version && python --version'
band whoami
opencode --version
$practice = 'toycheck01'
python -B band_run.py $practice init --track toy --auto
python -B band_run.py $practice transport
python -B band_run.py $practice probe
python -B band_run.py $practice create
python -B band_run.py $practice room
```

Verify the empty Toy room in BAND. Wait for all three sessions to be connected and the runtime settings to settle. Keep the agent memory empty. Before any task, synchronize the instructions with the actual effort and bind once.

```powershell
python -B band_run.py $practice sync-effort
python -B band_run.py $practice bind
python -B band_run.py $practice run --track toy --through 4
```

Binding checks the three identities, workspace, grants, instructions, model and empty state. The operator records the launch and reserves a receipt before each send. If launch fails, inspect the receipts and history. A missing response does not authorize a repeat. Human prompts, later specs in the wrong stage and simultaneous edits by the operator would compromise the rehearsal.

For a separately authorized Exposure room, use the matching track at initialization and dispatch. The recorder explicitly requires an Exposure room. Once bound, open only that BAND room. In a separate PowerShell window, run `./record_room.ps1 -Run $name -Preview` with the new room name. Inspect the preview. Run `./record_room.ps1 -Run $name` before launch. Keep the room visible and the window size stable. A file named `STOP` in the run's `recording/` directory ends recording. With the Python OpenCV dependency available, `python -B room_video.py $name` creates an accelerated MP4 of the captured frames.

## Monitoring

From PowerShell in `infrastructure`, the following commands observe the new practice room and collect usage. They send no messages. A snapshot can miss a prior session if a seat reconnects. Keep the per-seat snapshots, reconcile every verified session and deduplicate by assistant message ID.

```powershell
python -B band_run.py $practice watch
python -B band_run.py $practice meter
git -C ".local/runs/$practice/band-work/result" log -4 --oneline
```

Use `python -B band_run.py $practice status` after a completed stage. During an active stage the strict checker may report an outstanding FINAL. If a check stops the dispatcher, inspect its exact evidence. Never delete a receipt or change the room history.

## How the run was set up

1. A disposable `trial01` room used the revised mandates, OpenCode 2.5.1, fresh identities and its own Git checkout. The Implementer committed `d9ee15e05ad2d8bfb2f994ee74515e034d519f9d`. Its independent isolated Stage 1 report `20261216T184909-1-isolated-438` passed 8/8. An incorrectly typed handle broke the first READY. A later complete send reached both peers and the Coordinator posted FINAL. The strict workflow check stopped with `Invalid or misdirected READY for stage 1`. Preserve this failed rehearsal as evidence.
2. The new `packet.py` is an agent-invoked command for addressing and splitting messages. It takes the seat's own notes and evidence, attaches the complete authorized text to the appropriate handoffs, and uses inline BAND arguments. It cannot dispatch a stage or choose a verdict. An offline multipart rejection, repair and acceptance exercise passed Gireesh's original stage checker. The full workflow with this change was not rehearsed end to end before launch.
3. The preparation, preflight and dispatch use Gireesh's Python modules directly with all run outputs redirected under `infrastructure/.local/runs`. A private copy of the shell wrapper sources `infrastructure/env.sh` to select the verified WSL venv, browser libraries and Windows Docker bridge. The organizer harness is unchanged.
4. BAND uses three new session identities. The OpenCode project rules deny question tools, external skill use and subagents. The seats are confined by instructions, project rules and BAND grants. They can run native shell commands, so this setup does not provide OS-level sandboxing. The isolated flag applies to the service evaluation. No account-wide permissions were changed.
5. The private runtime uses `opencode/deepseek-v4.1-flash-free`, then `openrouter/nvidia/nemotron-3.5-super-vl:free`, then `github-copilot/auto` with paid overages disabled by the owner. Test file reads took 7.04 s, 6.19 s and 9.69 s respectively. Copilot Auto needed time for the catalog to synchronize. Named Copilot probes were rejected. These tests establish access at the time of testing only.
6. `quota_acp.py` accepts explicit pre-output quota errors in the OpenCode ACP exchange. It requests a supported model change in the same session and retries only the failed request, without creating room messages. It stops on ambiguous selection, cancellation or partial work. Errors emitted as ordinary text, internal retries or failures after tool use can still stop the run. Only the active OpenRouter login is used. OpenRouter [documents global rate limits](https://openrouter.ai/docs/api_reference/limits). No account rotation or paid fallback is configured.

## After the final seat turn

Keep the speaker history, recording and failed reports. Save the BAND Console **Download full session** unchanged in the result repository, subject to the [organizer's credential procedure](../starfield-buildathon-2026/docs/participant-guide.md#record-the-room). Retain the three exact mandate byte sequences under the display-name filenames `coordinator-df02.md`, `implementer-df02.md` and `reviewer-df02.md`. Document the transport, dispatch and runtime adapter so another team can reproduce the setup.

Collect the official usage file from Windows and report OpenCode separately. Verify which sessions the command counted. The participants write README.md and FACTORY.md themselves. Only after packaging is reviewed and committed should the operator run `python -B band_run.py df02 audit`. Preserve agent history. Validate a fresh clone with the official offline check and isolated suites, inspect the running result, and include it alongside the room footage in the final video. Publication, the presentation, the event submission and its receipt are separate steps.
