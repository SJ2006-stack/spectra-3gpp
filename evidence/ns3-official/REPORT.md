# ns-3 NTN NLOS vs the official TR 38.811 v15.4.0 (.doc)

Static check: ns-3 was not built or run. The spec cells come only from the original 3GPP Word file. Nothing was taken from OpenNTN JSON, `ns3-audit/` outputs or `evidence/38811/changes.csv`. The script does not import `evidence/38811/extract.py`. It has its own MS-DOC piece-table reader.

## Sources (SHA-256 pinned; the script exits if any hash differs)
| Input | Location | SHA-256 |
|---|---|---|
| 3GPP archive | `https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip` | `fff99141ab5f93fcfbca8321de8c4eb48b98347d01c5be53baf5c782308f37b3` |
| member `38811-f40.doc` | inside the zip | `88fa9b28cc982a93affc40ec207bf17cfc25a83113c64ac2e3681532880620d6` |
| ns-3 `src/spectrum/model/three-gpp-channel-model.cc` @ `49012d33…` | GitHub raw (`nsnam/ns-3-dev-git`) | `68e235f90c87feb62dca9b96a944f0fd18c35b6fa1a27514d8671a07112d4de6` |

The archive hash matches `evidence/38811/source_manifest.json`. The local copy used for this run was a cached file whose hash was checked. If the paths are not given, the script downloads both files from the URLs above.

## Run
```
pip install olefile numpy
python -I verify.py --spec-zip 38811-f40.zip --ns3 three-gpp-channel-model.cc   # writes results.csv / results.json here
```

## Method
- The script parses Tables 6.7.2-4a, 4b, 6a and 6b from the .doc. Each table must have the 10°…90° headers, 21 correlation pairs, and every LSP/cluster row that ns-3 stores. The parsed table titles confirm the intended bands: 4a/6a are **S band** and 4b/6b are **Ka band**.
- ns-3 side:
  - The script rebuilds `C = L·Lᵀ` from `sqrtC_NTN_Urban_NLOS` (one map, keyed only by elevation) and `sqrtC_NTN_Suburban_NLOS` (one matrix). The index order is `[SF,K,DS,ASD,ASA,ZSD,ZSA]`.
  - It reads the 22-value `NTNUrbanNLOS` / `NTNSuburbanNLOS` LSP maps for both "S" and "Ka", following the `Table3gppParams` enum order.
  - Band selection in the source is `fcGHz < 13 ? "S" : "Ka"`. The Urban NLOS sqrtC lookup `sqrtC_NTN_Urban_NLOS.at(elevAngleQuantized)` ignores the band (checked programmatically).
- Comparison: each ns-3 value is rounded half-up to the spec cell's printed decimals (at least 2), then tested for exact equality. Spec `N/A` cells are not compared.
- Ordering test: all 720 permutations that keep K fixed, with and without the transpose (`LᵀL`), scored by the maximum absolute error over 9 elevations.

## Results (all 9 elevations)
| ns-3 data | vs 4a (S) | vs 4b (Ka) | vs 6a (S) | vs 6b (Ka) |
|---|---|---|---|---|
| Correlations from sqrtC (135 comparable cells each) | **94 mismatch**, max 0.12 | 0 mismatch | 0 | 0 |
| LSP "S" block (180 comparable each) | **119 mismatch**, max 6.87 | 0 | **117 mismatch**, max 4.0 | 0 |
| LSP "Ka" block | 119 (n/a: intended Ka) | **0** | n/a | **0** |

- For Urban NLOS and Suburban NLOS, the ns-3 "S" LSP block is identical to its "Ka" block, and both reproduce the Ka tables exactly.
- **In the spec itself**, 4a and 4b differ in 94 correlation cells and 119 LSP cells. 6a and 6b differ in 0 correlation cells and 117 LSP cells. The ns-3 S-band mismatch sets are exactly these sets.
- Size of the correlation mismatches: 47 cells are off by 0.01, 41 by 0.02–0.05, and 6 by more than 0.05 (max 0.12, at 90°).
- Largest LSP gaps:
  - Urban NLOS S, 90°: c_ASA 25.83 vs 32.7, c_ZSA 12.75 vs 16.68.
  - Urban NLOS S, 10°: μlgDS −7.24 vs −7.21.
  - Suburban NLOS S, 80–90°: μXPR 15.6 vs 11.7, σXPR 9.1 vs 13.1.
- **Ordering:** the documented ns-3 order `[SF,K,DS,ASD,ASA,ZSD,ZSA]` without transpose is the unique best fit to 4b (max error 0.00; the next best permutation gives 0.28). Against 4a it is also the best fit (0.12; the next best gives 0.26). No reordering or transposition makes ns-3 match 4a.

## What this confirms in the existing work
- `ns3-audit/REPORT.md` findings 1 and 2, and the Urban NLOS S-band correlation finding, are **confirmed against the official .doc**. The 94/119/117 counts and the 0.12 maximum are the same. In ns-3, S-band (<13 GHz) Urban NLOS uses the Ka-band (4b) correlations and LSPs, and S-band Suburban NLOS uses the Ka-band (6b) LSPs. The Suburban NLOS correlations are correct because 6a and 6b have the same correlations.
- I did not re-derive `evidence/check_ns3.py` cell by cell. Its 77 CR0008 cells depend on the v15.3.0 file, which is outside this scope. Its premise (ns-3 Urban NLOS is not 4a v15.4.0) is consistent with the results above.

## Limits
- Covers only Tables 4a/4b/6a/6b. Not covered here: Dense Urban, Urban LOS, Suburban LOS, Rural, the 1aa/1ab scaling factors, `cNlosTablePhi[15]`, and the Urban LOS Ka c_ASA rounding.
- v15.4.0 only. The script does not show which version ns-3 copied from, and it does not show whether S=Ka was intended. That needs confirmation from the maintainers.
- The rounding rule assumes the spec's printed decimals. Integer cells (N, M, r_τ, XPR, ζ) are compared at 2 dp.
- Parsing the ns-3 source is regex-based, guarded by size assertions (9×50 and 49 numbers, 9×23 per band). The .doc parser assumes the Word 97 piece-table layout found in this file.
- sigma_SF ("See Table 6.6.2-2") is not checked.

## Independent check of an existing upstream fix

The ns-3 developers had already addressed the same S-band discrepancy in [merge request !3096](https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096), opened November 18, 2026, before the hackathon. We independently checked its proposed source at revision `77814d152171c4f9d36f1cbccb696c38ae2061df`. Across Tables 4a/4b/6a/6b, all 540 comparable correlations and 720 numeric parameters matched at the specified rounding precision. The reference revision differed on 330 of those 1,260 checks. This verifies a specific part of the proposal statically. We did not author the fix, establish simulation impact, or assess the rest of the merge request.

With the source inputs and Python environment described above, download the [proposed C++ source](https://gitlab.com/api/v4/projects/14542635/repository/files/src%2Fspectrum%2Fmodel%2Fthree-gpp-channel-model.cc/raw?ref=77814d152171c4f9d36f1cbccb696c38ae2061df) as `proposed.cc`. Run from this directory.

```sh
python check_mr.py 38811-f40.zip three-gpp-channel-model.cc proposed.cc | diff -u mr3096.json -
```
