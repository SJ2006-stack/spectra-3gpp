# Does the exact 3GPP edition matter?

[Open the 375-question explorer](results/review.html) · [Protocol](PROTOCOL.md) · [Dataset construction](BUILD.md) · [Official sources](SOURCES.md) · [Full scores](results/metrics.json)

The two version-aware lookups returned the correct value on all 250 requests for a specific edition. When only a release was given, they identified all 80 cases with different values and raised no false flags on 45 unchanged controls. Graph and flat lookup had identical decisions. Removing edition metadata made the lookup unable to choose a single value for the 160 pinned questions about changed cells.

| Check | HydraDB paths | Versioned flat index | Versions removed |
|---|---:|---:|---:|
| Pinned edition, changed cell | 160/160 | 160/160 | 0/160 |
| Pinned edition, unchanged cell | 90/90 | 90/90 | 90/90 |
| Release only, both distinct values found | 80/80 | 80/80 | 80/80 |
| Release only, both values with correct editions | 80/80 | 80/80 | 0/80 |
| False flags on unchanged cells | 0/45 | 0/45 | 0/45 |

The version-blind lookup returns competing values whenever it sees more than one. Its 160 failures were ambiguity flags, not wrong-version guesses. A release label alone is sufficient for unchanged cells in the compared editions. The graph records each selected address → observation → edition → source archive. A versioned dictionary also solves this task.

## What this measures

This is a supplemental deterministic regression test built by SPECTRA. The questions name the exact table and labels, follow three fixed templates per cell and have no independent holdout. Only two change requests supply the 80 changed numeric cells. One table contributes 77. The 45 controls include literal N/A entries. Counts are correlated within tables and across templates. Wilson intervals, paired exact McNemar tests and table-cluster bootstrap intervals are in the score file. They describe this selected set only. Do not extrapolate perfect lookup to open-ended questions, unfamiliar documents or other versions. The official Telco-DPR comparison remains separate.

### Results by report

Both version-aware systems resolved 154/154 changed pinned requests for 38.811 and 6/6 for 38.901. They flagged 77/77 and 3/3 respective release-only conflicts. All 45 unchanged controls came from 38.811, short of the planned 80. Neither system flagged any of the 18 N/A or 27 numeric controls. We cannot estimate false alarms for 38.901. One table accounts for 77 of 80 changes.

The source indexer reads the original document archives, independently of the frozen question and gold files. The index contains 376 observations at 188 addresses, including unused cells. SelfGraph ingests extracted text and explicit relations into a separate HydraDB namespace. We read back the two-hop paths and require exact parity with all source observations before evaluation. Scoring uses the resulting snapshot, with the same question parser and decision rule for all three indexes. The blind arm drops edition and source fields. No reader or external API calls are needed for prediction. The supplied paths point to the source versions, not to the answer key.

## Reproduce from the release root

Run `python3 evidence/release-test/verify.py` for a hash-checked replay and scoring. Run `python3 -m unittest discover -s evidence/release-test` for synthetic tests. To rebuild from the official documents, follow [source extraction](SOURCES.md), then use the configured HydraDB connection with the V2 environment.

```sh
spectra-v2/.venv/bin/python evidence/release-test/graph_index.py
python3 evidence/release-test/verify.py
```

The graph export uses its own content-derived namespace and reuses existing verified batches. The live Telco-DPR evaluation is unaffected.
