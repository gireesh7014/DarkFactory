# Dark Factory · Exposure

**Gireesh & Aaditya** · Dark Factory Hackathon · Three BAND seats · Four stages built

The [Exposure application](https://github.com/gireesh7014/DarkFactory-Exposure) tracks which deployments are affected by software advisories. The final stage reconciles late scans and revised advisories so a team can inspect both historical exposure and what it knew at the time.

**[Exposure stages](factory/exposure/) · [Toy stages](factory/toy-result/) · [Run Stage 4](factory/exposure/stage-4/RUN.md) · [Submission repository](https://github.com/gireesh7014/DarkFactory-Exposure)**

Both four-stage builds live on `main` under `factory/`. The [submission repository](https://github.com/gireesh7014/DarkFactory-Exposure) keeps the original BAND commits, installed mandates, room export, usage record and four Exposure folders at the root, as the [participant guide](starfield-buildathon-2026/docs/participant-guide.md#the-repository-you-submit) requires.

## Verified results

The Reviewer ran each accepted commit in the organizer’s isolated harness. Stage 4 passed **32/32 published checks during BAND review**. Two fresh GitHub clones each passed **31/32**. The first timed out on `POST /acceptances` and the second on `GET /deployments/d021`. Both exceeded the one-second limit and reported **Stage 3 as the highest consecutive pass**. The organizers determine the competition score using their full suite.

| Stage | What to explore | Accepted commit | BAND run |
| --- | --- | --- | ---: |
| [1 · Service](factory/exposure/stage-1/) | HTTP service and durable storage | [`30f9702`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/30f97026820102d3a889a278b68ec608d7da9cd2) | 8/8 |
| [2 · Dashboard](factory/exposure/stage-2/) | Browser dashboard and ecosystem filters | [`9a2f3f5`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/9a2f3f544d7c3aeb5911e1db82a035991faef50c) | 20/20 |
| [3 · Dependencies](factory/exposure/stage-3/) | Dependency paths and historical queries | [`766a3ee`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/766a3eedeed40fb56a398649aa1471b785cd262b) | 26/26 |
| [4 · Revisions](factory/exposure/stage-4/) | Late scans, advisory updates and risk acceptance | [`203a6a6`](https://github.com/gireesh7014/DarkFactory-Exposure/commit/203a6a6532740878e1fad2745d993add294a0505) | 32/32 |

## Run the dashboard

With Git and Docker available, clone this repository. If you already have a checkout, start at its root and skip the first two commands.

```sh
git clone https://github.com/gireesh7014/DarkFactory.git
cd DarkFactory
cd factory/exposure/stage-4
docker build -t exposure-stage-4 .
docker run --rm -e PORT=8080 -p 127.0.0.1:8080:8080 -v exposure-stage-4-data:/data exposure-stage-4
```

Open the [dashboard](http://localhost:8080/dashboard) or check [service health](http://localhost:8080/health). The named volume preserves SQLite data across restarts. Use a separate volume for each stage.

## How the team worked

Gireesh prepared the agent mandates, delegation and review workflow. Aaditya prepared the execution environment, model trials and testing infrastructure. The application was implemented in a separate Git history by the BAND seats.

| BAND seat | Responsibility | Evidence |
| --- | --- | --- |
| Coordinator | Assign the current specification to both workers and freeze an accepted stage | Directed assignment and standalone FINAL |
| Implementer | Write only the active folder and add regression tests | Git revision and handoff |
| Reviewer | Derive checks independently, reproduce failures and run the isolated harness | ACCEPT or REJECT for the exact revision |

The [full room export](https://github.com/gireesh7014/DarkFactory-Exposure/blob/main/room.json) recorded four human dispatches. The Reviewer rejected one Stage 2 revision and two Stage 4 revisions. Each repair is preserved as a new commit. During Stage 4 the operator restarted an unresponsive BAND background service. The seats continued in the same room without another dispatch. The [run record](https://github.com/gireesh7014/DarkFactory-Exposure/blob/main/FACTORY.md) covers the setup, costs and recovery.

## Repository map

| Path | Start here |
| --- | --- |
| [factory/](factory/) | [Three-seat architecture](factory/architecture.md), [generic mandates](factory/mandates/) and [verification strategy](factory/verification-strategy.md) |
| [infrastructure/](infrastructure/) | [Host setup](infrastructure/environment-setup.md), [model trials](infrastructure/model-benchmark.md) and [evaluation](infrastructure/evaluation-guide.md) |
| [factory/toy-result/](factory/toy-result/) | [Toy rehearsal findings](factory/workflow-practice-results.md) and [operator runbook](factory/aaditya-band-runbook.md) |
| [factory/exposure/](factory/exposure/) | Four frozen Exposure builds with [Stage 1](factory/exposure/stage-1/RUN.md), [Stage 2](factory/exposure/stage-2/RUN.md), [Stage 3](factory/exposure/stage-3/RUN.md) and [Stage 4](factory/exposure/stage-4/RUN.md) startup guides |
| [starfield-buildathon-2026/](starfield-buildathon-2026/) | Organizer release and [submission checklist](starfield-buildathon-2026/docs/participant-guide.md#before-you-submit) |

Run the preparation tests with Python 3.12 or later from this branch.

```sh
python -B -m unittest discover -s factory -v
```
