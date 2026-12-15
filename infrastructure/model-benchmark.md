# B2 · Hosted model trial

On 15 December 2026 the Windows OpenCode 1.19.3 catalog and live calls both confirmed these two OpenCode Console routes. The underlying families have [published DeepSeek weights](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash) and [published Tencent weights](https://huggingface.co/tencent/Hy4-flash). The routing aliases do not establish an exact checkpoint hash. The [provider's price and privacy table](https://opencode.ai/docs/console/models/) marks both routes temporary and free. Recheck before relying on them. Only generic synthetic data went into the comparison.

| Runtime route | Task | Correct / launched | Wall time per launch, seconds | Runtime USD |
|---|---|---:|---|---:|
| `opencode/deepseek-v4.1-flash-free` | Normal | 1/1 | 157.14 | 0 |
| `opencode/hy4-flash-free` | Normal | 1/1 | 28.23 | 0 |
| `opencode/deepseek-v4.1-flash-free` | Long | 1/1 | 21.00 | 0 |
| `opencode/hy4-flash-free` | Long, simultaneous | 2/3 | 28.62, 30.75, lock failure at 1.01 | 0 for completed calls |
| `opencode/hy4-flash-free` | Long, starts four seconds apart | 3/3 | 31.81, 28.87, 30.18 | 0 |

**Initial practice choice** was Hy4 on all three seats. It had six successes in seven launches with a narrow 28.23–31.81 s range on successes and a successful overlapping batch. The unsuccessful process reported a locked local OpenCode database before any model steps. There was no observed provider 429 in that batch. DeepSeek succeeded twice but varied substantially. One long run was faster than Hy4. These samples cannot establish sustained throughput, a provider SLA, or the better model for the graded work.

**Live result.** The short trials did not predict sustained capacity. Both Implementer and Reviewer hit the provider's free usage limit in the real Stage 1 room. Treat this route as a practice candidate only. No reset time was confirmed.

## Provider switch on OpenCode 1.19.6

After the Hy4 limit, the same 532-character task ran through two additional providers. Times include startup, tools and any retries. These are individual observations. An empty cost means no completed step supplied a figure.

| Route | Seconds | Observed result | OpenCode cost field (USD) |
|---|---:|---|---:|
| `openrouter/z-ai/glm-5.3:free` | 41.13 | Upstream HTTP 429 before tools | — |
| `openrouter/nvidia/nemotron-3.5-super-vl:free` | 15.83 | Both datasets passed, terminal exit 1 then 0 | 0 |
| `google/gemma-4-31b-it` | 10.98 | Initial key rejected with HTTP 400 | — |
| `google/gemini-3.5-flash-lite` | 49.22 | Both datasets passed after reconnect, terminal exit 1 then 0 | 0.01125236 |
| `google/gemma-4-31b-it` | 180.12 | Correct query but timed out after high demand and quota errors | 0 for recorded steps |
| `google/gemini-3.8-flash` | 180.18 | High demand, timed out before any tools completed | — |

The [OpenRouter free variant](https://openrouter.ai/docs/guides/routing/model-variants/free) is explicitly selected without paid fallback. Gemini uses a user-confirmed free project. [Google pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite) distinguishes free from paid projects for the same ID. OpenCode's cost field is a catalog estimate. Only the provider can confirm an invoice. Never enable billing to reproduce this test. Gemini is a hosted comparison and coordination option. No claim of open weights is made for Gemini.

### Live practice selection

For implementation, the hosted Nemotron 3.5 Super VL route repaired the Stage 1 regression and produced the Stage 2 commit. [NVIDIA publishes the weights](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16). OpenRouter showed 37 of 50 free requests used during Stage 2, then refused further calls at the daily cap. No credits were purchased. The Coordinator and Reviewer used Flash-Lite after the Hy4 failure. The Implementer also moved to Flash-Lite for the Stage 2 handoff. That kept the same checkout, room and seat identities. It also put three workers on one input-token quota. The service reported a 250,000 input-token limit and retry delays to the next minute. Some tasks completed after backoff.

For another practice run, start with the tested Flash-Lite setup if the project still has free capacity. For an open-weight-only trial, Nemotron is the strongest measured recovery candidate here, subject to the free request cap. The [3.8 Flash free tier](https://aistudio.google.com/docs/pricing#gemini-3.8-flash) was available in the catalog but failed the readiness test. No route demonstrated an uninterrupted, complete three-seat run at free quotas. Keep the scored selection open until the integrated rehearsal with Gireesh.

## Reproduce from Windows PowerShell

```powershell
python -B benchmark.py --model openrouter/nvidia/nemotron-3.5-super-vl:free
python -B benchmark.py --model google/gemini-3.5-flash-lite --google-free-project
python -B benchmark.py --model google/gemma-4-31b-it --google-free-project
python -B benchmark.py --model google/gemini-3.8-flash --google-free-project
python -B benchmark.py --model openrouter/z-ai/glm-5.3:free
python -B benchmark.py --model opencode/deepseek-v4.1-flash-free
python -B benchmark.py --model opencode/hy4-flash-free
python -B benchmark.py --model opencode/deepseek-v4.1-flash-free --long
python -B benchmark.py --model opencode/hy4-flash-free --long --concurrent
python -B benchmark.py --model opencode/hy4-flash-free --long --concurrent --stagger 4
```

Run only the line for the intended model. Repeat the old OpenCode Console tests only if capacity is available. Every launch gets an independent Git directory under `.local/bench/`, a flawed SQL query, and a fixed terminal command. The task requires distinguishing positive visits from distinct qualifying days, omitting people with none, and applying two sort keys. The first command must expose a failure. Inspect the tool events for the read, edit, and successful rerun. A separate dataset checks duplicate days, ordering and nulls. SQL runs against a read-only in-memory database after seeding. No challenge implementation is involved.

Wall time includes CLI startup, model turns, tool calls and retries. The 532-character prompt becomes 11,591 characters with irrelevant labels for the long condition. This probes distraction tolerance. In each successful trial, terminal exits went from 1 to 0 and both datasets passed. File actions included both write and edit. On the short prompts, DeepSeek reported 13,999 input, 352 output and 12,770 cache-read tokens. Hy4 reported 6,351 input, 357 output and 20,736 cache-read. Keep reasoning tokens separate. Invoiced spend was not independently reconciled.

**Done for practice** once the same task has run on both real routes, tool outcomes are verified, latency and failures are retained and an overlapping batch has succeeded. Before a scored run repeat under expected load, verify billing/quotas and freeze routes only after the integrated rehearsal. Do not swap models mid-run.
