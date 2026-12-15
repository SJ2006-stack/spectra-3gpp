# When a table has more than one answer

[Explore all 519 cases](review.html) · [Frozen protocol](../STEP3.md) · [Paired scores](scores.json) · [Cell paths](paths.jsonl)

Given the benchmark's reference passage, both methods flagged 38 of the 78 questions two Haiku raters called ambiguous (48.7%, Wilson 95% interval 38.0–59.6%). They falsely flagged 30 of 343 consensus single-answer questions (8.7%, interval 6.2–12.2%). This is a retrospective diagnostic with model annotations. The official Telco-DPR benchmark measures retrieval.

| Consensus | Flagged | Single | Unresolved | Unsupported |
|---|---:|---:|---:|---:|
| Ambiguous | 38 | 0 | 34 | 6 |
| Single | 30 | 73 | 224 | 16 |

The other 98 items comprised 44 disagreements, 43 suspected answer-key issues and 11 other cases. The selector often failed to resolve clear questions. These are coverage failures. The selector is suitable for review alongside the table, not automatic approval.

Both the graph and the flat parser supplied identical cells and decisions on all 519 questions. Neither won a single paired case. The graph provides explicit traversal paths. A flat parser is sufficient for this task when given the right passage. The selector found at least two numbers present in the raters' notes for each of 36 numerically checkable true flags. This does not prove full candidate coverage.

The runner selected nonblank test items through the pinned corpus query IDs. Neither arm received gold answers or annotations. We froze source hashes before generating both prediction files in one run. The score was calculated only after both files were written. The viewer joins annotations and shows differences in earlier table rows after scoring. Those extra rows do not affect predictions. Five of 461 candidate paths contain cleaned tabs or nonprinting characters. The paths file preserves raw text.

## Replay in the combined release

From its root, run the following without a reader API key.

```sh
python3 ambiguity/score_step3.py ambiguity/step3/graph.jsonl ambiguity/step3/flat.jsonl
cd spectra-v2
shasum -a 256 -c ../ambiguity/step3/frozen.sha256
```

To regenerate candidates on a fresh machine after setup, run `make index` then `make project` in spectra-v2 and run `.venv/bin/python ambiguity_run.py --split test --out ../ambiguity/replay`. Compare the two prediction files with the originals using `cmp`.
