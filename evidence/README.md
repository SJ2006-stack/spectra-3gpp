# Release 19 is not precise enough

Open **Version check** in SPECTRA. Leave the proposed scale factor at 0.0352 and the desired ZOA spread at 5°. Release 19 alone leaves two values. Select v19.0.0 and the value matches. Select v19.1.0 and the source changes to 0.2397. Both are from TR 38.901, Table 7.7.5.1-1, CDL-A. See the [published version comparison](38901/REPORT.md) and [source fingerprints](38901/sources.json).

The viewer uses recorded document extracts. This is a source comparison, not a new benchmark or evidence of a graph-only advantage. The 38.901 panel covers three selected scale factors. The satellite panel compares [77 changed cross-correlations](38811/REPORT.md) from TR 38.811. [Change requests and approval evidence](cr-verification.md). Check the exact edition, including the minor version, before using a result.

## Transfer test on general-domain tables

The frozen telecom selector did poorly on the [external dataset](https://github.com/jorses/tabular-qa-amb). It detected **5 of 300** human-designed ambiguous questions (1.67%, Wilson 95% interval 0.71–3.84%). It falsely flagged **2 of 474** controls (0.42%, interval 0.12–1.53%). The intervals overlap, so this failed the [predeclared transfer criterion](PROTOCOL.md). Four flags were column ambiguities and one was a row ambiguity.

| Population | Flagged | Single | Unresolved | Unsupported |
|---|---:|---:|---:|---:|
| Human-designed ambiguous | 5 | 0 | 292 | 3 |
| DataBench controls | 2 | 0 | 428 | 44 |

The system made a decision on only 7 of 774 records (0.90%). Precision was 5/7 on this constructed mix. There are no reference cell sets to establish candidate correctness. The input format uses the first field as a row label, which often does not identify a row meaningfully. The selector expects telecom-style metric names and conditions. No tuning followed the run. Only the flat adapter ran because these external tables are outside the HydraDB corpus.

By comparison, the [telecom study](../ambiguity/step3/README.md) flagged 38/78 model-rated ambiguous questions and 30/343 model-rated clear ones given the reference passage. Those populations and labels differ. Do not pool the numbers. Neither study replaces the official Telco-DPR retrieval evaluation.

## Reproduction

From the release root, run the following with Python 3.10 or later. The input export and [provenance](human/README.md) are included. Use a new filename for each independent reproduction.

```sh
shasum -a 256 -c evidence/freeze.sha256
python3 evidence/transfer.py predict transfer-replay.jsonl
cmp transfer-replay.jsonl evidence/predictions.jsonl
python3 evidence/transfer.py score evidence/predictions.jsonl
```

[Scores by type and table, with cluster intervals](scores.json) · [Frozen predictions](predictions.jsonl)

The initial loader had generated a preliminary export while the protocol was being written. The loader was switched to the protocol's two source CSVs and seed before inference. All 774 predictions were generated together once, and their hash was saved before scoring. One duplicated source question was retained. The human-designed pool has no verified official holdout split.
