# Official archives used for the release test

`records.jsonl` contains one record per indexed cell and document version. Each record identifies the specification, table, row, column, value, version, and archive URL. The generator reads the official Word documents in the manifest-pinned 3GPP ZIP files. It verifies the SHA-256 digests using the existing specification extractors. Its inputs are the archive files, their manifests, and the table parsing functions.

| Specification | Version | Indexed cells | Archive |
| --- | --- | ---: | --- |
| 38.811 | 15.3.0 | 122 | [38811-f30.zip](https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f30.zip) |
| 38.811 | 15.4.0 | 122 | [38811-f40.zip](https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip) |
| 38.901 | 18.0.0 | 0 | [38901-i00.zip](https://www.3gpp.org/ftp/Specs/archive/38_series/38.901/38901-i00.zip) |
| 38.901 | 19.0.0 | 66 | [38901-j00.zip](https://www.3gpp.org/ftp/Specs/archive/38_series/38.901/38901-j00.zip) |
| 38.901 | 19.1.0 | 66 | [38901-j10.zip](https://www.3gpp.org/ftp/Specs/archive/38_series/38.901/38901-j10.zip) |

The 38.811 records cover all 99 combinations of the compared cross-correlations and elevation angles in Table 6.7.2-4a and the 23 scaling factors in Tables 6.7.2-1aa and 6.7.2-1ab. Table 7.7.5.1-1 is absent from 38.901 V18.0.0. In the two Release 19 documents the index covers 65 spread and scale-factor pairs across five CDL models, plus the method reference in the table note. A scale factor enters the index when its corresponding desired spread is populated.

Install the 38.811 extractor's `olefile` dependency and run from the repository root. The command downloads missing archives into the two cache directories.

```sh
python evidence/release-test/source_index.py \
  --cache-38811 /tmp/spectra-38811 \
  --cache-38901 /tmp/spectra-38901
```
