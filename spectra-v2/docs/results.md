# Full test statistics

## V1 archived run

The saved V1 answer trace contains all 523 Telco-DPR test questions for each of
the four arms, using Gemini 3.1 Flash-Lite. The analysis reads the archived
responses and local corpus. Four questions have blank gold labels, leaving
519 for accuracy and paired comparisons. Exact uses SPECTRA's
NFKC, case-folding, whitespace, and final-period rules. Verified also
requires a citation to the dataset's mapped reference passage. Abstentions
count as incorrect on labeled questions. [V1 saved answers](../../spectra/results/answers.jsonl) · [V1 run configuration](../../spectra/results/answers-config.json)

| Arm | Exact | Verified |
| --- | ---: | ---: |
| Vector | 108/519 (20.81%) | 93/519 (17.92%) |
| Hybrid | 141/519 (27.17%) | 129/519 (24.86%) |
| Graph-off | 181/519 (34.87%) | 170/519 (32.76%) |
| Graph | 185/519 (35.65%) | 173/519 (33.33%) |

All 523 mapped reference passages contain a table. The table slice therefore
has the same 519 labeled scores as the overall result. The prose slice has
zero questions and its accuracy is undefined. This classification uses the
mapped passage's table field. Cell-level labels, exploratory normalized
scores, and judge scores remain unavailable for this report.
[Scoring validation status](scoring.md)

### Paired Graph comparisons

The intervals are the 2.5th and 97.5th percentiles of 5,000 paired bootstrap
draws using seed 2026. Each draw resamples 249 mapped reference passage
groups with replacement, keeping all labeled questions and arm outcomes in
each selected group. Each draw divides the total score difference by its
sampled question count.

| Baseline | Metric | Graph delta (pp) | 95% CI (pp) | Wins | Losses | Ties |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Graph-off | Exact | +0.77 | [−0.20, +1.88] | 6 | 2 | 511 |
| Graph-off | Verified | +0.58 | [−0.39, +1.58] | 5 | 2 | 512 |
| Vector | Exact | +14.84 | [+10.96, +18.80] | 87 | 10 | 422 |
| Vector | Verified | +15.41 | [+11.55, +19.40] | 87 | 7 | 425 |

The two intervals against Graph-off include zero.

### Recorded latency and cost

Timing and cost use all 523 rows per arm. The remainder is computed per
row as total elapsed time minus retrieval time. It includes context packing,
reader calls, and answer processing. The V1 timer starts after the engine
lock is acquired. Durations describe the recorded run, and cost is the USD
estimate recorded in each trace. [V1 timing implementation](../../spectra/engine.py)

| Arm | Retrieval p50 (ms) | Retrieval p95 (ms) | Remainder p50 (ms) | Remainder p95 (ms) | Total USD | Mean USD/question |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Vector | 1.76 | 8.39 | 1,948.05 | 6,294.95 | 0.16881 | 0.00032277 |
| Hybrid | 11.31 | 41.33 | 2,108.87 | 8,315.80 | 0.16874 | 0.00032263 |
| Graph-off | 15.35 | 50.83 | 1,878.85 | 7,197.42 | 0.17373 | 0.00033217 |
| Graph | 168.03 | 829.67 | 1,955.95 | 6,189.72 | 0.17397 | 0.00033264 |

## V2 full run

**V2 answers, complete.** Gemini 3.5 Flash-Lite processed all 523 questions across four methods (2,092 responses). Four questions lack labels. Timing and estimated inference costs include all 523 questions per method.

| Method | Exact / 519 | Exact with source / 519 | Mean time | p95 | Estimated USD per question |
|---|---:|---:|---:|---:|---:|
| Vector | 103 (19.85%) | 92 | 2.80 s | 5.86 s | 0.00038351 |
| Hybrid | 141 (27.17%) | 127 | 2.80 s | 5.87 s | 0.00038588 |
| Graph-off | 184 (35.45%) | 171 | 2.80 s | 5.97 s | 0.00039871 |
| Graph | 185 (35.65%) | 172 | 4.65 s | 9.81 s | 0.00040395 |

Graph versus vector RAG yielded 96 wins and 14 losses (+15.80 percentage points, source-clustered 95% interval +11.53 to +20.15). Graph versus graph-off yielded 15 wins and 14 losses (+0.19 percentage points, source-clustered 95% interval -1.89 to +2.23).

The graph arm includes an additional visible-cell check. The comparison measures the whole pipeline. The recorded demo retains a historical 245-question V2 snapshot. The two versions use different readers.

[Paired statistics](v2-complete.json). From the V2 directory, reproduce both reports offline.

```sh
.venv/bin/python full_stats.py ../spectra/results/answers.jsonl
.venv/bin/python full_stats.py results/answers.jsonl
```
