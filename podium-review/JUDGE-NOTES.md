# Where the retrieval gain went

**20 seconds for a judge.** [Open the scaling-factor question](https://sj2006-stack.github.io/spectra-3gpp/compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad). In V2, the structured control returns insufficient evidence. The graph follows the fast-fading clause to Table 7.5-4, moving the passage from fourth to third. Gemini cites excerpt three and returns 1.178. The reader gets three excerpts, so a one-place move mattered.

**A second example.** [Random coupling](https://sj2006-stack.github.io/spectra-3gpp/compare.html#00060870-ad56-4724-9507-d210ff161782) moves from fifth to first along a row → cell → column path. The graph pipeline returns “Site-specific” with the mapped reference. The structured control abstains.

**Counterexample.** [Ka-band phase noise](https://sj2006-stack.github.io/spectra-3gpp/compare.html#45ad105d-3100-469d-a624-35831c54b467) shows why reranking carries risk. The graph cites Table 6.1.2-2 while the control cites the mapped Table 6.1.2-4. Both mention TR 38.803. Only the control passes the exact-answer and mapped-passage check.

## Suggested README opening

On 523 official Telco-DPR questions the graph pipeline recovered 19 additional mapped passages in the top three and lost none against the structured control (414 vs 395). On those 19 questions it produced nine exact answers versus one for the control. All nine graph answers cited the mapped passage. Across all 519 labeled questions the pipeline beat vector RAG 35.65% to 19.85% and statistically tied the structured control at 35.45%. Keeping direct cell access in the stronger retrieval ablation narrowed the gain to four net hits.

## All 519 labeled V2 questions

| What changed for the reader | Questions | Graph verified | Control verified | Paired wins / losses |
|---|---:|---:|---:|---:|
| Mapped reference entered the first three | 19 | 9 | 0 | 9 / 0 |
| Other context changes | 194 | 64 | 73 | 3 / 12 |
| Identical context hash | 306 | 99 | 98 | 2 / 1 |
| Total | 519 | 172 | 171 | 14 / 13 |

Verified means normalized exact answer and citation to the mapped passage. The 19-question group is selected using gold retrieval labels. The control cannot cite a passage outside its three excerpts. This is a retrospective explanation of the overall tie, not an independent estimate of improvement or a rule for deciding when to invoke the graph. The graph also receives a visible-cell check. No net retrieval losses were observed in 523 questions. Four unlabeled questions do not enter the breakdown.

For V1, there were six retrieval rescues, two verified wins among them, and a net two verified wins on the 88 other changed contexts. Different readers and pipelines preclude generalizing the V2 pattern to V1.

Recompute from the workspace root with `spectra-v2/.venv/bin/python podium-review/trace_yield.py`. The JSON lists each changed verified outcome with a direct comparison link. No inference calls are required.

## The strongest control

[All recorded rankings](https://github.com/SJ2006-stack/spectra-3gpp/blob/main/spectra-v2/docs/neighbor-results.json) show the scaling-factor passage at rank 4 with the structured control, rank 4 with direct cell access, rank 4 when only REFERENCES_TABLE scoring is removed, and rank 3 with the full graph. This is a concrete example where the reference link mattered within this implementation.

Across all 523 questions, neighbor scoring added five hits and lost one against direct access (414 vs 410, p = 0.219). On the five new hits, the full graph produced just one exact answer with the mapped citation, the 1.178 example. The direct-access ablation is retrieval only. Do not invent an answer for that arm. The 19-question group is relative to the original structured control.

## All six cutoff changes with direct cell access held fixed

| Question | Direct rank | Without table references | Full graph | Full graph verified |
|---|---:|---:|---:|---|
| [When there are 20 clusters, what is the scaling factor for ZOA, ZOD generation?](https://sj2006-stack.github.io/spectra-3gpp/compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad) | 4 | 4 | 3 | Yes |
| [What are the Per-Cluster Parameters for XPR in [dB]?](https://sj2006-stack.github.io/spectra-3gpp/compare.html#c4bbbe79-562a-4cdf-ac33-91b03aec38d9) | 4 | 3 | 3 | No |
| [What is the 5% user throughput in Mbps for Case 3 with an offered traffic per cell of 4.15 Mbps?](https://sj2006-stack.github.io/spectra-3gpp/compare.html#7716c2a7-01e2-4518-893b-86330b7c3add) | 4 | 3 | 3 | No |
| [What are the AOD and AOA in [°] for Cluster #10 in CDL-A?](https://sj2006-stack.github.io/spectra-3gpp/compare.html#7b64a5de-1ee1-4d10-94ef-fd88cd655956) | 3 | 3 | 4 | No |
| [What are the angles specified for the self-blocking region parameters in the table?](https://sj2006-stack.github.io/spectra-3gpp/compare.html#a911e5eb-523a-47de-bb7f-a5a46ab5329f) | 5 | 5 | 2 | No |
| [What is the mean throughput for Case 5 with 95.4% RU for UMa-AV?](https://sj2006-stack.github.io/spectra-3gpp/compare.html#7eaefc57-18d1-422d-98be-f46a3fe2c4ec) | 4 | 3 | 3 | No |
