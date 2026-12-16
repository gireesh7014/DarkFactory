# B4 · Official evaluation

Use the [organizer commands](../starfield-buildathon-2026/docs/participant-guide.md#build-and-check-each-stage) and [CLI implementation](../starfield-buildathon-2026/harness/cli.py). Run the wrappers in Ubuntu from `infrastructure/`. Each call verifies the release, locks one local harness slot, and uses a fresh output directory. All seats must use the same Ubuntu distro and wrapper to share that lock. Do not run raw commands alongside it.

```bash
bash toy.sh baseline isolated
bash toy.sh baseline host
bash toy.sh 1 isolated
bash toy.sh check
bash toy.sh all isolated
bash toy.sh clone isolated
```

Run the stage command with 2, 3 or 4 only after the corresponding folder is built. Host mode publishes a local port and permits outbound traffic. Isolated mode builds the runner and service and joins them to an internal network. The service has 2 vCPU, 3 GiB, and a 60-second health deadline. The [driver](../starfield-buildathon-2026/harness/docker_driver.py) gives builds 1,800 seconds and the CLI allows 3,600 seconds per suite. A cold build needs registry, pip and browser network access. The mounted runner source is read-only. A pytest cache-write warning there is harmless only if the required checks were actually collected and executed.

With `source env.sh` and a fresh output name, the underlying check from the private release directory is equivalent to the following.

```bash
cd .local/starfield-buildathon-2026
python -m harness run --track toy --repo ../band-work/toy-result --stage 1 \
  --mode isolated --out "../band-work/checks/manual-$(date +%s)-$$"
python -m harness check ../band-work/toy-result --track toy
```

## Interpret evidence

1. Read `state`, `revision`, `mode`, suite digest and check counts in `report.json`. Match the SHA and ensure no uncommitted stage changes were present. A working-tree report records HEAD even when the files are dirty. For build/startup failure look for `startup.log`. For a test failure inspect `stage-N.log` and `stage-N.counts.json`. Keep all runs. A crash, timeout, skipped checks or missing browser cannot certify a pass.
2. For one folder, `highest_contiguous` measures consecutive completely passing suites starting at 1. The [official claim calculation](../starfield-buildathon-2026/harness/report.py) requires at least 50% weighted file pass rate in **each** required suite. A folder can claim its stage despite a nonzero exit. A perfect next-suite pass cancels a claim. Expect a failed stage 2 probe for Toy 1 and a failed stage 4 probe for Toy 3. Toy 2 skips its concurrency-only next suite. Stage 4 has no probe. Treat a probe error as unresolved.
3. `--all` produces `summary.json` plus reports per folder. Count the chain from folder 1, stopping at the first gap or missed claim. A successful process exit alone does not detect overshoot. [review.py](review.py) checks the organizer's reports, source digests, SHA, state, mode, and probes. It also requires all four Toy folders to pass all cumulative tests for this team's full rehearsal. That is a stricter local target than the event claim threshold.
4. `harness check` is an offline layout, credential-pattern, roster, reciprocal-message and mandate check. It builds nothing. Validate usage separately even when the offline CLI does not flag its absence. Manually check generic instructions, room provenance, code history, RUN.md and UI.

The Toy suite is complete. Only a sample of the graded suite ships. Never infer a judged score from it. In a submitted run the seats themselves read logs and resolve issues. Keep the harness original and never build to specific tests.

**Done when** host and isolated scaffold runs both finish with 8 collected, 2 passed, 6 failed, no claim, and the incomplete practice checkout is rejected by the offline checker. The wrapper treats only that exact scaffold outcome as a successful baseline. Check later-stage cumulative behavior during B6.
