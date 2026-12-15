# Human-authored Table QA ambiguity evidence

The corpus comes from *The Problem of Ambiguity in Table Question Answering* (Osés Grijalba et al., EACL 2026). The authors manually constructed the ambiguous questions and drew the unambiguous questions from DataBench. The source repository reports that the tables are sampled from publicly available datasets. [Pinned upstream artifact](https://github.com/jorses/tabular-qa-amb/tree/c3fac5286094af74f0b561242922f99c0407adfe)

The loader reads `qa/amb_expanded.csv`, `qa/nonamb_expanded.csv`, and the 20 corresponding `src/data/*/sample_amb.csv` files. The source repository’s combined QA file independently matches the multiset of dataset, question, and ambiguity type in the two expanded QA files. The export preserves all 774 records (300 ambiguous and 474 unambiguous) and all 20 rows of each of the 20 tables. The source contains one repeated question on the same table, both times labeled operational, leaving 773 distinct question/table pairs. The duplicate is retained to preserve the released record counts.

- `questions.jsonl` contains one object per record with `id`, `question`, and `table`. Question IDs are assigned after shuffling the concatenated source records with Python’s `random.Random(20261215).shuffle`. Table keys are neutral identifiers.
- `tables.json` maps each table key to `headers` and `rows`. Questions, headers, and cells retain the decoded CSV text, including empty strings and embedded line breaks.
- `labels.json` maps question IDs to `ambiguous` and `type` for scoring. The loader merges the source `rank` and `ranking` spellings into `rank` and maps blank types to `unambiguous`. Each of the six ambiguity types has 50 records.

- `source_rows.json` maps question IDs to the source CSV path, the zero-based CSV data record index after the header, and the upstream dataset name.

Inference uses the question text and its associated table. The labels and upstream answer, explanation, and semantics columns are scoring or source metadata. This is a public benchmark of ambiguity detection on sampled tables. Its classes differ in their construction, and vocabulary and question style may distinguish the two classes. The benchmark does not estimate ambiguity prevalence in production data or validate the correctness of clarification choices.

Rebuild from the pinned commit with Python 3.9+ and Git. The default command fetches the pinned commit. Use `--source /path/to/clone` for an existing Git repository containing that commit.

```sh
python3 evidence/human/load.py --output /tmp/spectra-human
diff evidence/human/hashes.json /tmp/spectra-human/hashes.json
```

`hashes.json` records the commit, shuffle seed, source file URLs, and SHA-256 digests of each consumed upstream file and each exported file. The repository declares an MIT license, included as `LICENSE.upstream`. [Upstream license](https://github.com/jorses/tabular-qa-amb/blob/c3fac5286094af74f0b561242922f99c0407adfe/LICENSE)
