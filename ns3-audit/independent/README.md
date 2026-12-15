# Independent ns-3 NTN correlation audit vs TR 38.811 v15.4.0

Static audit. ns-3 was not built or run. Written separately from the sibling files in `../` (`audit_ns3.py` and the others), which already existed when this run started and were not used.

## Pinned sources
- **ns-3**: tag `ns-3.49`, commit `418210e8914e9f6bcb5cddbcc94a2cecb7853b68`, file `src/spectrum/model/three-gpp-channel-model.cc`, sha256 `68e235f9…d4de6`
- **Spec**: official 3GPP archive `38811-f40.zip` (sha256 `fff99141…37b3`), member `38811-f40.doc` (sha256 `88fa9b28…20d6`). These hashes match `evidence/38811/source_manifest.json`.
- The script refuses to run if any hash differs. Full hashes are in `audit_corr.py` (`PIN`) and `results.json`.

## Method
1. Parse Tables 6.7.2-1a to 6.7.2-8b straight from the official .doc (MS-DOC piece table). Each table must yield 9 elevation headers (10° to 90°) and 21 correlation rows.
2. Extract every `sqrtC_NTN_*` matrix from ns-3 and rebuild C = L·Lᵀ. Index order is [SF,K,DS,ASD,ASA,ZSD,ZSA], as the ns-3 comments state. The diagonal of LLᵀ is within 1.4e-6 of 1.
3. Mapping between tables and matrices follows the selection branches in `GetThreeGppTable`. Elevation-independent matrices are compared at all 9 elevations. Urban NLOS uses one map keyed only by elevation, so the same matrix is compared against both S (4a) and Ka (4b). Rural NLOS uses separate `_S` and `_Ka` maps.
4. **Rounding:** each reconstructed value is rounded half away from zero to the spec cell's printed decimals (at least 2), then checked for exact equality. Spec `N/A` cells (the K pairs in NLOS) are recorded and not compared.

## Results (3,024 cells = 16 tables × 9 elevations × 21 pairs)
| Outcome | Cells |
|---|---:|
| match | 2,498 |
| MISMATCH | 94 |
| spec N/A (not compared) | 432 |

- 15 of the 16 tables match on every comparable cell.
- **All 94 mismatches are in Table 6.7.2-4a (Urban NLOS, S band)**, spread over every elevation. Differences after rounding: 0.01 in 47 cells, 0.02 to 0.05 in 41, 0.07 to 0.12 in 6. The largest is 0.12.
- The ns-3 Urban NLOS matrix reproduces **Table 6.7.2-4b (Ka band)** exactly. Its value equals the 4b value in all 94 cells. In v15.4.0, 4a and 4b differ in exactly those 94 cells.
- **What the evidence supports:** in ns-3.49, S-band Urban NLOS simulations use the Ka-band (6.7.2-4b) cross-correlations, not the S-band (6.7.2-4a) ones. `evidence/38811` records that 6.7.2-4a was changed in v15.4.0 (77 cells, CR0008). Whether ns-3 reflects a deliberate choice or an older table is **not established** here.

Per-cell rows: `results.csv`. Summary: `results.json`.

## Reproduce
```sh
pip install olefile==0.47 numpy==2.2.6
curl -LO https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip
git -c advice.detachedHead=false clone --depth 1 --branch ns-3.49 https://gitlab.com/nsnam/ns-3-dev.git
python audit_corr.py ns-3-dev/src/spectrum/model/three-gpp-channel-model.cc 38811-f40.zip .
```

## Limitations
- Only the LSP cross-correlation matrices were audited. Not covered: LSP means and standard deviations, scaling factors, cluster parameters, path loss, LOS probability, SF tables and code logic. No simulation output was examined.
- No comparison was made with v15.3.0 or other ns-3 versions.
- Rounding rule (half away from zero, at the printed decimals) is an assumption. It does not affect any outcome: no compared value lies within 1e-3 of a rounding boundary (checked on the 2,592 compared cells).
- Nothing was reported upstream.
