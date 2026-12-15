# SPECTRA V1 · Complete Telco-DPR answer run

All 523 test questions were processed with Gemini 3.1 Flash-Lite in each of four pipelines. The 519 labeled questions determine answer scores. Source coverage, latency and estimated cost include all 523.

| Method | Exact / 519 | Verified / 519 | Top-3 source / 523 | Mean retrieval | Mean total | p95 total | Estimated USD per question |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vector | 108 (20.81%) | 93 | 234 | 4.6 ms | 2.59 s | 6.30 s | 0.000323 |
| Hybrid | 141 (27.17%) | 129 | 313 | 17.5 ms | 2.98 s | 8.33 s | 0.000323 |
| Structure | 181 (34.87%) | 170 | 394 | 23.7 ms | 2.72 s | 7.21 s | 0.000332 |
| Graph | 185 (35.65%) | 173 | 400 | 401.0 ms | 2.98 s | 7.41 s | 0.000333 |

Exact requires a normalized match and a citation. Verified also requires citing the mapped passage. All methods use the same reader, prompt, three 1,100-byte excerpts, visible-cell check and citation recovery. V1 changes only the ranking step between structure and graph.

## Paired answer comparisons

- Graph versus structure, exact answers. 6 wins, 2 losses, 511 ties. Two-sided exact McNemar p = 0.2891.
- Graph versus structure, verified answers. 5 wins, 2 losses, 512 ties. Two-sided exact McNemar p = 0.4531.
- Graph versus vector, exact answers. 87 wins, 10 losses, 422 ties. Two-sided exact McNemar p = 1.788e-16.
- Graph versus vector, verified answers. 87 wins, 7 losses, 425 ties. Two-sided exact McNemar p = 1.122e-18.

These exploratory tests treat questions as independent even where they share a document. The benchmark resumed across multiple sessions. Latency excludes external rate-limit waits and retries. Token estimates assume $0.25 per million input tokens and $1.50 per million output tokens. They do not measure billing.

This is a separate pipeline from SPECTRA V2, which uses Gemini 3.5 Flash-Lite and different retrieval and cell checks. Keep those scores separate. See [configuration](results/answers-config.json) and [raw responses](results/answers.jsonl).
