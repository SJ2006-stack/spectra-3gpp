# TR 38.811 Release 15 version evidence

The 15.3.0 → 15.4.0 comparison confirms 77 changed numeric cells in Table 6.7.2-4a, Urban NLOS at S band. The changed rows appear on page 71 of 15.3.0 and page 72 of 15.4.0 in the verified renderings. The changes span nine cross-correlation rows across elevation angles from 10° to 90°. In the same release pair, the 13 AOA/AOD scaling factors in Table 6.7.2-1aa and the 10 ZOA/ZOD scaling factors in Table 6.7.2-1ab all match. [15.3.0 archive](https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f30.zip) · [15.4.0 archive](https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip)

| Table | Row | Column | 15.3.0 | 15.4.0 |
| --- | --- | --- | --- | --- |
| 6.7.2-4a | Cross-Correlations > ZSD vs SF | Urban NLOS > 10° | 0 | -0.02 |
| 6.7.2-4a | Cross-Correlations > ZSA vs SF | Urban NLOS > 10° | -0.4 | -0.31 |
| 6.7.2-4a | Cross-Correlations > ZSD vs DS | Urban NLOS > 10° | 0.98 | 0.69 |
| 6.7.2-4a | Cross-Correlations > ZSD vs ZSA | Urban NLOS > 80° | -0.35 | -0.34 |

The 15.4.0 change history in Annex C, on rendered page 128, identifies CR 0008 and final TDoc RP-201957 at RAN#89-e. The final TDoc contains the changed table and both revision values inside each of the 77 changed cells. The publication dates in the manifest refer to the dates on the documents and the separate archive dates on the specification portal. [3GPP specification portal](https://portal.3gpp.org/desktopmodules/Specifications/SpecificationDetails.aspx?specificationId=3234) · [final CR 0008](https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_89e/Docs/RP-201957.zip)

## Coverage

| Scope | Cells compared | value_changed |
| --- | ---: | ---: |
| Table 6.7.2-1aa, AOA/AOD scaling factors | 13 | 0 |
| Table 6.7.2-1ab, ZOA/ZOD scaling factors | 10 | 0 |
| Table 6.7.2-4a, zenith cross-correlations from ZSD vs SF through ZSD vs ZSA | 99 | 77 |

The comparison is scoped to these rows and this release pair. No table additions, removals or renumbering occurred within the three compared table identities. Four separate shadow-fading standard deviation row candidates in Tables 6.7.2-1a, 6.7.2-2a, 6.7.2-2b and 6.7.2-3a were excluded from the exported diff. The old native text has both reference and numeric rows, with duplicate row labels, so these cannot be paired safely as same-identity value changes. The rendered old and new sources show the numeric rows disappearing in 1a, 2a and 3a. Table 2b contains one extraction discrepancy: the native story includes an extra numeric row in the old version that does not appear in the rendered table. This discrepancy is classified as extraction_uncertain. The 77 reported changes had zero verification discrepancies.

The rendered pages were produced from the official DOCs using LibreOffice 25.2.7.2 with default Writer PDF export settings. The two pages were inspected with Poppler 26.02.0 and their rows checked against the native extraction. The scaling tables are on page 62 of both renders.

## Reproduction

Use Python 3.10 or later and olefile==0.47. The script checks both the ZIP and its DOC member against the SHA-256 manifest before extraction. The extraction parses the native Word main story by CLX piece descriptors, reads literal row labels and elevation headers from the corresponding table caption, and normalizes only NFKC, whitespace and Unicode minus. Tables and rows are scoped explicitly. The archive cache is outside the repository.

    python -m pip install olefile==0.47
    python evidence/38811/extract.py --cache /tmp/spectra-38811-reproduce --output /tmp/spectra-38811-results

See [source_manifest.json](source_manifest.json) for the official URLs, versions, dates, and SHA-256 hashes and [changes.csv](changes.csv) for the full cell paths. The equivalent demo data is in [changes.json](changes.json).
