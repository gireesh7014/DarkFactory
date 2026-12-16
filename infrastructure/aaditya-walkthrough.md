# How Aaditya’s Dark Factory infrastructure worked

**Toy rehearsal · 15–16 December 2026 · All times in India Standard Time (IST)**

We gave three BAND agents a small job. They had to build a shared counter, add a web page, handle simultaneous clicks and finally support increments of different sizes. By the end, a fresh local clone started all four services independently and passed every required Toy check. The full BAND download matched the room and the Git history.

**The main lesson was that a passing application and an autonomous team are two different things.** The agents produced working software. The practice operator still had to recover from model limits, flag a wrong Docker command and request a complete handoff. Those interventions are visible in the evidence. We need another rehearsal with Gireesh’s final instructions before relying on this setup for a scored run.

This document explains the work from the original plan to the final clone. “We” refers to the preparation work Aaditya carried out with Codex. The three named seats below are the actual BAND agents. The word **operator** means a human-side action, including actions Codex carried out on Aaditya’s behalf.

| If you want to understand… | Start here |
|---|---|
| Who did what and how the tools fit together | [The design](#1-the-design) |
| How the machine and model choices were tested | [The machine](#2-the-machine) and [the model trials](#3-the-model-trials) |
| How to tell whether the tests themselves work | [The baseline](#4-the-baseline) |
| How the agents shared work | [The BAND room](#5-the-band-room) |
| What actually happened, including mistakes | [The four stages](#6-the-four-stages) |
| Why the export and usage files matter | [The evidence](#7-the-evidence) |
| What the final validation proved | [The clean clone](#8-the-clean-clone) |
| How to check the saved work and prepare for integration | [Rechecking](#9-rechecking) and [next steps](#10-next-steps) |

## 1. The design

### We started with the rules

The first step was to read the [participant guide](../starfield-buildathon-2026/docs/participant-guide.md), the [organizer’s CLI](../starfield-buildathon-2026/harness/cli.py) and the [sample Toy mandates](../starfield-buildathon-2026/challenges/toy/mandates). A mandate is the standing instruction for one agent. A stage specification tells the agents what to build on that particular assignment.

The guide’s four eligibility gates shaped what we collected.

| Gate | What it asks | How we checked it in practice |
|---|---|---|
| 1 | At least three distinct BAND seat identities, with matching mandate files and declared runtimes and models | Matched the three senders in the download to the filenames and headers |
| 2 | Actual two-way communication between at least two seats through addressed messages | Checked directed mentions in both directions. All three pairs exchanged messages |
| 3 | Stage 1 builds and serves from a clean container using its launch instructions | Built the committed folder in isolation, inspected the documented command and tested startup and health separately |
| 4 | Generic mandates and an implementation that meets the specification without targeting the tests | Compared the mandate bodies with the published samples and used the official checker. The offline scan covers only part of this gate |

We wrote [PLAN.md](PLAN.md) before implementation. It divided the work into seven modules with separate acceptance criteria. This allowed us to test the machine, models and evaluator even while the final agent instructions were still being developed.

| Module | Practical question | Detailed record |
|---|---|---|
| B1 | Can another machine start the required tools? | [Setup](environment-setup.md) |
| B2 | Can a hosted model diagnose and fix a problem using tools? | [Model trials](model-benchmark.md) |
| B3 | Can three real seats work in the same checkout? | [Workspace](workspace-setup.md) |
| B4 | Can we trust and interpret an official report? | [Evaluation](evaluation-guide.md) |
| B5 | What happens when a process, build or provider fails? | [Test results](infrastructure-test-results.md) |
| B6 | Will the result still work after cloning it elsewhere? | [Rehearsal](submission-rehearsal.md) |
| B7 | Can we trace the work, elapsed time and model use? | [Evidence and metrics](execution-and-metrics.md) |

### Who owned each part

- **Aaditya** owned the machine, model access, runtime settings, shared workspace, Docker, harness execution, evidence and validation. Aaditya connected the provider accounts, confirmed the Google free tier and downloaded the final BAND session.
- **Codex** prepared the infrastructure scripts and documentation, operated the practice workflow, checked the results and recorded recovery steps. The operator-side rehearsal notes are private practice material.
- **The BAND Implementer** wrote and committed the Toy service changes. The Coordinator delegated the work and the Reviewer ran independent checks.
- **Gireesh** owns the final mandates, collaboration design and autonomous verification strategy in `factory/`. This exercise used the organizer templates. We left his directory and the graded Exposure application untouched.

### How a request moved through the system

```mermaid
flowchart TD
    A["Aaditya dispatches the current Toy spec"] --> B["Private BAND room"]
    B --> C["Coordinator"]
    C -->|"Task, spec and path"| I["Implementer"]
    C -->|"Requirements and check command"| R["Reviewer"]
    I -->|"Commits a complete folder"| G["Shared Toy Git checkout"]
    I -->|"Posts the full commit ID"| R
    R -->|"Checks the same revision"| G
    G --> W["Ubuntu on WSL2 runs the official harness"]
    W --> D["Docker builds and runs the service"]
    D --> T["API, browser and concurrency results"]
    T -->|"Reviewer posts verdict"| B
    B --> E["Full room download"]
    G --> F["Fresh clone and independent validation"]
```

BAND supplies identities, messages and room history. Each seat runs **OpenCode**, the program that lets its hosted model read files, run terminal commands and use Git. A model is the reasoning service behind that program. The **official harness** is a separate Python evaluator invoked from the terminal. It is never a fourth agent.

For example, a Reviewer saying “passed” gives us a message. A Docker report gives us test counts. A Git commit ID connects both to a specific version of the application. We need all three to investigate a result.

## 2. The machine

### Windows and Linux shared one checkout

BAND Desktop and OpenCode ran on Windows. Ubuntu under Windows Subsystem for Linux 2 (WSL2) ran the Python harness and Playwright. Docker Desktop provided the Linux container engine. The Windows directory and its `/mnt/c/…` path in Ubuntu pointed to the same files. This let the Reviewer see the Implementer’s exact commit without copying the repository between machines.

| Component observed during practice | Job |
|---|---|
| BAND Desktop 0.6.3 | Agent identities, room and local workers |
| OpenCode 1.19.3, later 1.19.6 | Coding tools and hosted model connections |
| Git 2.53.0 | Commit history and fresh clones |
| Ubuntu 26.04 and Python 3.14.4 | Linux environment for the organizer CLI |
| Docker Linux engine 29.5.3 | Build each service and run the isolated evaluator |
| HTTPX 0.28.1 and pytest 9.1.1 | HTTP requests and execution of the shipped checks |
| Playwright 1.63.0 and Chromium 153.0.8010.12 | Test the page in a real browser |

These are the versions observed or pinned during this run. The [organizer dependency file](../starfield-buildathon-2026/harness/requirements.txt) and the [installation guide](environment-setup.md) distinguish Python package pins from machine prerequisites.

### We separated reusable files from private results

```text
infrastructure/
  README.md, PLAN.md, guides and scripts        Reusable preparation work
  bin/docker                                    Windows Docker adapter for WSL
  .local/                                       Ignored by the preparation repository
    starfield-buildathon-2026/                  Verified Linux-friendly release copy
    venv/, browsers/, libs/                     Local Python and Chromium dependencies
    bench/                                      Independent model trials
    band-work/
      scaffold/                                 Unmodified baseline exercise
      toy-result/                               Separate Git repository used by all seats
      checks/                                   Reports, logs, screenshots and shared lock
      clones/                                   Fresh validation checkouts
```

This distinction explains why the preparation branch and the Toy repository have different commit IDs. The outer repository tracks reusable infrastructure. The inner repository tracks the agent-built stages and the private evidence needed to rehearse submission. Cloning the preparation branch alone does not reproduce the private room or its history.

### We checked the release before running it

[bootstrap.py](bootstrap.py) checks a pinned SHA-256 fingerprint of the organizer manifest, then checks the 54 listed files. SHA-256 gives a file a content fingerprint so an unintended edit is detectable. Windows checkouts can change line endings. The script handles that difference when reading the source and writes the private copy with Linux line endings. It verifies the copied bytes and rejects unexpected files on subsequent setup runs.

This kept the supplied release unchanged. It also made a damaged or modified test installation easier to distinguish from a service failure.

### We made the environment reproducible

On a new machine, follow [the Windows prerequisites](environment-setup.md#windows-host) first. Start in `infrastructure/`. The Windows checks establish whether the programs and the signed-in BAND daemon are reachable.

```powershell
git --version
python --version
node --version
opencode.cmd --version
band preflight
band doctor
docker version --format '{{.Server.Os}} {{.Server.Version}}'
python -B bootstrap.py
```

Then, from the same directory in Ubuntu, the setup sequence is as follows. The first line is for a minimal Ubuntu installation missing browser libraries.

```bash
bash browser-libs.sh
bash setup.sh
source env.sh
python -m pip check
```

[setup.sh](setup.sh) creates an isolated Python environment, installs the official dependencies, installs Chromium and opens a small page to check that the browser actually starts. [env.sh](env.sh) selects that environment for later commands.

Three machine-specific problems mattered.

| Symptom | What was wrong | What fixed it |
|---|---|---|
| Chromium was installed but could not launch | The minimal Ubuntu image lacked shared libraries | [browser-libs.sh](browser-libs.sh) placed the dependencies under ignored storage. The browser launch and page-title checks then passed |
| Ubuntu could not locate a working Docker connection | Docker Desktop worked from Windows, but this Ubuntu installation lacked the Linux Docker socket | [bin/docker](bin/docker) translates Windows-mounted host paths and invokes `docker.exe`. The wrapper loads it through `env.sh` |
| Host pytest failed in `tmpfile.truncate()` before giving a usable result | pytest’s temporary capture files were on the Windows-mounted filesystem | The environment stopped forcing the temporary directory onto that mount. Linux handled temporary capture files while reports stayed under `.local/` |

An important boundary remains. Docker isolated the **service under test**. OpenCode ran commands on the host. Restricting BAND permissions and choosing a working directory do not sandbox every shell command. Use a dedicated execution account without unrelated secrets for the next deployment.

## 3. The model trials

### Why we tested the models before assigning seats

A model appearing in a provider’s list tells us very little about whether an agent can run a command, understand a failure, edit the correct file and verify the repair. We used a small unrelated SQL debugging task to test that sequence without creating any graded application code.

[benchmark.py](benchmark.py) created a separate Git directory per launch. The starting query counted visits. The required result counted **distinct days with positive activity per person**. Someone with two visits on the same day should contribute one day. People without qualifying activity should disappear, and the results needed a defined sort order.

The model had permission to edit the query and run a specific verification command. A successful trial required the first terminal check to fail, a real edit, a successful rerun and a correct answer on a second dataset. The second dataset made it harder to pass by fitting only the examples. The long-input variant added irrelevant labels to test whether the model stayed focused.

### What happened on the free routes

These are measured wall-clock times from 15 December, including startup, tools and retries. The samples are too small to predict typical response time. Prices below are fields OpenCode reported during the benchmark. A dash means the trial supplied no usable estimate.

| Exact runtime route | Observed result | Seconds | Reported USD |
|---|---|---:|---:|
| `opencode/deepseek-v4.1-flash-free` | Passed the normal and long tasks | 157.14 and 21.00 | 0 |
| `opencode/hy4-flash-free` | Passed 6 of 7 launches, including three overlapping runs with staggered starts | 28.23–31.81 on successes | 0 |
| `openrouter/z-ai/glm-5.3:free` | Upstream HTTP 429 before tool use | 41.13 | — |
| `openrouter/nvidia/nemotron-3.5-super-vl:free` | Passed both datasets and the terminal sequence | 15.83 | 0 |
| `google/gemma-4-31b-it` | First call rejected the original key. After reconnection the query was correct but the run timed out | 10.98 and 180.12 | — then 0 for recorded steps |
| `google/gemini-3.5-flash-lite` | Passed after Aaditya reconnected Google using a confirmed free-tier project | 49.22 | 0.01125236 |
| `google/gemini-3.8-flash` | High demand, timed out before a completed tool call | 180.18 | — |

The initial choice was Hy4. Its successful runs were relatively consistent, and all three overlapping launches worked when started four seconds apart. Starting all three at once caused one local OpenCode database lock after 1.01 seconds. Staggering helped that local issue. It could not increase a provider’s daily limit.

The OpenRouter and Google trials came later, after the first live quota failure. **Nemotron** was the strongest open-weight recovery candidate in this exercise. It repaired a real service fault and completed the Stage 2 implementation. **Gemini Flash-Lite** was a practical hosted fallback on the confirmed free Google project. We do not classify Gemini as open-weight. The [benchmark notes](model-benchmark.md) link to published model weights, pricing and commands for repeating individual trials.

Aaditya entered provider credentials locally through OpenCode’s `/connect` flow. No paid fallback or credit purchase was selected. A free project can still return a rate-limit error. Recheck the account tier, route availability and data policy before any future trial.

## 4. The baseline

### We tested the evaluator with a known failure

Before trusting the agents’ scores, we ran the organizer’s untouched scaffold. A scaffold is a starter service that deliberately lacks the completed counter. Its health and reset checks work. The expected result is **2 of 8 passing, 6 failing and no Stage 1 claim**.

These commands run from Ubuntu in `infrastructure/`. They rebuild the negative control and save new reports. They do not dispatch an agent.

```bash
bash toy.sh baseline isolated
bash toy.sh baseline host
```

The isolated run produced the expected result. The first host attempt failed in pytest’s temporary-file handling. After the Linux temporary-storage fix, host mode also produced 2/8. This was useful because a browser crash, a broken test runner and a correctly detected application failure call for different repairs.

[The wrapper](toy.sh) counts this baseline as successful only when the exact expected failure is observed. A normal candidate service receives no such exception.

### We separated three kinds of checks

| Operation | What happens | What it can tell us |
|---|---|---|
| `bash toy.sh check` | The official offline checker inspects the repository and room | Missing files, mandate names, message exchange and known credential patterns |
| `bash toy.sh 1 host` | Docker starts the service on a local port. Tests run on the host | Useful for diagnosing service and browser problems. Outbound access can still work |
| `bash toy.sh 1 isolated` | The service and test runner share an internal Docker network | Tests runtime behavior without relying on public internet access |

The number selects a complete folder. Use `all` to evaluate every available folder. The wrapper loads the environment, verifies the release, acquires a shared file lock and gives each attempt a new output directory. The lock ensures two reviewers or operators cannot accidentally run heavy official checks at the same time when they use this wrapper in the same Ubuntu environment.

### We also tested failures deliberately

[stress.py](stress.py) ran eight local checks. It captured a nonzero process exit, detected a timeout and recognized a Docker build with a deliberately missing `COPY` source. It inspected the running service for the 2-CPU and 3-GiB limits, an internal-only network and no default IPv4 route. It checked health before and after a container restart.

All eight observations passed. The timeout exercise was a short controlled subprocess test. It did not demonstrate that a real hour-long agent job would survive. The live run later exposed a different failure mode when free model capacity ran out.

## 5. The BAND room

### We created three separate identities

[seats.ps1](seats.ps1) has three actions. `Prepare` creates the independent Toy Git checkout, adds the starter files and copies the sample mandates. `Probe` checks the runtime configuration with a dry run. `Create` provisions the BAND identities and installs the instructions. Existing seat names are skipped and need separate inspection.

| Seat | Local BAND session | Work observed |
|---|---|---|
| Coordinator | `toy-coordinator` | Sent tasks to both seats, requested independent checks and received verdicts |
| Implementer | `toy-implementer` | Used the terminal, wrote Toy files, committed changes and reported revisions |
| Reviewer | `toy-reviewer` | Checked the delivered revision, ran the official evaluator independently and reported the result to both peers |

Each mandate kept the organizer’s sample body. Its header recorded OpenCode, the active model ID and the hosted provider. We left reasoning effort at the runtime default. The setup restricted BAND grants such as sending as the owner, managing credentials and accessing unrelated chats.

We created the private room **Dark Factory - Toy practice** with those three identities and the signed-in human. Both sides of a handoff used full owner-qualified mentions. A display name in plain text can look like a handoff without actually addressing that agent. The full export later let us check the difference.

For a **new, separate practice setup**, [workspace-setup.md](workspace-setup.md) gives the exact PowerShell commands for provisioning, creating the room, checking permissions and selecting models. The existing checkout contains a finished history. Preserve it instead of running `Prepare` there again.

### The stage loop

1. The operator gave Coordinator the current task, complete spec, workspace path and check command.
2. Coordinator was expected to forward the whole assignment to Implementer and Reviewer. This mattered most when a requirement was easy to lose in a summary.
3. Implementer built the current folder, committed it and posted the full Git commit ID, also called a SHA. Starting with Stage 2, the agent copied the previous complete folder forward, leaving the older folder frozen.
4. Reviewer independently ran the official command and reported the revision and verdict. An operator check was useful for diagnosis but could not replace this step.
5. We compared the report, Git history, launch command and room messages before opening the next spec. If anything disagreed, we kept the evidence and resolved it during practice.

From inside the Toy checkout, the Stage 2 check looked like this.

```powershell
wsl.exe -d Ubuntu --exec bash ../../../toy.sh 2 isolated
```

The three parent-directory steps lead from `toy-result/` through `band-work/` and `.local/` back to `infrastructure/`. Running the same wrapper from the infrastructure directory needs only `bash toy.sh 2 isolated` in Ubuntu.

### What the dispatcher can enforce

We strengthened [practice.py](practice.py) as we found problems. Its current version checks the room participants and their local connections, prevents a duplicate dispatch receipt and inspects the previous stage before reading the next specification. It requires a clean stage workspace, a committed `RUN.md` and an isolated report for the current Git revision. It also catches a Docker build line that explicitly names the wrong stage.

[review.py](review.py) calls the organizer’s report validator. It checks the source fingerprint, revision, track, execution mode, completion state, claims and required next-stage probes. We moved this verification into Ubuntu after seeing the same source files produce different digest results when sorted on Windows. The verifier now runs on the platform that generated the reports.

The dispatcher writes its receipt before sending. A receipt proves that delivery was attempted. Check the room to confirm delivery and read the actual delegation and verdict. Software cannot infer a high-quality review from the presence of a commit ID alone.

### How to read the commands in a new practice run

These examples assume a new room, a fresh checkout, live sample seats and a PowerShell variable named `$room` containing the new room ID. Run them from `infrastructure/` at the corresponding point in the workflow. Leave the completed room alone.

| Command | Effect |
|---|---|
| `band room participants $room` | Lists the human and seat identities so the operator can spot an unexpected participant |
| `python -B practice.py $room 1` | Sends the first Toy assignment. It consumes free quota when the agents respond |
| `git -C .local/band-work/toy-result status --short -- "stage-*"` | Shows any stage files that differ from committed history |
| `git -C .local/band-work/toy-result rev-parse HEAD` | Prints the complete ID of the current commit for comparison with the room |
| `wsl -d Ubuntu --exec bash toy.sh verify isolated 1` | Finds an existing passing report for that commit and checks it without starting another build |
| `python -B usage.py $room` | Saves an OpenCode usage snapshot while the current sessions are still identifiable |

For each later dispatch, change the stage number only after the previous folder is final and the independent review matches it. The scripts are specific to the practice track.

## 6. The four stages

The timestamps below come from the saved room and Git history. A handoff time is the first Implementer message quoting the accepted revision. The review time is the first matching independent pass. The dates change at midnight.

| Stage | Dispatch | Accepted revision committed | Implementer handoff | Reviewer pass |
|---|---|---|---|---|
| 1 | 15 Dec 20:47:03 | `2714e00` at 23:18:15 | 23:18:52 | 23:25:11 |
| 2 | 15 Dec 23:29:59 | `fa46553` at 23:32:50 | 23:38:37 | 23:40:11 |
| 3 | 15 Dec 23:41:41 | `5b08092` at 23:58:28 | 23:59:16 | 16 Dec 00:02:44 |
| 4 | 16 Dec 00:03:09 | `414998a` at 00:16:25 | 00:17:50 | 00:23:27 |

### Stage 1 · A small HTTP bug exposed two infrastructure risks

The service needed one shared counter, a health response, a way to read the current value, an increment operation and a reset for tests. The initial implementation, `ee985ee`, passed seven checks. The next commit, `656842a`, changed request dispatch but still passed only seven. A fresh local clone reproduced the same failure.

**What failed.** A client sent a POST request with the two-byte JSON body `{}` and reused its connection for a GET. The server had left those two bytes unread. The next request looked like `{}GET` to the HTTP parser, which returned 501. This explains why looking at the GET handler alone did not resolve it.

**Why 7/8 was misleading.** The [official claim calculation](../starfield-buildathon-2026/harness/report.py) allows a stage claim when each required suite reaches its weighted pass threshold of 50%, subject to the other stage rules. The early report had `claimed_stage = 1` but `highest_contiguous = 0`. The second field counts completely passing suites from Stage 1 onward. Our full Toy rehearsal required every mandatory check to pass before advancing.

**What interrupted recovery.** The Implementer and Reviewer hit the OpenCode free limit. We preserved the failed commits, logs and room. Aaditya connected OpenRouter and Google and replaced an invalid Google key through OpenCode. We tested those routes with the same SQL task described above. We moved Implementer to free Nemotron and Coordinator and Reviewer to Gemini Flash-Lite.

[switch_practice.py](switch_practice.py) preserves the old session mapping and a snapshot of the previous settings, checks that the mandate bodies are still the sample instructions, updates model headers and BAND settings, and avoids restarting seats whose settings already match. Its local OpenCode configuration stays out of the Toy commit. We used these switches only for practice.

**What fixed the service.** The Implementer consumed the request body before processing the next request. Commit `2714e00` passed 8/8. Reviewer independently confirmed the same revision. The Stage 2 probe failed as expected because this API-only folder did not yet have a web page.

There was also an attribution issue. The first agent commit inherited the Windows host’s Git identity. Later commits explicitly set the Implementer name and a non-private example email per commit. We retained the original history so the room and Git timestamps could still be compared.

### Stage 2 · A working page still needed a completed handoff

The Implementer added a page that loaded the value from the server. Clicking **Increment** sent one request and displayed the returned integer. A reload had to show the current shared value, including changes from another client. The stage served its page locally so it could work inside the isolated network.

The agent committed `fa46553`. OpenRouter then exhausted the account’s 50-request daily free allowance before the handoff finished. We stopped the daily-limit retry loop, preserved the commit and moved only Implementer to the confirmed Google free project. The operator asked it to resume at verification and handoff. Rebuilding the application from scratch would have discarded useful progress.

Implementer and Reviewer each verified the same revision. The score was **8 API checks plus 4 browser checks, 12/12**. The Toy evaluator deliberately skips its Stage 2 next-stage probe because the next requirement concerns concurrency.

All three workers now shared one Google quota. Logs showed a limit of 250,000 input tokens per minute. Some individual turns carried roughly 52,000–77,000 tokens of context. Four 65,000-token turns would need 260,000 tokens, which illustrates how quickly short-looking replies could exhaust the minute allowance. This is why the brief benchmark could not predict the full run.

### Stage 3 · The service passed while the instructions were wrong

Twenty clients had to increment together without losing work or receiving duplicate returned values. Starting at 7, the returned numbers should cover 8 through 27 exactly once, regardless of arrival order.

The earlier service already protected the shared update with a lock. The agent copied it forward, and the concurrency suite passed. Comparing the final Stage 2 and Stage 3 directories showed that only `RUN.md` differed. Reusing working behavior was appropriate here.

We found two separate evidence problems.

1. **The first report named the preceding revision.** The agent had run a check against uncommitted Stage 3 files. A working-tree report records the latest commit even if the service files have changed since that commit. We required a clean stage tree and a new report after the commit.
2. **The first committed instructions built the wrong folder.** Commit `7816145` passed 14/14 when the harness built Stage 3 directly. A person following its copied `RUN.md` would have built Stage 2. The operator flagged this in the practice room. Implementer corrected the path in `5b08092`, and Reviewer independently confirmed 14/14 against that new revision.

The launch correction took about six minutes to reach the Implementer’s model while other replies were queued. Repeated standby acknowledgements and rate-limit retries were a measurable operational problem. BAND’s context-compaction command reported that this host did not support it.

### Stage 4 · The complete requirements arrived late

The final stage let a client request an increment amount. From a value of 7, adding 5 should return 12. The default remained 1. Invalid amounts had to leave the value unchanged. Concurrent requests for amounts 1 through 20 had to add exactly 210 in total.

The Implementer delivered `414998a`. The service validated the amount before changing shared state and used the existing lock for the update. The original button still added one. The committed service passed **8 API, 4 browser, 2 concurrency and 10 amount checks, 24/24**.

The Coordinator’s early messages omitted parts of the specification. The operator requested a complete resend, interrupted redundant waiting turns and supplied a temporary byte-identical copy of the dispatch. Coordinator forwarded the complete text to both seats at 00:18:29, after the 00:16:25 implementation commit. Reviewer received those requirements and independently confirmed the final SHA at 00:23:27.

That order matters. The tests establish the behavior we observed. The room also shows that the operator had to repair the handoff. The temporary delivery file stayed out of Git. One smaller limitation remains in the agent’s final `RUN.md`. Its Docker command builds the right folder, but its endpoint example only describes the default increment and omits the optional amount.

## 7. The evidence

### Closing the workers and preserving the room

After the last independent verdict, the three practice workers were stopped to prevent more quota-consuming replies. Two stop operations reported runtime shutdown warnings. Later BAND status showed all three workers stopped without an active runtime process ID. The identities and session history were retained.

Aaditya opened the room in the BAND console and chose **Download → Download full session**. The downloaded file was saved unchanged as `.local/band-work/toy-result/room.json`. This file includes tool events and agent activity that ordinary chat excerpts leave out. We did not construct a substitute from CLI messages.

[room_audit.py](room_audit.py) and the official offline checker examined the export. We also compared the messages with the chronological Git history and the independent reports.

| Question | Observed answer |
|---|---|
| Is this the intended room? | The ID matched the private Toy room, the scope was `full` and all 1,422 event IDs were distinct |
| Who participated? | Coordinator sent 492 events, Implementer 588 and Reviewer 331. The other 11 events came from the human side |
| Did the seats communicate? | All three possible pairs exchanged directed text mentions in both directions |
| Does the export cover the end? | The final agent event was at 00:25:21 on 16 December. The download was generated at 00:32:34 |
| Can we connect the messages to Git? | Implementer and Reviewer each quoted all four accepted full commit IDs |
| Did copying the file change it? | The original and validation clone had identical SHA-256 fingerprints |
| Is it suitable for public sharing? | Keep this rehearsal private. Credential-pattern scans found no matches, but the raw export contains local paths, identifiers and email-like strings |

The 11 human-side messages include four stage dispatches and seven practice follow-ups. That is a useful measure of how much operator support the run needed. The next autonomous rehearsal should track whether each stage finishes with its permitted dispatch alone.

### Why there are two usage records

The official command is `wsl -d Ubuntu --exec bash toy.sh usage` from PowerShell. It invokes [the organizer’s usage collector](../starfield-buildathon-2026/harness/usage.py). This release reads Claude Code and Codex session logs. All three seats ran OpenCode, so the genuine `usage.json` showed zero supported sessions and an empty model map. We retained that result.

For the missing OpenCode accounting, [usage.py](usage.py) mapped each BAND seat to the room’s OpenCode sessions. It retained old IDs across restarts, rejected an ID attributed to multiple seats and deduplicated message IDs within each seat. Exports were read in memory. The script saved aggregate JSON and a Markdown table under ignored storage. Each snapshot covers all remembered sessions, so adding successive snapshots would double-count earlier work.

| Measurement | Observed result | How to interpret it |
|---|---:|---|
| OpenCode sessions | 7 | Coordinator 2, Implementer 3, Reviewer 2 |
| Input tokens | 2,359,419 | Input recorded by OpenCode across the room sessions |
| Output tokens | 62,102 | Output recorded across those sessions |
| Reasoning tokens | 9,109 | Tracked as a separate field |
| Cache reads | 18,718,910 | Reused context, kept separate from fresh input |
| OpenCode catalog estimate | USD 0.95139962 | Approximate runtime valuation. Provider billing was never independently reconciled |
| Elapsed room time | 3 h 40 min 49.865 s | First to last agent event, including pauses and rate-limit waits |

Three steps lacked completion timestamps. These totals describe the records available after the run. We used only the selected free routes and the user-confirmed free Google project. An estimated dollar amount does not establish a charge. The [per-seat breakdown](execution-and-metrics.md) records each provider separately and excludes the synthetic benchmark trials.

## 8. The clean clone

### Why another copy was essential

A service can pass on the original machine because it finds a file that was never committed. A fresh clone includes tracked files only. It also shows whether a team accidentally nested another Git repository or left a dependency outside the submitted folder.

An early clone at `656842a` reproduced the 7/8 failure and revealed missing submission materials. Later, an interim clone at `5b08092` verified startup for the first three complete folders. After the final export, a separate local rehearsal commit, `0508bfa`, added the documentation and evidence to the Stage 4 revision. It contained no application changes.

The final clone contained exactly **19 tracked files**.

| Contents | Count |
|---|---:|
| Practice `README.md` and `FACTORY.md` | 2 |
| Coordinator, Implementer and Reviewer mandate files | 3 |
| Full `room.json` and official `usage.json` | 2 |
| Four folders with `app.py`, `Dockerfile` and `RUN.md` each | 12 |

Local OpenCode configuration, server output, the temporary handoff file, API credentials and test reports stayed outside that selection. This was a private, local Git clone. We did not publish it or submit it to the event.

### What the final run proved

From `infrastructure/`, the command `wsl -d Ubuntu --exec bash toy.sh clone isolated` made a new local clone and checked for symlinks and Git submodules. It ran the official offline checker, inspected the usage structure, then invoked the official Toy evaluator with `--all --mode isolated`. The offline checker passed gates 1 and 2 and the mandate portion of gate 4. The container runs supplied separate startup and behavior evidence.

| Folder built from `0508bfa` | Required checks passed | Next-stage probe | Report duration |
|---|---:|---|---:|
| `stage-1/` | 8/8 | Stage 2 failed as expected | 20.9 s |
| `stage-2/` | 12/12 | Skipped by Toy design | 15.6 s |
| `stage-3/` | 14/14 | Stage 4 failed as expected | 21.8 s |
| `stage-4/` | 24/24 | No later suite | 22.8 s |

The checks are cumulative. The last folder passed 24 distinct required checks. Across four builds, earlier checks ran again, producing 58 successful required test executions. The extra probes ask whether an earlier service already passes the following stage. Under this release, a complete next-suite pass can invalidate the earlier claim. An expected failure on that probe is different from an error starting the runner.

All four reports matched the clone revision and the official summary granted all four claims. The [local report reviewer](review.py) also confirmed full completion without test selection or overshoot.

### Why we launched the services again

The Stage 3 error proved that the harness can build the right folder while a copied launch command directs a person elsewhere. We inspected each `RUN.md` and used [smoke.py](smoke.py) to exercise the reviewed build paths. A smoke test is a short check of basic behavior after startup.

The script used unique image names, detached containers and ports bound to the local machine. It checked health and the counter on every service. Stage 1 received an API increment. For Stages 2–4, Chromium opened the page, clicked the button, checked the updated number and reloaded the page. All passed, and the saved browser captures showed the expected value of 1.

These were automated launches with the adjustments above. The team still needs to follow the exact foreground instructions by hand on a fresh clone of the real submission. The Toy exercise ships its entire suite. A successful Toy run cannot predict the results of held-back tests on another challenge.

## 9. Rechecking

### Inspect this installation without using model quota

Start in Windows PowerShell at the preparation repository root. Run this block once from there. It reads the saved evidence and runs local checks. It does not start the seats, dispatch stages, purchase credits or publish files.

```powershell
Set-Location infrastructure
python -B bootstrap.py
python -B -m unittest -v test_infrastructure
git -C .local/band-work/toy-result log --reverse --oneline
python -B room_audit.py
wsl -d Ubuntu --exec bash toy.sh check
```

Expected results are a verified 54-file release, five passing operator tests, the preserved practice history ending at `0508bfa`, three reciprocal pairs and a successful offline gate check. For an explicit identity check, obtain the correct practice ID with `band room list` and pass it to `python -B room_audit.py --room <room-id>` after replacing the placeholder. Keep the ID out of shared documentation.

### Where to inspect the actual run on Aaditya’s machine

These paths are relative to `infrastructure/`. They are intentionally private. Directory timestamps use UTC, while the chronology above uses IST.

| Evidence | Saved location |
|---|---|
| Original exercise and full BAND export | `.local/band-work/toy-result/` |
| Local stress probe results | `.local/band-work/checks/stress-e912f7fde1/metrics.json` |
| Final OpenCode snapshot | `.local/opencode-20261215T185539Z.json` and the adjacent `.md` table |
| Fresh clone used for validation | `.local/band-work/clones/20261215T190610-430/` |
| All-folder summary and per-folder reports | `.local/band-work/checks/20261215T190618-clone-isolated-430/` |
| Startup result and browser captures | `.local/band-work/checks/smoke-44da6dff7a/` |

To inspect one result, open `summary.json` under the all-folder report directory. Then open `stage-4/report.json` alongside it. Confirm that `state` is `completed`, `mode` is `isolated`, `revision` matches the clone, `pytest_args` is empty and `highest_contiguous` is 4. Check the per-suite collected and passed counts. If they disagree, open the individual suite logs before deciding what to repair.

To repeat the full validation, start Docker Desktop and run `wsl -d Ubuntu --exec bash toy.sh clone isolated` from `infrastructure/`. It creates a **new** clone and reports. From Ubuntu in the same directory, run `source env.sh` and then `python smoke.py <new-clone-directory-name>` using the printed clone’s directory name. These operations require local Docker resources. They do not call the hosted coding models.

## 10. Next steps

### What Aaditya can hand over now

The environment can host three independently identified seats, use hosted models, share one Git checkout, run official checks serially, preserve failures, measure usage and validate a fresh local clone. The reusable scripts and guides are in `infrastructure/`. The original private evidence stays on the practice machine.

Gireesh can use the observed problems when testing his final mandate package. The most useful examples are the repeated standby replies, the missed launch path and the delayed complete Stage 4 handoff. The sample-only provider switcher checks the original mandate bodies, so use BAND’s owner-instruction workflow for Gireesh’s approved replacements. Confirm that the installed instructions match the files the team intends to deliver.

### What we still need to demonstrate

1. **Before the next practice run**, verify free capacity under three sustained sessions, freeze the selected runtime settings and check permissions and Git attribution. Short model trials alone did not predict real capacity.
2. **Run a fresh, integrated Toy rehearsal** with the final mandates and empty seat memory. Check that the full spec reaches both workers before implementation, every verdict identifies the exact revision, and the seats resolve problems without operator hints or retries.
3. **For the judged run**, use a fresh room and empty result repository. The Toy scripts and sample mandates are preparation tools. Follow the official track instructions and keep later specifications closed until the preceding stage is final. Once dispatched, let the agents finish or report the blocker themselves.
4. **For submission**, the team writes its own `README.md` and `FACTORY.md`, records the actual room, handoff and running result, collects the full export and usage, and checks the published repository from a fresh clone. Complete the presentation, video and submission process under the organizer’s instructions. No final footage, public graded repository or submission receipt was produced in this rehearsal.

The best demonstration of the infrastructure is the Stage 3 incident. A green test report was accurate for the service the evaluator built. The launch instructions would still have started the wrong service. Comparing the report, commit and documented command caught the problem before the next stage. That is why the final checklist covers all three.
