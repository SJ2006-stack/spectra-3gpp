# "Which release applies" test set: frozen protocol

Frozen 2026-12-15. This was written before any item exists and before any system has seen one. Later changes go in a dated **Amendments** section at the end; nothing above it is ever edited.

## Purpose

Can a system give the value of a 3GPP table cell that is correct for the **version the user specifies**? And when the user names only a release, can it say that the release holds more than one value?

## Source of truth (no new labelling)

- **Items** come only from rows in `evidence/38811/changes.csv` and `evidence/38901/changes.csv` that meet all three conditions:
  - `verified=true`;
  - `category=value_changed`;
  - `cr_status=linked`.
- **Controls** are cells those diffs report as compared and unchanged. Examples are the 22 unchanged cells in the compared 38.811 Table 6.7.2-4a rows, and the 13 + 10 cells in Tables 6.7.2-1aa and 6.7.2-1ab. They are taken from the same extraction outputs (`changes.json` or the extractor output). Each value must already have been checked against both versions.
- **Gold values** are copied verbatim from those files. No value is retyped or recomputed, and no model is used to make labels.

## Item templates (fixed now)

For every changed cell, with the spec S, table T, row path R, column path C, versions v_old → v_new, and release N shared by both versions:

| Type | Question template | Gold |
|---|---|---|
| `pinned_old` | "In 3GPP TR S version v_old, what is the value in T for R, C?" | `status=single`, `value=old` |
| `pinned_new` | Same, with v_new | `status=single`, `value=new` |
| `release_only` | "In 3GPP TR S Release N, what is the value in T for R, C?" | `status=ambiguous`, `candidates={old@v_old, new@v_new}` |

For every control cell, the same three templates apply. Gold is `single` with the unchanged value in all three, including `release_only`.

- Row and column paths are written out in words. The ` > ` separator becomes ", ", and `°` stays as it is.
- **No other paraphrasing** is allowed, so the wording cannot leak which items changed.
- **No item may say whether a value changed.**

## Size and sampling

- All qualifying changed cells are used: 77 from 38.811 and 3 from 38.901. The 38.901 note-reference change is not numeric and is excluded.
- Controls are sampled up to the same count as the changed cells, with seed 20261215, spread proportionally across specs and tables. If too few controls exist, use them all and report the counts.
- The final set contains every template for every selected cell.
- Item order is shuffled with seed 20261215. IDs are opaque (`r0001`…).

## Separation of inputs and gold

- The builder writes `items.jsonl` with `id` and `question` only.
- The builder writes `gold.jsonl` with `id`, `type`, `spec`, `table`, `row_path`, `col_path`, `versions`, `gold_status`, `gold_values` and `source_row_ref`.
- `freeze.sha256` covers the protocol, the builder script and both output files. It is written **before** any system sees `items.jsonl`.

## Systems and corpus (for later evaluation; not part of building)

- A system may index only the official versions of each spec named in the diff manifests: the 3GPP archive files, or the ETSI files where the manifests name them.
- Baselines must receive the same documents. A version-unaware baseline must be included: the same pipeline with release and version metadata removed.
- Predictions use the Step 3 format: `{id, status, candidates:[{value, version}]}`.

## Metrics (fixed now)

1. **Pinned accuracy.** Exact normalised value match on `pinned_old` and `pinned_new`, reported separately for changed cells and for controls.
2. **Release-only ambiguity recall.** On changed cells, the share predicted `ambiguous` whose candidates include both the old and the new value.
3. **Release-only false flags.** On controls, the share predicted `ambiguous`.
4. **Wrong-version errors.** On pinned items, the share whose value equals the *other* version's value.

All proportions get Wilson 95% intervals. Comparisons are paired, using exact McNemar. Results are also clustered by table, which matters because 77 of the 80 changed cells come from a single table.

## Limitations

- Two CRs supply all the changed cells. Table 6.7.2-4a dominates, so the set is narrow, and table-clustered intervals will be wide.
- The questions come from templates, not from real users.
- Scoring a system needs a multi-version index, which SPECTRA does not have yet. Until it exists, this set is **built and frozen only**.

## Amendments

(none)
