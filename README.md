# SPECTRA · Check wireless simulations against 3GPP reports

[**Open guided demo**](https://spectra-live.shrianshjaiswal.me/) · [60-second video](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4) · [Architecture](ARCHITECTURE.md) · [Run the benchmark](#run-the-submission-from-the-repository-root) · [Pilot](https://sj2006-stack.github.io/spectra-3gpp/pilot.html)

**120 kHz is a real value in the right table. It still fails this review.** The engineer selected configuration 2, which requires 300 kHz. SPECTRA shows the two columns side by side and blocks approval until the input matches. [Inspect the source row](https://spectra-live.shrianshjaiswal.me/#review).

SPECTRA uses SelfGraph to organize facts from telecom reports and HydraDB to follow references between sections, tables and cells.

## Start here

| Time | What to do | What to look for |
|---|---|---|
| 15 seconds | [Try the demo](https://spectra-live.shrianshjaiswal.me/) and select **v19.1.0** | The proposed value stays at 0.0352. The published value changes to 0.2397. |
| 30 seconds | Choose **Trace the graph → With graph** | Table 7.5-4 moves from fourth to third. Gemini can now cite the answer, **1.178**. |
| 60 seconds | Choose **See results** or [compare any test question](https://sj2006-stack.github.io/spectra-3gpp/compare.html) | Compare four methods using the same text, model and three-excerpt limit. |

The website replays recorded evidence. [Backup demo](https://sj2006-stack.github.io/spectra-3gpp/?demo=guided) · [Workspace tour](spectra-v2/DEMO.md) · [Follow one request through the code](ARCHITECTURE.md#follow-one-question)

**Quick verification** · Run `make eval LIVE=0` from the repository root. No API key or Docker required. [Setup and fresh inference](#run-the-submission-from-the-repository-root)

## V2 results

SPECTRA answered **82 more questions correctly than vector RAG** and took **1.85 seconds longer** per question on average. It statistically tied the stronger structured search on answers.

All four methods used Gemini 3.5 Flash-Lite on the [official Telco-DPR test split](https://huggingface.co/datasets/thainasaraiva/Telco-DPR/tree/487c88f90b769efc189caf6ae50886e38eef9f7e). All 523 questions count for retrieval, cost and latency. Four lacked reference answers, leaving 519 for [exact match scoring](spectra-v2/docs/scoring.md). The source column requires both the exact answer and the correct citation.

| Method | Exact / 519 | Exact with source / 519 | Mean time | p95 | Estimated USD per question |
|---|---:|---:|---:|---:|---:|
| Vector RAG | 103 (19.85%) | 92 | 2.80 s | 5.86 s | 0.00038351 |
| Hybrid | 141 (27.17%) | 127 | 2.80 s | 5.87 s | 0.00038588 |
| Structured (graph-off) | 184 (35.45%) | 171 | 2.80 s | 5.97 s | 0.00039871 |
| **SPECTRA (graph)** | 185 (35.65%) | 172 | 4.65 s | 9.81 s | 0.00040395 |

Graph versus vector RAG yielded 96 wins and 14 losses (+15.80 percentage points, source-clustered 95% interval +11.53 to +20.15). Graph versus graph-off yielded 15 wins and 14 losses (+0.19 percentage points, source-clustered 95% interval -1.89 to +2.23).

[Full V2 report](spectra-v2/docs/results.md#v2-full-run) · [Recorded metrics](spectra-v2/results/metrics.json) · [Reader settings](spectra-v2/results/answers-config.json)

## Why follow a link?

[Try the 20-cluster question](https://sj2006-stack.github.io/spectra-3gpp/compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad). Radio waves can bounce off buildings and reach an antenna by many paths. Engineers group similar paths into *clusters*. For 20 clusters, what number should the simulator use to calculate the vertical angles at which signals leave and arrive?

1. **Search finds the explanation.** The paragraph points to Table 7.5-4. The structured search ranks the table fourth. Gemini gets only three excerpts, so it reports insufficient evidence.
2. **The graph follows the citation.** SelfGraph structures the source material. SPECTRA uses HydraDB to follow the [saved path](spectra-v2/frozen/replayed-wins.json) from the paragraph to Table 7.5-4 and the passage containing it. That moves the table into third place.
3. **The engineer can check the answer.** Gemini returns **1.178** and cites excerpt three. In the [recorded comparison](podium-review/neighbor_cases.json), the table ranked fourth both with direct cell access alone and with table references disabled.

## How often does that help?

The correct source appeared in the top three for **414/523** questions with SPECTRA, **395/523** with structured search and **234/523** with vector RAG. SPECTRA gained 19 hits over structured search and lost none. With [direct cell access retained](spectra-v2/docs/graph-contribution.md), the difference narrowed to four net hits (five wins, one loss, p = 0.219).

On those 19 gains, SPECTRA answered nine correctly and structured search answered one correctly. Losses elsewhere offset much of that improvement. The full comparison includes an extra visible-cell check in SPECTRA, so the gain over vector RAG measures the whole pipeline. [See the breakdown](podium-review/JUDGE-NOTES.md).

## What would an engineer do with this?

[**Wrong edition or wrong frequency band?**](https://sj2006-stack.github.io/spectra-3gpp/impact.html#ASD-ZSD-50) At 50° elevation, an older S-band table gives 0.70 and the correction gives 0.62. The ns-3 baseline gives **0.54**, exactly the Ka-band value. All 52 values matching neither S-band edition matched Ka-band at published precision.

Our [separate source-code audit](evidence/ns3-official/REPORT.md) compared four tables and 1,260 values. Discrepancies fell from 330 to zero in the [ns-3 developers’ proposed fix](https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096). We checked source values only. [Reproduce the comparison](spectra-v2/docs/analysis-tools.md).

**Proposed buyer** · A wireless validation lead comparing 30 checks against manual review. The [$1,500 two-week pilot](evidence/buyer-case.md) targets 25% less review time, no additional errors and zero wrong-edition approvals. These are targets, with no paid adoption claimed. [Pilot economics](spectra-v2/docs/cost-study.md)

## Run the submission from the repository root

With Make, uv and Python 3.12 installed, run these commands in a terminal.

```sh
git clone https://github.com/SJ2006-stack/spectra-3gpp.git
cd spectra-3gpp
make eval LIVE=0
```

This installs the Python dependencies and scores 2,092 recorded responses. Check `methods.graph.exact` for **185** and `methods.vector.exact` for **103**. The report recomputes averages from historical timings and estimated model costs. It also checks citations, retrieval comparisons and saved simulator audit counts.

**Plain `make eval` chooses the mode from your environment.** It replays the archive when `GEMINI_KEY_FILE` is unset. Use `LIVE=0` to guarantee a free replay.

**Fresh inference costs money.** With Docker running and `GEMINI_KEY_FILE` set to a private key file outside the repository, the same `make eval` command additionally builds the HydraDB index and runs 523 questions across four methods using Gemini 3.5 Flash-Lite. It writes new traces to `spectra-v2/rerun-523/` and computes a separate live report. Allow quota for 2,092 reader requests plus retries. New model outputs and timings can vary. Run from a clean checkout to avoid overwriting an existing rerun. V1 and V2 share Docker ports and a container name, so use separate live environments.

| Root command | Purpose |
|---|---|
| `make eval LIVE=0` | Force archive-only scoring even with a key set |
| `make eval LIVE=1` | Require a key and run fresh V2 inference after scoring the archive |
| `make eval VERSION=v1` | Use the earlier reader, with the same key selection rules |
| `make setup && make verify` | Replay supplemental studies and frozen hashes, including the historical 245-question checkpoint. Setup also needs Node.js 22+ and npm. |

[Rebuild the static source comparison from pinned inputs](spectra-v2/docs/analysis-tools.md) · [Review the full split and its caveats](spectra-v2/docs/results.md#v2-full-run)


<details>
<summary>More evidence, limitations and earlier versions</summary>

- [Technical implementation](spectra-v2/README.md) · [Training study](spectra-v2/docs/train-edge-plan.md) · [Graph path audit](spectra-v2/docs/graph-audit.md)
- [72 cross-table questions](evidence/dependency/README.md) · [375 edition checks](evidence/release-test/README.md) · [3GPP corrections](evidence/cr-verification.md)
- [Ambiguity study](ambiguity/step3/README.md) · [Failed transfer check](evidence/README.md) · [OpenNTN audit](openntn-audit/REPORT.md)
- [V1 archive](spectra/V1-results.md) uses a different reader. Compare methods within each version. The [offline viewer](spectra-v2/SPECTRA-offline.zip) includes an earlier 245-question V2 snapshot. Use the full V2 results above for scoring.
- [Technical article](spectra-v2/docs/x-article.md) · [One-minute audit tour](spectra-v2/docs/judge-walkthrough.md)

</details>
