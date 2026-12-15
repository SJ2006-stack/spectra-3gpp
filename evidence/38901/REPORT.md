# TR 38.901 version differences

Four changes in Table 7.7.5.1-1 were verified between the consecutive Release 19 versions V19.0.0 and V19.1.0. Three change the CDL-A zenith angle of arrival (ZOA) scale factors. The fourth changes the table note's reference for calculating the factors. [3GPP V19.0.0 archive](https://www.3gpp.org/ftp/Specs/archive/38_series/38.901/38901-j00.zip) · [ETSI V19.1.0, printed p. 96, PDF p. 97](https://www.etsi.org/deliver/etsi_tr/138900_138999/138901/19.01.00_60/tr_138901v190100p.pdf#page=97)

| Table 7.7.5.1-1 row or note | Column | V19.0.0 | V19.1.0 |
|---|---|---|---|
| CDL-A / desired ZOA spread 5° | Scale Factor (ZOA) | 0.0352 | 0.2397 |
| CDL-A / desired ZOA spread 10° | Scale Factor (ZOA) | 0.1056 | 0.4802 |
| CDL-A / desired ZOA spread 15° | Scale Factor (ZOA) | 0.1761 | 0.7225 |
| NOTE | Calculation method reference | Annex A.3 | Annex A.5 |

Two selected tables appear in the V19.0.0 archive and are absent in the V18.0.0 baseline. Table 7.7.5.1-1 supplies angle-scaling factors, including 0.0680 for CDL-A at 5° desired AOD spread. Table 7.8-2A adds full-calibration assumptions for UMa, UMi-Street Canyon and SMa at 7 GHz, with 15 GHz optional, and lists 49 dBm transmitter power for SMa. Clause 7.8.2 continues to refer to Table 7.8-2 for parameters omitted from the additional table. [3GPP V18.0.0 archive](https://www.3gpp.org/ftp/Specs/archive/38_series/38.901/38901-i00.zip) · [3GPP V19.0.0 archive](https://www.3gpp.org/ftp/Specs/archive/38_series/38.901/38901-j00.zip) · [ETSI V19.1.0, printed pp. 101–102, PDF pp. 102–103](https://www.etsi.org/deliver/etsi_tr/138900_138999/138901/19.01.00_60/tr_138901v190100p.pdf#page=102)

## Scope and verification

- The CSV has two `table_added` rows for the cross-release comparison V18.0.0 → V19.0.0 and four `value_changed` rows for the consecutive Release 19 comparison V19.0.0 → V19.1.0. Counts cover the selected tables, note and CDL-A ZOA cells. The two additions remain unlinked. The four corrections are linked to [CR 0028](https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_109/Docs/RP-252622.zip) through the [final TSG document and change history](../cr-verification.md).
- The JSON includes five examples comparing the two ETSI editions V18.0.0 and V19.1.0. This comparison skips the intervening V19.0.0 archive. The four consecutive changes in the JSON use the V19.0.0 archive and V19.1.0 ETSI evidence.
- Compared the native 3GPP DOCX tables and checked the rendered ETSI PDF pages 79 and 83 in V18.0.0 and 97 and 103 in V19.1.0. V19.0.0 is cited by native table number because its ETSI delivery URL returned HTTP 404. PDF page references are one-based file positions. The printed page number is one lower for these locations. The V19.0.0 side was checked against displayed native XML cell text and table labels. A paginated V19.0.0 rendering was unavailable.
- The selected native table identities and numeric values matched the checked PDF cells where both formats were available. Zero extraction errors were observed among the reported records. The extractor handles the selected row and column paths and does not measure extraction errors across the remaining tables or cells.
- [sources.json](sources.json) records five primary files with URLs, versions, cover dates and SHA-256 digests. The script checks the pinned SHA-256 before parsing each file.

## Reproduction

Run from the repository root with Python 3 and Poppler. Verified with Python 3.12.10, Python standard-library `zipfile` and `xml.etree.ElementTree`, and Poppler 26.02.0. The tool uses `pdftotext -layout -enc UTF-8` to locate PDF evidence. Native table text uses NFKC, whitespace normalization and Unicode minus normalization. The cache defaults to a directory under the OS temporary directory.

```sh
python3 evidence/38901/extract.py | diff -u evidence/38901/changes.json -
python3 evidence/38901/extract.py --format csv | diff -u evidence/38901/changes.csv -
```

A fresh ETSI download returned HTTP 403 during verification. If that happens, supply the two PDF files and three archives listed in sources.json as VERSION.pdf and VERSION.zip under a local directory and pass --cache DIRECTORY. The extractor verifies each hash.
