# B5 · Test results on 15–16 December 2026

| Check | Observation | Status |
|---|---|---|
| Official package | All 54 manifest entries matched after LF normalization in the private copy | Passed |
| Windows and WSL2 | BAND 0.6.3 signed in, OpenCode 1.19.3 initially and 1.19.6 after reconnect, Ubuntu 26.04, Python 3.14.4, Git 2.53.0, Docker Linux 29.5.3 | Passed |
| Browser | Playwright 1.63.0 launched Chromium 153.0.8010.12 and read the page title after resolving missing Linux libraries | Passed |
| Negative control | Original scaffold returned 2 passes, 6 failures, zero claims in both modes | Passed |
| Failure handling | Intentional process exit, short subprocess timeout and failed Docker COPY were detected | Passed |
| Isolation | Inspected 2 CPUs and 3 GiB, a single internal Docker network, no default IPv4 route and successful health requests before and after restart | Passed |
| Simultaneous launches | 2/3 Hy4 trials succeeded. One local database lock. All three overlapping trials passed with starts spaced four seconds apart | Mitigated |
| BAND | Three connected seats, reciprocal named handoffs, shared checkout, independent terminal checks on specific commits | Observed |
| Identity | First commit inherited host Git identity. Second used explicit Implementer identity | Preserve both |
| Sustained operation | Hy4 hit free limits during Stage 1. Nemotron hit the OpenRouter daily cap in Stage 2. Google retried at a shared 250,000 input tokens per minute | Operator recovery required |
| Operator scripts | Five Windows unit tests passed, including wrong-room and duplicate-event rejection. The initial four passed in Ubuntu too. Verified report digests and rejected a nonmatching revision. Shell syntax passed | Passed |

## Toy execution record

| Revision | Observed result | Disposition |
|---|---|---|
| `ee985ee`, `656842a` | Stage 1 claimed at 7/8, contiguous count zero. A persistent connection returned HTTP 501. A separate isolated clone reproduced the failure at `656842a` | Practice diagnostics, preserved |
| `2714e00` | 8/8. Implementer repaired the fault using Nemotron. Reviewer independently passed the same revision. Next-suite probe failed as expected | Stage 1 accepted |
| `fa46553` | 8 API and 4 browser checks passed. OpenRouter stopped after the commit. Implementer resumed on Gemini and Reviewer independently checked the SHA | Stage 2 accepted |
| `7816145` | The uncommitted run recorded the previous SHA. The committed service then passed all 14 checks but RUN.md still built Stage 2. Operator flagged the launch error to Implementer | Superseded |
| `5b08092` | Implementer corrected the build path. The Reviewer confirmed 8 API, 4 browser and 2 concurrency tests. The Stage 4 probe failed as expected. Stages 1 and 2 were unchanged | Stage 3 accepted |
| `414998a` | The committed Stage 4 service passed all four suites in isolation, 8 + 4 + 2 + 10 checks. The earlier folders were unchanged | 24/24 |

The first Stage 4 delegation omitted the table and concurrency requirements. The operator asked for the full handoff, interrupted redundant standby turns and provided a byte-identical local copy of the original dispatch. Coordinator forwarded the full text to both seats after the implementation commit. The room therefore demonstrates a recovered practice workflow. It does not establish autonomous compliance for a judged run.

## Clean clone validation on 16 December

Practice commit `0508bfa` adds only the full session, official usage, rehearsal notes and three sample mandates to `414998a`. Its 19 tracked files exclude scratch files and local provider settings. The local clone `.local/band-work/clones/20261215T190610-430` passed Git integrity checks and stayed clean. The exported file was byte-identical to the original download. The [usage record](execution-and-metrics.md) includes its digest and elapsed time.

The official offline checker passed gates 1, 2 and the mandate portion of gate 4. The official isolated all-folder run verified startup and the full claim chain through Stage 4. All four reports matched the clone revision. Times are report durations, rounded to 0.1 s.

| Folder | Required tests | Next-suite probe | Seconds |
|---|---:|---|---:|
| Stage 1 | 8/8 | Expected failure | 20.9 |
| Stage 2 | 12/12 | Skipped by Toy design | 15.6 |
| Stage 3 | 14/14 | Expected failure | 21.8 |
| Stage 4 | 24/24 | None | 22.8 |

Evidence is under `.local/band-work/checks/20261215T190618-clone-isolated-430/`. The separate `smoke-44da6dff7a/` check started every folder from the reviewed Docker build paths using unique tags, detached containers and loopback ports. The Stage 1 API increment and all three Chromium click/reload checks passed. Screenshots matched the inspected interim capture showing 1 and the Increment button. This was an automated launch rehearsal. Run the actual foreground instructions and inspect the real UI again for any scored submission.

All three practice workers were stopped after the final independent review. Two stop commands warned about runtime shutdown. Later BAND status showed all three stopped with no runtime PID. Check for queued messages before reusing any worker. Preserve this room and start fresh for integration.

The next integrated rehearsal needs enough capacity for three active sessions, complete handoffs and correct build paths even if an official suite passes. Redundant standby replies consumed free capacity during Stage 3. A practice correction sent at 18:19:26 UTC reached the Implementer's model at 18:25:27 UTC. Share this observation with Gireesh when testing the final instructions. Leave the sample mandates intact.

The Docker bridge used the Windows CLI because the Ubuntu distro lacked a Docker socket. Host pytest initially failed truncating a temporary file on the Windows mount. Using Linux temporary storage resolved this. See [setup](environment-setup.md) and [model measurements](model-benchmark.md).

Reproduce local probes from Ubuntu with `source env.sh && python stress.py`. The probe saves its results under `.local/band-work/checks/stress-*/`. Its short timeout tests subprocess handling only. No hour-long harness timeout or full-length autonomous run was demonstrated.

**Completion criteria.** All local probes must pass and three real sessions must sustain the full Toy run without intervention. The second criterion is outstanding. The free route is unsuitable for the final run until a complete rehearsal demonstrates enough capacity.
