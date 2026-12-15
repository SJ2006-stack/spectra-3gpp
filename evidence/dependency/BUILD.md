# Building the shadow-fading questions

The source is 3GPP TR 38.811 V15.4.0 (2020-09), from the official archive. The builder reuses the Word extractor and verifies the SHA-256 digests of the archive and its Word member against the source manifest. [3GPP release archive](https://www.3gpp.org/ftp/Specs/archive/38_series/38.811/38811-f40.zip)

Run from the workspace root with Python 3.10 or later and `olefile` installed.

```sh
python3 evidence/dependency/build.py --cache /tmp/spectra-38811
```

The builder reads the scenario and LOS/NLOS condition from the §6.7.2 caption and scenario header, the band from the caption, and the elevation grid from the source table header. It expands each explicit shadow-fading `See Table` cell over that grid. In the destination tables, it picks σ_SF for the band, LOS/NLOS condition, and elevation. An NLOS group also contains clutter loss, in the column immediately after σ_SF. The builder emits pairs only for numeric σ_SF cells.

| Source tables | Printed reference pages | Destination table | Printed destination page | Pairs |
| --- | --- | --- | --- | ---: |
| 6.7.2-1a, 6.7.2-1b, 6.7.2-2a, 6.7.2-2b | 62, 63, 64, 66 | 6.6.2-1 | 49 | 36 |
| 6.7.2-3a, 6.7.2-3b, 6.7.2-4a, 6.7.2-4b | 68, 69, 71, 73 | 6.6.2-2 | 50 | 36 |

Each pair uses the same scenario, band, LOS/NLOS condition, and elevation. The reference question starts from its §6.7.2 table. The direct question starts from the §6.6.2 table. Both use the same destination and value in `gold.jsonl`. Join `items.jsonl` to `gold.jsonl` by `id`. A pair shares an ID stem, followed by `-reference` and `-direct`, respectively.

The 72 pairs cover eight source references, with nine elevation questions per source reference. The 36 Urban coordinates have two distinct gold numbers, 4 dB for LOS and 6 dB for NLOS. Keep the shared source row and the repeated values in mind when interpreting aggregate accuracy. The 144 gold rows were cross-checked against a rendered PDF's extracted layout.
