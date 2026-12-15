# SPECTRA · 3GPP engineering review

[Trace a cell from the spec to ns-3](https://sj2006-stack.github.io/spectra-3gpp/impact.html) · [Watch 60 seconds](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4) · [Compare V1 and V2 on 523 questions](https://sj2006-stack.github.io/spectra-3gpp/compare.html)

[Trace CR0008 through ns-3](https://sj2006-stack.github.io/spectra-3gpp/ns3.html#impact) · [Open the workbench](https://sj2006-stack.github.io/spectra-3gpp/#analysis) · [Rebuild the analysis](spectra-v2/docs/analysis-tools.md)

**Wrong edition or wrong band?** At 10° in Urban NLOS, the DS–ZSD correlation changed from 0.98 to 0.69. The baseline simulator matrix gives 0.68, exactly the Ka-band value. Of 77 changed S-band correlations, 52 baseline values matched neither S-band edition. All 52 matched their Ka-band counterparts. The [static audit](spectra-v2/docs/analysis-tools.md) joins coordinates by table, elevation and variable pair. It is separate from the HydraDB benchmark. All 77 proposed values match the corrected edition.

SPECTRA helps radio engineers check simulation inputs against the right 3GPP edition, table and configuration before sign-off. SelfGraph extracts structured facts, and HydraDB connects clauses, tables and cells. The public workbench uses recorded evidence and processes CSVs locally.

**Prove It · HydraDB Hackathon** — On the official Telco-DPR split, V2 scored 35.65% exact accuracy against 19.85% for vector RAG with the same reader. The stronger structured control scored 35.45%. The graph retrieved 19 additional reference passages within three excerpts and lost none. Retaining direct cell access reduced that advantage to four net hits.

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

## Replay without a reader key

Install uv, Python 3.12, Node.js 22+, npm and Make. Run these commands in the extracted directory.

```sh
make setup
make verify
```

For fresh inference, `make eval` runs all 523 V2 questions across four methods. Use Docker and set GEMINI_KEY_FILE to a file containing the Gemini key first. This can incur charges for 2,092 calls. Use `make eval VERSION=v1` to rerun the earlier reader in a separate working copy. Each full run requires its own model quota. Use `make verify` to replay both saved runs without a key. The two live versions use the same default Docker name and ports, so use separate environments for their live indexes.
