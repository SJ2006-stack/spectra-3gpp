# Evidence protocol: human-designed ambiguity transfer, and TR version differences

Frozen 2026-12-15. This was written before any loader output, diff output or score existed. Later changes go in a dated **Amendments** section at the end, and the text above it is never edited.

**Context, reported without interpretation:** Step 3 (`ambiguity/STEP3.md`) has already run on the Telco-DPR test set:
- Consensus-ambiguous items: 38 of 78 flagged.
- Consensus-single items: 30 of 343 flagged.
- The graph and flat arms gave identical results.

Part A tests whether that selector transfers to ambiguity that humans designed. Part B builds version-difference evidence from primary documents.

---

## Part A: transfer to human-designed table ambiguity

### A1. Data (pin before loading)

- **Source:** the [jorses/tabular-qa-amb](https://github.com/jorses/tabular-qa-amb) repository (MIT). Record the commit SHA and the SHA-256 of every file used.
- **Positives:** `qa/amb_expanded.csv`, 300 human-constructed ambiguous questions, each with an ambiguity type. Their answers are `AMB`, and no candidate cells are given.
- **Controls:** `qa/nonamb_expanded.csv`, 474 non-ambiguous DataBench questions.
- **Tables:** the tables referenced by each row's dataset field, as distributed by or linked from the repository. Record their source URLs and SHA-256.
- If the counts at the pinned commit differ from 300 and 474, report the counts actually found and do not substitute other rows.

### A2. Inference inputs (blind)

- **Inputs:** each item supplies exactly one table (the dataset its row names) and the question text.
- **Hidden from inference:** the CSV of origin, the ambiguity type, the answer field, file names and row indices. The loader passes the two sets in one deterministic order, shuffled with seed 20261215, with no positive/control marker.
- **Table mapping:**
  - The table's header row is row 0.
  - The **first field of each data row is the row label**.
  - **Every remaining column is a candidate column.**
  - Cells are addressed zero-based, `(row, col)`, in that layout.

### A3. System under test (no tuning)

- **Selector:** the **same frozen selector** used in Step 3, at the same source SHA-256, with unchanged thresholds and rules. Record the hash in the output.
- **Allowed:** only format adapters that turn a CSV table into the `(row, col, value)` layout above. Adapters must not inspect questions or labels.
- **Arms:**
  - The **flat** arm is required.
  - The **graph** arm runs only if the tables are ingested into HydraDB/SelfGraph by the unchanged Step 3 pipeline. Otherwise it is reported as *not run*.
  - Step 3 found the two arms identical, so the graph result here is supporting evidence only.
- **Development data:** none. No item from this dataset may be used to adjust anything. A crash may be fixed once, with no change to selector logic, and both runs are disclosed.

### A4. Output

One JSONL line per item, in the Step 3 format:

```json
{"id", "status": "ambiguous|single|unresolved|unsupported", "candidates": [{"row", "col", "value"}]}
```

The same validation rules apply as in Step 3. `id` is a loader-assigned opaque ID, and the loader keeps the mapping to source rows outside the inference process.

### A5. Metrics (computed only after predictions are frozen)

A *flag* means status `ambiguous`.

| Metric | Definition |
|---|---|
| **Coverage** | Share of all 774 items with status `ambiguous` or `single`, reported overall and separately for positives and controls. `unresolved` and `unsupported` counts are reported separately. |
| **Recall** | Positives flagged / 300, with a Wilson 95% interval. Also reported **by ambiguity type**, with n per type. |
| **False-flag rate** | Controls flagged / 474, with a Wilson 95% interval. Also reported **by source table**. False flags have no ambiguity type, so the "by type" breakdown applies to recall only. |
| **Precision** | Flags on positives / all flags. |

- **Prevalence warning:** the positive share here (300 of 774) is set by the dataset design. Precision depends on that prevalence and must not be presented as a field rate.
- **Cluster bootstrap:** 95% intervals for recall and false-flag rate, using 5,000 resamples, seed 20261215, with the source table as the cluster.
- **Not measured:** candidate-cell correctness. The dataset gives no gold cells.

### A6. Pre-stated reading

- **Transfer:** recall's Wilson lower bound above the false-flag rate's Wilson upper bound counts as evidence that the selector separates human-designed ambiguity from controls.
- **Comparison with Step 3:** Step 3 recall (38/78) and Step 3 false flags (30/343) are reported next to this result **without pooling**, because the label sources differ: Haiku model annotations vs human construction.

---

## Part B: TR 38.811 and TR 38.901 version differences

### B1. Documents (primary sources only)

- **Where from:** ETSI publications of TR 138 811 and TR 138 901 from `https://www.etsi.org/deliver/etsi_tr/138800_138899/138811/` and `https://www.etsi.org/deliver/etsi_tr/138900_138999/138901/`, plus 3GPP spec archive versions from `https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/` and `.../38.901/` where ETSI has no publication.
- **What to record per file:** URL, version, date and SHA-256. Do not use mirrors or drafts as version sources.
- **Two specs, two runs:** each spec is diffed by its own agent, with separate outputs.

### B2. Extraction

- **Format:** prefer the 3GPP `.docx` or `.zip` for each version, because its table structure is native. Use the PDF only where no Word file exists, and record which was used.
- **Tool logging:** record the extraction tool, its version and any settings.
- **Table identity:** the table number as printed (for example `Table 6.7.2-4b`).
- **Cell identity:** `(table number, row label path, column header path)`. Merged headers are expanded into header paths. Never rely on positional indices alone, because of the layout defects in `openntn-audit/REPORT.md`.

### B3. Diff categories (between consecutive versions)

| Category | Meaning |
|---|---|
| `value_changed` | Same cell identity, different normalised value. Normalisation: NFKC, whitespace, and Unicode minus signs only. A numeric change is never rounded away. |
| `cell_added` / `cell_removed` | |
| `table_added` / `table_removed` | |
| `table_renumbered` | Only when the caption and at least 90% of cell identities match under a new number. Otherwise the change counts as a removal plus an addition. |
| `extraction_uncertain` | Any case where the extractor reports merged or unparseable structure. Counted separately and never asserted as a spec change. |

### B4. Verification of reported changes

- **Every** `value_changed` and every table add or remove must be checked by viewing both source documents at the cited page or table. The URL and page are recorded.
- Extraction errors found this way are reported as a count and are **not** dropped silently.

### B5. Linking changes to Change Requests

- **Evidence allowed:** a link may be made only from primary evidence:
  - the spec version's own **Change history** annex, naming the CR number and the meeting where it was approved;
  - **and/or** the CR document itself, at its final TSG TDoc number, showing the changed table text.
- **Statuses:** each change is labelled `linked` (with both URLs), `cr_found_status_unverified`, or `unlinked`. Approval or incorporation is never inferred from a draft, a meeting inbox or a similar title.

### B6. Output and use

- **Per spec:** a CSV of changes with the columns `spec, from_version, to_version, category, table, row_path, col_path, old, new, source_urls, pages, verified, cr, cr_status`.
- **Summary:** counts by category.
- **Any later test set built from these diffs** ("which release applies") needs its own frozen protocol, written before any system sees it.

---

## Limitations

- **Part A:** the tables are general-domain DataBench tables, not 3GPP. Ambiguity prevalence is set by the dataset's design. No candidate gold exists.
- **Part B:** ETSI and 3GPP may not publish every version in Word format. PDF table extraction is error-prone, which is why every change is verified against the source. CR coverage depends on change-history annexes, which TRs do not always maintain consistently.

## Amendments

(none)
