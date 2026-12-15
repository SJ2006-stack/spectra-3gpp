# Exploratory Telco-DPR gold audit

A direct lookup in 3GPP TR 36.777 Release 15, Table G-1 disagrees with one Telco-DPR test label. At **50 PRBs and 30 m**, the Reliability (%) row gives **99.95%**. The benchmark gold, **99.62**, is in the same row at **1.5 m**. The test item is `6749e7eb-478b-411c-ba62-872ffe99f223` and the bundled source passage is `1c3bb8d6-6b2b-412c-8e4d-5055cd8f73c7`.

## Rule fixed before comparing checkpoint scores

The known discrepancy motivated this exploratory scope. Scan official test questions linked to Table G-1. Require a request for a reliability percentage with exactly one explicit “height of [number] m,” one “with [number] PRBs,” and a numeric gold label. Use the intersection of the unique height column and the unique Reliability (%) row for the PRB count. Flag only a numeric disagreement at that cell, allowing a percent suffix on the gold. Resolve eligibility and flags from the question, gold, and bundled source table alone. This scope covers the two direct lookups in G-1, including the matching 15 PRB and 100 m item. Threshold questions, reverse lookups, and other source passages fall outside the rule.

## Exact-match sensitivity

Each cell shows correct over labeled questions. All arms use the same complete question IDs. Rows with empty gold are omitted, and status and answer normalization match the benchmark scorer. The frozen release has 245 complete questions and four empty labels.

| Input and scope | Vector | Hybrid | Graph off | Graph |
| --- | ---: | ---: | ---: | ---: |
| Frozen release, all labels | 47/241 | 69/241 | 87/241 | 88/241 |
| Frozen release, disputed item excluded | 47/240 | 69/240 | 87/240 | 88/240 |

The frozen release row with all labels reproduces the SPECTRA exact-match scores. The exclusion rows show sensitivity only, with the disputed item removed from each denominator. Both sets of numerators stay the same. Published labels, answers, and scores were left intact.

Run `python audit_gold.py` for the frozen release.
