# Graph answer cell support

The frozen run contains 245 graph records. Of the 190 answers with OK status, 93 have an in-bounds highlight that maps to a cited passage. In 78 records the saved answer also matches the exact cell text after whitespace normalization, with a complete matching row and headers in the hash-verified reader context. Of those 78, 55 also match both the benchmark answer and reference passage under the same whitespace-only comparison.

| Outcome | Frozen graph records |
| --- | ---: |
| Exact visible cell text | 78 |
| Highlight present, answer text differs from cell | 15 |
| OK answer without a highlight | 97 |
| Abstention | 55 |
| Total | 245 |

For the 78 exact visible cells, 13 match the benchmark reference alone, two match the benchmark answer alone, and eight match neither. Five of the 78 have the same value at other coordinates in the cited table. The trace marks 18 of the 78 as `cell_verified`. That flag is recorded separately from the audit result.

- The 100 m, 15 PRB reliability answer `99.15` appears at zero-based row 3, column 5 in the cited Table G-1.
- `150 kHz` differs from the selected cell `150`. This check leaves unit interpretation to a reviewer.
- The graph returns `99.95` for the 30 m, 50 PRB reliability question. That cell is visible in the benchmark reference table, while the benchmark answer is `99.62`. A selected cell can exist in the right table even when it answers a different selector.
- The graph returns `11.55` for Case 1 mean throughput at 3.6 Mbps. The cited table repeats that value at multiple locations, and the benchmark records `28.7` in a different passage.

Run against either artifact using an explicit path from the repository root.

```sh
.venv/bin/python support_audit.py frozen/answers.jsonl
.venv/bin/python support_audit.py results/answers.jsonl --details
.venv/bin/python -m unittest test_support_audit
```

The audit reads local Parquet source passages and benchmark labels. It evaluates every saved graph record independently of other arms. It maps zero-based citations into the first three ordered passage IDs, checks source coordinates, compares the full answer to the parsed cell, and verifies the SHA-256 of the reconstructed packed context. A clipped row or a duplicate serialized source row cannot establish positional visibility. The detailed output reports source headers, source row, exact visible text, repeated values, and benchmark alignment. A duplicate graph ID or mixed run fingerprints fails the audit. When reading an append-in-progress file, the audit reports and excludes the trailing bytes after the last newline.

The metric establishes structural answer–cell agreement. Question selector validity, units assembled from headers, calculations across cells, prose evidence, and graph-edge correctness require separate checks. Benchmark text equality depends on annotation wording and can count legitimate answer variants as differences.
