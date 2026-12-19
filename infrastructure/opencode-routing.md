# Free OpenCode routes for BAND

## Free route recheck on 19 December, evening IST

OpenCode reported `opencode/deepseek-v4.1-flash-free` and USD 0.00 for each of these three disposable sessions. Times include startup. Token totals come from the local OpenCode session records for these test folders. They do not measure remaining quota.

| Local check | Start IST | Seconds | Input | Output | Reasoning | Cache reads | Result |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Availability | 19:42:53 | 4.9 | 3,921 | 8 | 185 | 1,536 | Exact response |
| Reviewer | 19:49:45 | 16.6 | 6,598 | 122 | 757 | 4,736 | Selected Q9 and invoked the helper with the required target |
| Coordinator | 19:50:39 | 18.2 | 4,635 | 234 | 473 | 6,656 | Issued the Q9 close to Implementer and Reviewer |

The last two calls ran the actual OpenCode shell tool against the local packet helper in separate temporary folders. A test double checked the exact BAND arguments and exited before network delivery. The Coordinator received a test copy of the correct answer. Both calls completed without an external-directory denial. These are independent command tests. They cannot count toward a BAND exchange, a graded stage or a room export. Include none of these usage records in the submission.

## Results on 19 December 2026

Each test ran OpenCode 2.5.1 from a disposable folder under `infrastructure/.local/tmp`. The request asked the model to run `python -B band_packet.py --help`. I checked for the actual help text and tool activity. These times include process startup and one command. They do not estimate how long a stage will take or how many requests remain.

| Order | Route | Elapsed | Result |
| --- | --- | ---: | --- |
| 1 | `opencode/deepseek-v4.1-flash-free` | 10.0 s | Terminal command succeeded after reset |
| 2 | `openrouter/nvidia/nemotron-3.5-super-vl:free` | 7.6 s | Same command succeeded |
| 3 | `github-copilot/auto` | 8.0 s | Same command succeeded under the owner's included allowance |

Use these in that order with `--auto` during initial setup. This selection assumes the owner keeps paid Copilot usage disabled. The agent session must actually confirm the selected option. [GitHub documents Auto for Student accounts](https://docs.github.com/en/copilot/how-tos/copilot-on-github/set-up-copilot/configure-access-to-ai-models). Record the actual models behind Auto in the OpenCode usage totals.

The fastest single test was the OpenRouter route. It previously reached a daily free limit. Keep one active connection. [OpenRouter documents that multiple accounts or keys do not raise its global rate limits](https://openrouter.ai/docs/api_reference/limits). Its [free router](https://openrouter.ai/docs/guides/routing/routers/free-models-router) can select different models on different calls. A fixed model is easier to reproduce and report for the hackathon.

A second no-tool availability check on 19 December hit the OpenCode free quota after 3.5 seconds. The selected OpenRouter free route timed out after 55 seconds. Its remaining quota is unknown. The [fresh Toy runs](handoff-recovery.md) used the user's existing Copilot Auto connection with paid overages disabled by the account holder.

| Run | Actual model IDs from OpenCode | Assistant steps | Reported cost, USD | Limitations |
| --- | --- | ---: | ---: | --- |
| toyfix01 | `github-copilot/gpt-6-luna` | 168 | 0.100566 | One failed response lacked cost. Snapshot at 07:06:45 UTC. |
| toyfix02 | `github-copilot/mai-code-2-flash`, `github-copilot/gpt-6-luna` | 80 | 0.031688 | Snapshot at 07:17:28 UTC after all turns ended. |
| toyfix03 | `github-copilot/gpt-6-luna` | 282 | 0.177300 | Partial snapshot at 07:31:25 UTC. Two failed responses lacked cost. Later queued turns are excluded. |
| toyfix04 | `github-copilot/gpt-6-luna` | 193 | 0.127368 | Partial snapshot at 07:54:13 UTC, before Stage 2 acceptance. |

The Toyfix04 snapshot counted 579 input tokens, 29,773 output tokens, 43,104 reasoning tokens, 7,987,448 cache reads and 201,191 cache writes across three sessions. The 07:44 snapshot used the same session IDs and is already included. The exact configured route in the frozen mandates is `github-copilot/auto`. Document both that selection and the underlying session models.

## Handling a stalled model connection

During Toyfix04, OpenCode recorded HTTP 200 followed by `provider.transport` and `ECONNRESET`. The Coordinator's first two failed requests lasted 633 and 632 seconds. The Implementer's first failed request lasted 632 seconds. This interrupted the stream after a response had started. All three seats remained connected to BAND. The Implementer subsequently finished a turn without operator intervention.

On the next availability check, OpenCode's free model returned a quota error in 3.2 seconds. The configured OpenRouter free route did not answer within 55 seconds. The included Copilot Auto route completed a Python version check in a separate folder in 7.9 seconds. No operator message was sent to a seat.

I also checked three additional routes from the installed catalog in disposable projects. Each request asked for one shell command, `python -B --version`. The elapsed times include startup. No model from this table was added to automatic routing.

| Free route | Elapsed | Observed result |
| --- | ---: | --- |
| `opencode/mimo-v2.6-flash-free` | 6.3 s | Quota error |
| `openrouter/z-ai/glm-5.3:free` | 70 s | CLI probe timed out, capacity unknown |
| `openrouter/nvidia/nemotron-3.5-lightning:free` | 70 s | CLI probe timed out, capacity unknown |

For workspaces initialized **after Toyfix04**, `band_run.py` stores provider limits in `provider-timeouts.json` and the ignored project configuration. I selected 45 seconds for headers, 45 seconds between streamed chunks and 120 seconds per individual provider request. These are per-request safeguards. They do not limit shell tools, the isolated suite or an entire agent turn. OpenCode may retry internally. A slow legitimate response can hit these limits, and expiry cannot guarantee recovery. The original Toyfix04 configuration remains unchanged.

OpenCode documents the [project provider settings](https://opencode.ai/docs/config/#providers) and the [timeout fields](https://opencode.ai/config.json). Run `python -B transport_probe.py` from `infrastructure` to verify the installed client. The test uses a temporary project, a dummy key and a loopback-only HTTP fixture. With a one-second target, OpenCode 2.5.1 closed the stalled stream in 1.03 seconds, the connection waiting for headers in 1.00 second and the request limited by total duration in 1.00 second. Those measurements are local. The new timeouts have not yet completed a live four-stage rehearsal.

These figures are the sum of OpenCode estimates for three observed sessions. The provider account statement is the source for billed amounts and remaining allowance. A streaming error with HTTP 200 and a 10 MiB event limit is a different failure from a quota rejection. Replaying work after tool use would risk duplicate edits or messages.

The laptop also has Ollama and `gemma4:e4b`. The model files are roughly 6.6 GB. The RTX 4050 reports 6,141 MiB total VRAM, and Docker needs memory for the browser and isolated checks. [Ollama recommends at least 64K context for OpenCode](https://docs.ollama.com/integrations/opencode). I excluded local inference from DF05. Sustained three-seat tool calling with a local model remains untested.

## What the adapter does

The [runtime adapter](quota_acp.py) relays BAND's Agent Client Protocol requests. On an explicit quota error **before any work or output**, it requests the next model in the same session and verifies OpenCode's selection. Only then can it retry that failed request. No extra human message enters the room. The adapter writes route events under the private run in `providers-ROLE.jsonl`.

If a turn has already produced work, repeating it could send a second assignment, commit twice or duplicate a review. The adapter preserves that turn. A partial failure, an ambiguous switch, a provider prompt or exhaustion of the last route can still interrupt the run. No key rotation or automatic purchase is configured. If the last route is exhausted, preserve the room and report that fact. Never issue a second stage task to recover a failed turn.

## Workspace changes verified before DF05

- DF04 and DF06 stopped before any code was committed with `Permission denied: external_directory`. Local loopback testing against OpenCode 2.5.1 confirmed that Unicode smart dashes/quotes (U+2013, U+2014, U+2018, U+2019, U+201C, U+201D) in Windows PowerShell shell commands trigger `permission.rejected: external_directory` even with zero paths (`echo "DRILL VERIFIED <em-dash> Q9"` is denied while the ASCII hyphen passes, and PowerShell 5.1 rewrites them even when allowed). All `stage-1.md`..`stage-4.md` titles contain U+2014. DF04 also called `../../packet.py` outside the checkout. Future runs use `band_packet.py` and `band_check.sh` at the checkout root with UTF-8 draft files (`shell=False`, bypassing PowerShell 5.1) and explicitly instruct seats to keep every shell command plain ASCII and never call `band send` directly. Only these two verified files and `opencode.json` are excluded locally. They stay outside the stage directories. The original permission boundary (`external_directory: *` denied except `kickoff/*` and `checks/*`) remains enabled.
- An empty checkout must have no previous commits or tracked files. Setup verifies the exact helper bytes and runtime settings and rejects any extra entry, even one ignored by Git. After dispatch the team's original stage, Git and report checks still apply.
- Python bytecode writes are disabled for the seat processes. Incomplete rejection or repair notes fail locally before transmission. The first-stage instructions clarify that a predecessor is required only from Stage 2 onward.
- A fresh clone of the earlier unscored Toy service at `d9ee15e` passed all eight checks through `wsl.exe -d Ubuntu --exec bash band_check.sh 1`. The [isolated report](.local/runs/bridge01/band-work/checks/20261219T054401-1-isolated-434/report.json) and the original service history are preserved. The checkout stayed clean.

## Observe the run

In PowerShell under `infrastructure`, use the following read-only room operations. Model snapshots contain cumulative totals. Never sum successive snapshots.

```powershell
python -B band_run.py df05 watch
python -B band_run.py df05 meter
git -C .local/runs/df05/band-work/result log --all --oneline -5
Get-ChildItem -Path .local/runs/df05/band-work/checks/*/report.json
```

The room is **Dark Factory - Exposure df05**. Watch Chat for ASSIGN, ACK, READY, REJECT, FIXED, ACCEPT and FINAL. The seats do not use the Work board. The operator reserves a dispatch receipt before sending and checks each complete stage before releasing the next task. Never rerun the launch command against an existing receipt.
