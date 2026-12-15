# Build record

Built 2026-12-15 by `build.py` (stdlib Python, seed 20261215). No model or API calls. PROTOCOL.md was not edited.

## Counts (375 items = 125 cells x 3 templates)

| Spec | Table | Cell kind | Cells | Items (pinned_old / pinned_new / release_only) |
|---|---|---|---:|---|
| 38.811 | Table 6.7.2-4a | changed | 77 | 77 / 77 / 77 |
| 38.901 | Table 7.7.5.1-1 | changed | 3 | 3 / 3 / 3 |
| 38.811 | Table 6.7.2-4a | control | 22 | 22 / 22 / 22 |
| 38.811 | Table 6.7.2-1aa | control | 13 | 13 / 13 / 13 |
| 38.811 | Table 6.7.2-1ab | control | 10 | 10 / 10 / 10 |

By type: pinned_old 125, pinned_new 125, release_only 125. Changed cells: 80. Control cells: 45.

## Controls source

`changes.csv` and `changes.json` contain only changed rows, so unchanged values were not exported. I reran the functions in `evidence/38811/extract.py` unchanged (`read_word_body`, `table_blocks`, `scaling_cells`, `correlation_cells`). The input was the SHA-256-verified 15.3.0 and 15.4.0 archives named in `source_manifest.json`, and olefile 0.47 was installed in a scratch directory. The run yielded 122 compared cells in the three tables: 77 changed and 45 identical in both versions (22 in 6.7.2-4a, 13 in 1aa, 10 in 1ab). The 45 are embedded verbatim as `CONTROLS` in `build.py`, so the builder needs no olefile or network.

## Deviations and caveats

- **No sampling:** 38.901 has no recorded unchanged cells, so all controls come from 38.811. Only 45 controls exist against 80 changed cells, so all 45 are used and the target of controls equal to changed cells was not met. The control-to-changed ratio is 45:80. The seed is used only for shuffling.
- **Control values of N/A:** 18 of the 22 controls in 6.7.2-4a have the value `N/A` in both versions, so 54 gold entries hold `N/A`. They are genuine compared-and-identical cells, but they are not numeric.
- **Scaling-table paths:** the extractor keys cells by cluster count with the label `# clusters`. These become `row_path="# clusters"` and `col_path="<count>"`, so the questions read "for # clusters, 4".
- **Table id:** for 38.901 the CSV table id `7.7.5.1-1` is written as `Table 7.7.5.1-1`.
- **Excluded:** the 38.901 NOTE row (Annex A.3 to A.5, non-numeric) and the 2 `table_added` rows.
- **Extra files:** SCHEMA.md was added at the coordinator's request, with its schema fields. It is included in `freeze.sha256`.

## Verification

- `python3 build.py` was run three times (once with `-I`). `items.jsonl` and `gold.jsonl` were byte-identical to the first run each time (`cmp`).
- `shasum -a 256 -c evidence/release-test/freeze.sha256`, run from the workspace root, reports OK for PROTOCOL.md, build.py, items.jsonl, gold.jsonl and SCHEMA.md.
