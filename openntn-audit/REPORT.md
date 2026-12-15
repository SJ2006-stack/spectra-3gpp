# Auditing a real NTN simulator against TR 38.811

**Target:** [OpenNTN](https://github.com/ant-uni-bremen/OpenNTN), an open-source 3GPP NTN channel-model library. Audited at commit `7cc86fa9728ec17450db67c07aa17b79754482ec` (2026-12-05) from a read-only clone. None of its code was executed.

**Method:** [`audit_openntn.py`](audit_openntn.py) maps every numeric parameter in the 32 scenario files (`openntn/models/*_band_{DL,UL}.json`) to its cell in TR 38.811 Tables 6.7.2-1a to 6.7.2-8b. It reads those tables from the pinned Telco-DPR corpus that SPECTRA indexes and compares each code value with the spec cell. Source rows are mapped to parameter names by rule, for example `μlgDS @ 30°` → `muDS_30` and `Cross-Correlations / ASD vs DS` → `corrASDvsDS`.

## Results

| Outcome | Cells |
|---|---:|
| Code matches the spec cell | 12,374 |
| Spec cell is `N/A` (not comparable) | 1,136 |
| Mismatch | 80 |

**All 80 mismatches trace to a defect in the corpus, not in OpenNTN.** They sit in Tables 6.7.2-2a and 6.7.2-2b (Dense Urban NLOS, S and Ka band) at 10° and 20°. In the Telco-DPR copy of those two tables, the elevation header repeats the 10° and 20° labels, and the data rows repeat the 10°, 20° and 30° values. The first "10°" and "20°" columns, and every column from 30° to 90°, hold the correct value. The **second** "10°" column holds the 20° value, and the **second** "20°" column holds the 30° value. A reader that picks the duplicate column gets the wrong elevation's value. In Table 6.7.2-2a, row μlgDS, that is -6.81 under "10°" where the TR gives -6.84. (This corrects an earlier draft of this report, which said that every column from 30° onward was shifted.) OpenNTN matches its bundled copy of the official TR 38.811 v15.4.0 tables on all 180 mean and standard-deviation cells in those two tables (`tests/spec_tables/tr38811_v15.4.0.json`).

**Conclusions:**
- **No discrepancy was found in OpenNTN** for the 16 large-scale-parameter tables audited. That is the correct result to report. We did not find a bug.
- **The audit found a data-quality defect in the benchmark corpus.** In Telco-DPR's Tables 6.7.2-2a and 6.7.2-2b, the duplicated 10° and 20° header columns carry the next elevation's values. 4 test and 10 training questions map to these tables. A system that reads a duplicate column picks up the wrong elevation's value for those questions. This came out of the same cell-level check the auditor runs on simulation sheets.
- **The first version of this audit had its own parsing bug** (the duplicated header shifted the elevation labels). It was found and fixed before this report, and the fix is in the script. The duplicated header was a symptom of the corpus defect described above.

## Scope and limits

- Audited: the per-elevation large-scale parameters, cross-correlations, cluster and correlation-distance parameters in Tables 6.7.2-1a to 6.7.2-8b.
- Not audited: LOS probability, shadow-fading tables (6.6.x), TDL and CDL files, or any code logic.
- Comparing with OpenNTN's bundled v15.4.0 tables is a second source. It is not an independent copy of the ETSI PDF.
- Nothing was reported to the OpenNTN maintainers, and there is nothing to report as a bug. A note to the Telco-DPR dataset authors about the misaligned tables would be a fair next step, but only once the human owner approves it.

Reproduce, from `spectra-v2/`:

```sh
.venv/bin/python ../openntn-audit/audit_openntn.py <path-to-openntn-clone>
```

This writes `openntn-vs-tr38811.csv`, one row per compared cell.
