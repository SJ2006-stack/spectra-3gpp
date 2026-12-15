# Resolving shadow-fading references

For the Dense Urban S-band line-of-sight case at 10°, [TR 38.811 V15.4.0](https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip) Table 6.7.2-1a points to Table 6.6.2-1. Reading the destination gives **3.5 dB**. We tested this task on eight merged reference cells, each expanded over nine elevations. Each of the 72 reference questions has a paired control naming the destination directly.

This is our constructed diagnostic, separate from the official Telco-DPR evaluation. Source tables were extracted from the official Word file. Queries supply structured conditions. Every arm uses the same deterministic number reader on the Telco-DPR text. No language model is scored.

| Method | Reference correct / 72 | Both passages present and correct / 72 | Direct correct / 72 |
|---|---:|---:|---:|
| Dense vector, first three | 0 | 0 | 0 |
| Hybrid, first three | 32 | 21 | 31 |
| Structure-aware graph-off, first three | 10 | 10 | 72 |
| Named table alone | 0 | 0 | 72 |
| Flat lookup following the reference | 72 | 72 | 72 |
| SelfGraph + HydraDB reference paths | 72 | 72 | 72 |

Dense retrieval returned only six distinct passages across all queries and never included a numeric target, even on direct controls. The deterministic reader abstained on these misses. Hybrid sometimes found the destination without the source. The structured ranker favored the table explicitly named in the question. These comparisons depend heavily on the question template and parser. A generative reader could behave differently.

The reference-aware graph and flat join returned identical answers and document IDs on every question. Both get a parsed table ID and direct access by key. Search arms rank the question text over the corpus. The result supports explicit reference resolution. It cannot show that a graph database beats an equivalent join. The named-table ablation is deliberately limited. Only two destination tables are used and the Urban half repeats two values. The cases are strongly correlated.

## Reproduction

From the combined release root, after setup, replay the saved decisions and run the control tests.

```sh
spectra-v2/.venv/bin/python evidence/dependency/run.py --replay
spectra-v2/.venv/bin/python -m pytest -q evidence/dependency/test_flat.py
```

For fresh retrieval, use the V2 retrieval model and corpus cache. Run the first command below against a configured HydraDB instance to regenerate the path export, or use the supplied export directly. It indexes the corpus independently of the gold file. It materializes source passage → shadow-fading row → destination passage for 16 source tables under a separate namespace, then checks the Cypher readback against the source rows. The benchmark uses the exported paths and validates the pointer at the requested coordinate. The flat arm resolves the same pointer by its table number.

```sh
spectra-v2/.venv/bin/python evidence/dependency/index_refs.py
spectra-v2/.venv/bin/python evidence/dependency/run.py
```

[Protocol](PROTOCOL.md) · [Dataset construction](BUILD.md) · [Frozen inputs](freeze.sha256) · [Predictions](predictions.jsonl) · [Counts](scores.json)
