# Read projection trial plan

Use the existing completed local SelfGraph namespace in HydraDB, loaded once per worker. Index graph edges by endpoint and cell traversals by row and table. Never derive projection entries from questions, answers or saved rankings. Charge startup separately. This mode is limited to a fixed corpus and requires restarting after graph changes.

Compare 523 graph and structure runs in alternating order, with the same warm query vectors as the original retrieval trial. Time engine.rank only, excluding startup, packing, model inference and network transport to the client. Compare ordered top five, context hashes, candidate counts and first-result paths against the frozen retrieval traces. Explicitly report mismatches. Target graph p95 at most 1.5 times structure p95. This is an exploratory measurement, separate from the existing end-to-end run. No changes to the running benchmark.

## Results

The [diagnostic](graph-profile.md) and [raw readings](graph-profile.json) located the dominant wait in the reads for cells and columns. The benchmark's loopback endpoint forwards to HydraDB through SSH. These timings include database execution, transport and decoding. They do not isolate the database engine.

| Retrieval policy | Median | p95 |
|---|---:|---:|
| Earlier fresh graph | 397.61 ms | 4,014.05 ms |
| Earlier exact-request cache | 385.04 ms | 3,966.01 ms |
| Projected edges and cells | 8.80 ms | 50.10 ms |
| Projected edges and cells with grouped row scoring | 6.48 ms | 10.37 ms |
| Structure in the grouped run | 5.47 ms | 8.74 ms |

The final p95 ratio was 1.19. The earlier runs shared load with answer generation. The projection trials ran after the quota stop. Only the last two entries are from the same paired run. These are warm retrieval results, not end-to-end user latency. The original benchmark latencies and Gemini costs remain unchanged.

The first projection reads current edges in 96-key batches and joins the four cell relations once. The subsequent optimization scores repeated row and column labels once per question and avoids scoring columns for nonmatching rows. Explicit table and configuration queries keep the original selector. Both trials matched all 523 ordered top-five lists, packed context hashes, graph candidate counts and first-result paths. This did not compare every candidate path or rerun generated answers.

[Earlier trial](cache-report.json) · [First projection](projection-first.json) · [Grouped row trial](projection-report.json)

## Reproduce

From the V2 directory, use the existing completed index or run `make index` after setup. Run `make project`, then `make profile-projection`. The second command measures the grouped version and writes the timings and differences to this directory. Any mismatched check exits nonzero. No reader key is required. To use the snapshot in the app run `make serve-projection` on an available port 8788. Generative answers still require a configured reader.

Exporting the graph took 45.35 seconds and created a roughly 36 MiB local file. The measured worker initialization including marker validation took 0.424 seconds. The worker checks the corpus hash against HydraDB at startup. It serves a fixed snapshot and cannot detect later graph edits. Re-export and restart after any graph change. Use the ordinary server for mutable data. The release excludes the local cache.
