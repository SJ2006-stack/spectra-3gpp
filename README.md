# SPECTRA · 3GPP engineering review

[Try the graph comparison](https://sj2006-stack.github.io/spectra-3gpp/impact.html#cutoff) · [Watch 60 seconds](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4) · [Compare 523 questions](https://sj2006-stack.github.io/spectra-3gpp/compare.html)

SPECTRA helps wireless validation engineers trace simulator inputs to a 3GPP edition, table and cell. SelfGraph extracts structured facts. HydraDB connects clauses, tables and cells.

**The reader sees three passages.** [Ask for the scaling factor at 20 clusters](https://sj2006-stack.github.io/spectra-3gpp/compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad). The reference ranks fourth with the structured control, fourth with direct cell access and fourth when table references are disabled. Following the reference to Table 7.5-4 moves it to third. Gemini cites that passage and answers **1.178**.

**What changed across the official split?** The graph retrieved 414 of 523 mapped passages in the first three results versus 395 for the structured control, gaining 19 and losing none. With direct cell access retained, the gain was four net hits (five wins, one loss, p = 0.219). The V2 pipeline scored 35.65% exact versus 19.85% for vector RAG and statistically tied the structured control at 35.45%.

**Where the gain went.** On the 19 retrieval gains, the graph produced nine exact answers versus one for the control. All nine cited the mapped passage. This subset was selected by retrieval outcome. Across the other 194 labeled questions with changed context, verified answers fell from 73 to 64. The full result was 172 versus 171 verified answers across 519 labels. [Reproduce the breakdown](podium-review/JUDGE-NOTES.md).

**Who would pay?** We propose a [$1,500 two-week pilot](https://sj2006-stack.github.io/spectra-3gpp/pilot.html) for a wireless validation lead. Compare 30 checks on one sheet, targeting 25% less review time, no additional errors and zero wrong-edition approvals. These are targets. No paid adoption is claimed.

[**Wrong edition or wrong band?**](https://sj2006-stack.github.io/spectra-3gpp/impact.html) At 10° in Urban NLOS, the DS–ZSD correlation changed from 0.98 to 0.69. The baseline simulator matrix gives 0.68, exactly the Ka-band value. Of 77 changed S-band correlations, 52 baseline values matched neither S-band edition. All 52 matched their Ka-band counterparts. The [static audit](spectra-v2/docs/analysis-tools.md) joins coordinates by table, elevation and variable pair. It is separate from the HydraDB benchmark. All 77 proposed values match the corrected edition.

**Real-world check.** We independently verified an [existing ns-3 fix](https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096). Static comparison against four tables found 330 discrepancies in the reference revision and none in the proposed revision across 1,260 comparable values. The ns-3 developers authored the fix.

[Technical write-up](spectra-v2/docs/x-article.md) · [Reproduction and limitations](spectra-v2/README.md) · [Full V2 results](spectra-v2/docs/results.md) · [Pilot economics](spectra-v2/docs/cost-study.md)

[Shadow-fading dependency diagnostic](evidence/dependency/README.md) · [ns-3 official table audit](evidence/ns3-official/REPORT.md) · [Training study](spectra-v2/docs/train-edge-plan.md)

[375 edition checks](evidence/release-test/README.md) · [Buyer case](evidence/buyer-case.md) · [Pilot](spectra-v2/web/public/pilot.html)

Open **impact.html** in the extracted offline bundle to inspect the simulator audit. For the edition benchmark, select **Version check** in SPECTRA.html. Compare 80 numeric differences across two reports and inspect the [official change requests](evidence/cr-verification.md). The [external transfer check](evidence/README.md) documents the limits of the ambiguity selector. Then open **Ambiguity audit**. Table D.1.1-2 gives 3.31 and 1.75 Mbps for Case 1 at two different loads. [Inspect the 519-case comparison](ambiguity/step3/README.md) and [OpenNTN audit](openntn-audit/REPORT.md).

For more detail, see the [evidence checklist](spectra-v2/README.md), [one-minute walkthrough](spectra-v2/docs/judge-walkthrough.md) and [complete V1 results](spectra/V1-results.md). To try the recorded reviewer offline, extract [SPECTRA-offline.zip](spectra-v2/SPECTRA-offline.zip) and open SPECTRA.html beside pilot.html and ambiguity.html.

The two implementations use separate readers and graph indexes. Compare methods within each version. V1 includes all 523 test questions. V2 includes all 523 retrieval questions and 523 complete four-arm answer sets (519 labeled). The offline case viewer preserves the historical 245-question V2 sample. The latest [V2 results](spectra-v2/results/metrics.json) are included separately. Its experimental controls are separate from archived answers.

## Full second run

**V2 answers, complete.** Gemini 3.5 Flash-Lite processed all 523 questions across four methods (2,092 responses). Four questions lack labels. Timing and estimated inference costs include all 523 questions per method.

| Method | Exact / 519 | Exact with source / 519 | Mean time | p95 | Estimated USD per question |
|---|---:|---:|---:|---:|---:|
| Vector | 103 (19.85%) | 92 | 2.80 s | 5.86 s | 0.00038351 |
| Hybrid | 141 (27.17%) | 127 | 2.80 s | 5.87 s | 0.00038588 |
| Graph-off | 184 (35.45%) | 171 | 2.80 s | 5.97 s | 0.00039871 |
| Graph | 185 (35.65%) | 172 | 4.65 s | 9.81 s | 0.00040395 |

Graph versus vector RAG yielded 96 wins and 14 losses (+15.80 percentage points, source-clustered 95% interval +11.53 to +20.15). Graph versus graph-off yielded 15 wins and 14 losses (+0.19 percentage points, source-clustered 95% interval -1.89 to +2.23).

The graph arm includes an additional visible-cell check. The comparison measures the whole pipeline. The recorded demo retains a historical 245-question V2 snapshot. The two versions use different readers.

## Run the submission from the repository root

Install Make, uv and Python 3.12. Run `make eval` from a fresh checkout. It sets up the Python dependencies. With no Gemini key it recomputes the V2 benchmark from the 2,092 recorded responses and per-question rankings, including accuracy, citation checks, cost, mean and p95 latency, paired comparisons and the retrieval breakdown. It also counts the saved neighbor ablations and ns-3 source comparisons. Recorded times and token costs are historical observations.

**Fresh inference costs money.** With Docker running and `GEMINI_KEY_FILE` set to a private key file outside the repository, the same `make eval` command additionally builds the HydraDB index and runs 523 questions across four methods using Gemini 3.5 Flash-Lite. It writes new traces to `spectra-v2/rerun-523/` and computes a separate live report. Allow quota for 2,092 reader requests plus retries. New model outputs and timings can vary. Run from a clean checkout to avoid overwriting an existing rerun. V1 and V2 share Docker ports and a container name, so use separate live environments.

| Root command | Purpose |
|---|---|
| `make eval LIVE=0` | Force archive-only scoring even with a key set |
| `make eval LIVE=1` | Require a key and run fresh V2 inference after scoring the archive |
| `make eval VERSION=v1` | Use the earlier reader, with the same key selection rules |
| `make setup && make verify` | Replay supplemental studies and frozen hashes, including the historical 245-question checkpoint. Setup also needs Node.js 22+ and npm. |

[Rebuild the static source comparison from pinned inputs](spectra-v2/docs/analysis-tools.md) · [Review the full split and its caveats](spectra-v2/docs/results.md#v2-full-run)
