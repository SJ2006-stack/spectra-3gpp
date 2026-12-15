# Question-only graph routing replay

On 523 paired SPECTRA V1 questions, the fixed policy sent 127 (24.3%) through graph traversal. The router uses the graph when the question explicitly contains a structural term such as “table” or “annex.” See [the fixed protocol](routing-protocol.md) for the full rule.

| Policy | Correct / 519 | Verified / 519 | Mean warm latency | p95 warm latency | Mean retrieval latency | p95 retrieval latency | Recorded hosted cost / 523 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Always graph | 185 (35.65%) | 173 (33.33%) | 2,977.0 ms | 7,409.1 ms | 401.0 ms | 829.7 ms | $0.17397225 |
| Always graph-off | 181 (34.87%) | 170 (32.76%) | 2,725.0 ms | 7,207.2 ms | 23.7 ms | 50.8 ms | $0.17372525 |
| Question-only router | 181 (34.87%) | 170 (32.76%) | 2,798.9 ms | 7,472.1 ms | 111.6 ms | 395.0 ms | $0.17408500 |

Against always graph, routing reduced projected mean retrieval latency by 72.2% and mean warm end-to-end latency by 6.0%. It had one answer win and five losses, a net loss of four correct answers (0.77 percentage points). It added 63.0 ms at warm p95 and $0.00011275 in total estimated hosted cost.

Against always graph-off, the router gained one correct answer and lost another. The two policies tied on aggregate accuracy and verified accuracy. Routing added 73.9 ms at mean warm latency, 264.9 ms at warm p95, and $0.00035975 in total estimated hosted cost. On these records, graph-off offers the same aggregate accuracy at lower latency and cost than this routing rule.

The replay selects one historical Gemini 3.1 Flash-Lite answer record per question, preserving its answer, citations, latency, and token-based cost estimate. Accuracy follows V1 answer normalization and successful cited answer status. Verified accuracy also requires citation of the mapped source passage. Four blank gold labels contribute only to resource metrics. Warm timing inherits the V1 benchmark exclusions for initial indexing, embedding precomputation, and provider retry backoff. The replay estimates what this policy would have selected from the paired records. A live run would be needed to measure routing overhead and separate the warm-latency effects of choosing an arm from hosted inference variability.

Run from the workspace root with the V2 Python environment (which includes DuckDB for reading the local Parquet labels).

```sh
spectra-v2/.venv/bin/python spectra-v2/routing_study.py
(cd spectra-v2 && .venv/bin/python -m unittest test_routing_study)
```

The default input is `spectra/results/answers.jsonl` with SHA-256 `7ed309004e528c0f7192e426511da67d371d1a6e5a3085076e6c8d472d3b93e8`. The replay reproduces the V1 published accuracy, verified accuracy, and warm latency for both baseline arms.
