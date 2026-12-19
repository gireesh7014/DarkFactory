# Codex Handoff - DarkFactory / OpenCode Block Investigation and Fix

Keep this file strictly for the human operator and Codex. Do **not** load it into BAND seat instructions or commit it into the submitted result repository.

Date: 2026-12-19 (IST)
Workspace: `C:\Users\aadit\Desktop\projects\DarkFactory`
Branch: `aadi` (at `7482dd7`, tracking `collab/aadi`)

---

## 1. Current Git State (Do Not Lose or Rewrite)

There is an **uncommitted merge in progress** on branch `aadi`:

- Staged (from merge of `main`):
  - `M  factory/README.md`
  - `A  factory/aaditya-band-runbook.md`
- Unstaged tracked modification (pre-existing, not changed in this session):
  - ` M infrastructure/README.md`
- Untracked WIP operator files under `infrastructure/`:
  - `band_run.py`, `checkout_history.py`, `df02-results.md`, `exposure-plan.md`, `exposure-run.md`, `fresh_exposure.py`, `handoff-recovery.md`, `opencode-routing.md`, `packet.py`, `protocol_review.py`, `quota_acp.py`, `record_room.ps1`, `relay_check.py`, `room_video.py`, `test_band_run.py`, `test_checkout_history.py`, `test_handoffs.py`, `test_quota_acp.py`, `test_relay_check.py`, `toy_rehearsal.py`, `transport_probe.py`, and this `codex-handoff.md`.

Do **not** finish/abort the merge, edit `starfield-buildathon-2026/` (SHA-256 manifest verified by `infrastructure/bootstrap.py`), edit `factory/mandates/*.md` (owned by Gireesh; hashes checked against existing runs), or modify archived runs under `infrastructure/.local/runs/*`.

---

## 2. Project Summary and Hard Rules

Authoritative rules: `starfield-buildathon-2026/docs/participant-guide.md`.

- **Track:** `exposure` (4 stages released at kickoff; `toy` is unscored practice).
- **Four disqualifying gates:**
  1. 3+ distinct Band Desktop seat identities, each with a mandate named after the seat containing `Harness:` and `Model:`.
  2. `room.json` (unchanged full Band Console session download, or `room-1.json`..`room-4.json`) showing reciprocal `@handle` exchanges in both directions.
  3. `stage-1/` builds and serves from a clean container via `RUN.md`.
  4. Generic mandates (no track vocabulary from `challenges/exposure/vocabulary.json`) and spec-based code (not written to tests).
- **Rubric:** Exposure score 30%, Factory 25%, Agent Teamwork 25%, App 20%.
- **Dark-factory rule:** In the submitted run, the stage dispatch is the **only** human input (no steering, approvals, hints, or reruns).
- **Required submission layout:** `README.md`, `FACTORY.md`, `mandates/`, `room.json`, `usage.json`, `stage-1/`..`stage-N/`. Note `harness usage` reads only Claude Code / Codex logs; OpenCode usage must also be reported in `FACTORY.md`.
- **Event context (from web search; live page not rendered):** Starfield Labs x BAND Dark Factory Hackathon 2026, kicked off Dec 14, 2026, submissions close Dec 21, 2026, USD 3,500 prize pool.
- **Spec punctuation detail:** Every spec file (`starfield-buildathon-2026/challenges/exposure/spec/stage-1.md` through `stage-4.md`, and `challenges/toy/spec/stage-1.md` through `stage-4.md`) contains Unicode em-dash `U+2014` in its title.
- **CRLF note:** `factory/check_stage.sh` currently has CRLF on disk, though `shell_file()` in `infrastructure/band_run.py` reads with universal newlines and writes LF when generating `band_check.sh`.

---

## 3. Run History Findings (`infrastructure/.local/runs/`)

All inspected via local artifacts and read-only `band room messages`:

| Run | Observed outcome |
| --- | --- |
| `df02` | Stage 1 built/checked (8/8 isolated on `89423b8`), stopped on incomplete review / untracked Python cache and HOLD. |
| `df04` | Blocked before commit at `ASSIGN` with `Permission denied: external_directory`. Inline command included `../../packet.py` and `stage-1.md` (which contains `U+2014`). |
| `df05` | Stage 1 committed `88bd5ee`, repaired `4c8a921` (`FINAL`, 8/8 isolated in `20261219T063618-1-isolated-451`). Earlier amend/revision churn motivated `checkout_history.py`. |
| `df06` | Blocked before commit: Coordinator attempted inline PowerShell here-string `$msg = @' ... '@` to `band_packet.py ASSIGN 1 1` twice; **both** attempts failed with `Permission denied: external_directory`. Attempt 2 had zero `C:\...` paths, but both contained `U+2014`. Coordinator posted `**BLOCKED - Stage 1, plan 1.**` (formatted with real U+2014). |
| `toyfix01` | OpenCode SSE event exceeded 10 MiB limit (`interrupted.json`). |
| `toyfix02` | Reviewer wrote literal placeholder `band-ACTION.txt`. |
| `toyfix03` | Dispatch-order / notification visibility block on plan 2. |
| `toyfix04` | Stage 1 `fc3a23d` (8/8, ACCEPT, FINAL); Stage 2 `3ff0d2e` (12/12, ACCEPT); later stopped (`Coordinator stopped in BAND`). |
| `toyfix05` | Connectivity drill: Implementer and Coordinator succeeded (ASCII messages). Reviewer DF04 failed **twice** on `band ... send ... "@aadityameghrajani05/df06-coordinator DRILL VERIFIED <U+2014> Q9"` with `Permission denied: external_directory`. |
| `toyrelay` | Implementer blocked a `NOTE` drill because it was not a valid `DISPATCH` followed by `ASSIGN`. |
| `toyclose` | Reviewer DF04 succeeded via `python -B band_packet.py NOTE reviewer coordinator --words DRILL VERIFIED Q9` (exit 0). Coordinator DF06 failed (exit 1) because `relay_check.py` asked for invalid target `room` instead of `implementer reviewer`. |
| `toynote` | `room` was already fixed to `implementer reviewer`, but Reviewer DF04 pasted the `band_packet.py` command string literally into `band send` directly instead of executing `python -B band_packet.py NOTE ...`. |

Note: `band.exe` is at `C:\Users\aadit\AppData\Local\Programs\jam\bin\band.exe` (native executable, so Python `subprocess.run(["band", ...], shell=False)` passes UTF-8 argv directly without PowerShell 5.1).

---

## 4. Root Cause Proven Against OpenCode 2.5.1

A local loopback mock OpenAI-compatible server (using the installed `opencode.exe` v2.5.1, isolated temp `USERPROFILE`/`HOME`/`XDG_*`, fake `band.cmd`, and the exact `permissions` array generated by `band_run.py:options()`) reproduced the exact error:

`{"error":{"type":"permission.rejected","message":"Permission denied: external_directory"},"content":[]}`

| Shell command tested | Result |
| --- | --- |
| `echo "DRILL VERIFIED - Q9"` (ASCII hyphen) | OK |
| `echo "DRILL VERIFIED <U+2014> Q9"` (em-dash) | **DENIED (`external_directory`)** |
| `echo "DRILL VERIFIED <U+2013> Q9"` (en-dash) | **DENIED (`external_directory`)** |
| `echo "it<U+2019>s ok"` (curly apostrophe) | **DENIED (`external_directory`)** |
| `echo "<U+201C>hi<U+201D>"` (curly quotes) | **DENIED (`external_directory`)** |
| `$msg = @'\nhello world\n'@; echo ok` | OK |
| `$msg = @'\nhello <U+2014> world\n'@; echo ok` | **DENIED (`external_directory`)** |
| `band ... send ... "@aadityameghrajani05/df06-coordinator DRILL VERIFIED - Q9"` | OK (`FAKE_BAND_OK`) |
| `band ... send ... "@aadityameghrajani05/df06-coordinator DRILL VERIFIED <U+2014> Q9"` | **DENIED (`external_directory`)** |
| `python -B band_packet.py ASSIGN 1 1` | OK |
| `python -B band_packet.py NOTE reviewer coordinator --words DRILL VERIFIED Q9` | OK |
| `python -B ../../packet.py ASSIGN 1 1` | OK |
| `echo "<U+00A7><U+00A7> 1-2"`, `a <U+2192> b`, `a <U+00D7> b`, `caf<U+00E9>` | OK |
| `echo @aadityameghrajani05/df06-coordinator ok`, `echo stage-1/`, `echo GET /exposures` | OK |
| `echo "{CHECKS}/foo.txt"` (allowed path) | OK |
| `echo "C:/Windows/System32/cmd.exe"` | OK |
| `echo "DRILL VERIFIED <U+2014> Q9"` with `external_directory: * -> allow` | OK, **but PowerShell 5.1 printed `DRILL VERIFIED - Q9`** (mutated `U+2014` to `-` and `U+2019` to `'`) |

**Mechanism:** On Windows, OpenCode 2.5.1's portable shell scanner rejects Unicode typographic dashes/quotes (`U+2013`, `U+2014`, `U+2018`, `U+2019`, `U+201C`, `U+201D`) because PowerShell 5.1 treats them as syntax delimiters, and fails closed by requesting `external_directory: *`. Because `opencode.json` denies `external_directory: *` (except `kickoff/*` and `checks/*`), the shell call is rejected even with zero paths in the command. Allowing `external_directory: *` would weaken workspace isolation AND still let PowerShell 5.1 silently corrupt verbatim spec text.

---

## 5. Edits Applied in This Session

Security boundary was kept intact (`external_directory: *` remains `deny` except `kickoff/*` and `checks/*`). No edits were made to `starfield-buildathon-2026/`, `factory/`, or `infrastructure/.local/runs/*`.

1. `infrastructure/band_run.py` (`windows_task`, lines 166-182):
   - Replaced `"Use direct room text. On Windows send each message as a single inline string using Python subprocess with an argument list and shell=False."` with `"Use band_packet.py for all room messages; never call band send directly. The local packet helper handles Windows quoting and directed BAND delivery."`
   - Added explicit rule: keep every shell command strictly plain ASCII (no `U+2013`, `U+2014`, `U+2018`, `U+2019`, `U+201C`, `U+201D` in `git commit -m`, `python -c`, `echo`, or any shell argument); use `Write` for UTF-8 draft files (`band-ASSIGN.txt`, etc.) or `git commit -F`.
2. `infrastructure/packet.py` (`show_state`, lines 345-347):
   - Added the same concise plain-ASCII / no-direct-`band send` warning to `STATE` output.
3. `infrastructure/relay_check.py` (`problem`, lines 16-23):
   - Reworded the connectivity drill prompt to say explicitly: run `python -B band_packet.py` in the shell once per seat; never call `band send` directly; keep shell commands plain ASCII. Kept total length well under `packet.py`'s 1,600-char check.
4. `infrastructure/test_band_run.py` (lines 86-130) and `infrastructure/test_relay_check.py` (lines 10-16):
   - Added assertions verifying `windows_task()`, `STATE`, and `relay_check.problem()` forbid direct `band send`, require plain-ASCII shell commands, stay under length limits, and contain no smart dashes/quotes themselves.
5. `infrastructure/handoff-recovery.md` (lines 11-13) and `infrastructure/opencode-routing.md` (line 58):
   - Updated the DF04/DF06 diagnosis and recorded the `toyfix05`/`toyrelay`/`toyclose`/`toynote` findings.

Note: `band_run.py` checks `band_packet.py` byte-for-byte via `verify_tools()`, so these edits apply to **newly initialized** runs (`band_run.py <new> init` + `transport`), not archived runs.

---

## 6. Verification Completed

- `Set-Location infrastructure; python -B -m unittest -b test_infrastructure test_band_run test_relay_check test_quota_acp` -> **30/30 OK**
- `Set-Location infrastructure; python -B -m unittest -b test_handoffs test_checkout_history` -> **9/9 OK** (requires running outside a restricted Windows sandbox that blocks MSYS `sh.exe` `NtCreateDirectoryObject: 0xC0000022` for Git's `reference-transaction` hook)
- `python -B -m unittest discover -s factory -v` -> **14/14 OK**

No live BAND room run has been executed since these edits.

---

## 7. What Was NOT Accessible

These two URLs could **not** be loaded by the browser agent because Chrome remote debugging was not enabled (`C:\Users\aadit\AppData\Local\Google\Chrome\User Data\DevToolsActivePort` missing, `ENOENT`):

1. `https://chatgpt.com/s/cx_6b26583207dc81918714e6982b5fd2be` (user says this ChatGPT Astra 6.3 shared chat shows what was previously changed; **not** indexed by web search, completely unread).
2. `https://starfieldlabs.ai/ai-hackathons/dark-factory-hackathon` (only summary details retrieved via web search; live page not rendered).

Ask the user to paste the ChatGPT chat (or save it as `.txt`/PDF in `infrastructure/.local/`) before making conflicting assumptions about prior changes.

---

## 8. Recommended Next Steps for Codex

1. **Review the ChatGPT Astra 6.3 chat** (once the user provides it) and reconcile any changes or blockers not already visible in this repo.
2. **Consider a stronger structural safeguard (optional):** because OpenCode 2.5.1 itself is still unpatched, an agent can theoretically ignore instructions and emit `U+2014` in a `git commit -m` call. Evaluate whether to:
   - Upgrade/test OpenCode >= 2.6 (verify `quota_acp.py` and `transport_probe.py` compatibility first), or
   - Test configuring a different shell / hook / mandate note (do not edit `factory/mandates/*.md` without user/Gireesh approval).
3. **Run a live non-stage connectivity drill** on a fresh room (`toy_rehearsal.py` + `relay_check.py`) to confirm seats execute `python -B band_packet.py NOTE ...` directly (not `band send`) and complete `DRILL VERIFIED` -> `DRILL CLOSED` with zero permission denials.
4. **Verify `fresh_exposure.py` / `band_run.py` on a fresh `exposure` room** (clean empty checkout, fresh sessions, empty memory, `opencode.json` timeouts from `provider-timeouts.json`, verified `band_packet.py` and `band_check.sh`, recording enabled). Monitor read-only (`watch`, `progress`, `meter`) with zero human steering after dispatch.
5. **Handle the uncommitted merge** (`factory/README.md`, `factory/aaditya-band-runbook.md`, `infrastructure/README.md`) only if the user asks.
6. **Before submission (deadline Dec 21, 2026):** follow `starfield-buildathon-2026/docs/participant-guide.md#before-you-submit` on a fresh clone of the public result repo (`harness check`, `harness run --all --mode isolated`, manual `RUN.md` check, `README.md`, `FACTORY.md` with OpenCode token/cost totals, unchanged `room.json`, `usage.json`, presentation, and video).
