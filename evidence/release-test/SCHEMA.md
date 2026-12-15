# Schemas for items.jsonl and gold.jsonl

## items.jsonl (one JSON object per line)

    {"id": "r0001", "question": "<template text>"}

## gold.jsonl (one JSON object per line)

    {"id": "r0001", "type": "pinned_old"|"pinned_new"|"release_only",
     "cell_kind": "changed"|"control", "spec": "38.811"|"38.901", "table": "Table 6.7.2-4a",
     "row_path": "<verbatim from changes.csv, ' > ' separated>", "col_path": "<verbatim>",
     "versions": {"old": "15.3.0", "new": "15.4.0"}, "release": "15"|"19",
     "gold_status": "single"|"ambiguous",
     "gold_values": [{"value": "<verbatim string>", "version": "<x.y.z>"}],
     "source_row_ref": "<file path>#<row number or json pointer>", "cr": "<e.g. 0008 RP-201957 or empty for controls>"}

Gold values by type:

- `pinned_old` and `pinned_new`: exactly 1 value, carrying that item's version.
- `release_only` on a changed cell: 2 values, old first; `gold_status=ambiguous`.
- `release_only` on a control: 1 value, with version = new; `gold_status=single`.

## Path and value normalisation

- Row and column paths in gold are verbatim from the source.
- The question text replaces ' > ' with ', '. Unicode is NFKC and the degree sign is kept.
- Minus signs are normalised to ASCII only in a separate `normalised_value` field, if one is added. No such field exists in this set. The raw `value` is never altered.
- Scorers should match values as follows: apply NFKC, strip whitespace, map Unicode minus to '-', then compare numerically as decimal strings without rounding. Non-numeric values such as `N/A` are compared as normalised strings.

## Notes on this set (see BUILD.md)

- `source_row_ref` for changed cells is `evidence/<spec>/changes.csv#line<N>`, where N is the 1-based file line number (header = line 1). For controls it is `evidence/38811/extract.py#rerun:<table>|<row_path>|<col_path>`.
- For 38.901 the CSV table id (`7.7.5.1-1`) is written as `Table 7.7.5.1-1`, matching 38.811.
- For Tables 6.7.2-1aa and 6.7.2-1ab the extractor keys cells by the header label `# clusters` and the cluster count. These become `row_path="# clusters"` and `col_path="<count>"`.
