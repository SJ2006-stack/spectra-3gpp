# Adjacency reuse trial

The offline command validates all 523 paired graph and `graph_off` top-five
lists against the frozen test questions and reports nearest-rank percentiles
from the recorded retrieval times. Lower percentiles indicate faster retrieval.

```sh
python latency_trial.py
python -m pytest -q test_latency_trial.py
```

| Frozen arm | p50 (ms) | p95 (ms) |
| --- | ---: | ---: |
| Graph | 573.86 | 7,121.11 |
| `graph_off` | 7.40 | 21.09 |

The offline replay ran on an Apple M3 with eight CPU cores and 8 GiB RAM. The
percentiles describe the original frozen run. Its rank lists contain neither
the original hardware metadata nor HydraDB responses needed to reconstruct
fresh graph timings. [Frozen retrieval rows](../frozen/retrieval.jsonl)

To run the experiment when an indexed local HydraDB namespace is available,
use the explicit local option from the project root. Keep the graph namespace
immutable throughout the trial and use the same corpus as the frozen run.

```sh
python latency_trial.py --local-graph > /tmp/spectra-latency-trial.json
```

This option uses the existing CPU retrieval encoder assets and warms the
shared retrieval index before timing. It uses read-only local HydraDB lookups.
It invokes no answer reader and writes the JSON report to standard output.
For each of the 523 questions it times the existing adjacency adapter, the
cached adapter, and the `graph_off` arm. The two graph variants alternate which
runs first. Each uses the same ranking code and graph connection.

The cache starts empty, persists across questions within the cached arm, and
reuses successful adjacency reads keyed on exact Cypher and parameters. Batch
overlap only helps when the read keys and parameters are identical. It
preserves row order and multiplicity and bounds retention at 256 batches and
20,000 rows. Graph-server caches can still influence both variants. Neither
variant changes the graph traversal or ranking implementation.

The JSON includes p50 and p95 for each variant, cache hit and miss counts,
host platform information, and every changed ordered top-five list. It
compares the cached variant to the fresh baseline and both variants to the
frozen graph lists. Any rank difference produces exit status 1. Record the
CPU model, RAM, and graph server version alongside the report to compare runs
across machines.

## Local trial results

All 523 ordered top-five rankings matched across fresh, cached and frozen retrieval. Median graph retrieval fell from 397.61 to 385.04 ms. Its 95th percentile fell from 4,014.05 to 3,966.01 ms. The control measured 7.08 ms at the median and 13.37 ms at p95. The cache hit 74 times and missed 4,930 times. The trial missed the target of 1.5 times control p95. The reader evaluation ran concurrently on the same machine and database, so the small timing difference may reflect contention. The running benchmark remains unchanged.

[Protocol](prereg-cache.md) · [Recorded measurements](cache-report.json)
