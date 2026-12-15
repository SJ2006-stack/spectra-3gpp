# Step 3 protocol: detecting underspecified table questions

Frozen 2026-12-15, before any test prediction exists or is scored. Changes after freezing must be appended in a dated **Amendments** section. The original text is never edited.

## Question

Given only a question and the passage the benchmark maps it to, does SPECTRA's graph cell index recognise questions that match more than one table cell? It is compared with a flat table parser that uses the same shared selector, on the same inputs.

## Arms

| Arm | How it builds candidates | Shared |
|---|---|---|
| `graph` | Cells reachable in HydraDB/SelfGraph from the mapped passage (table → row → cell → column) | One selector turns question constraints plus candidate cells into a status and a candidate list |
| `flat` | Cells from `retrieval.parse_table` on the same passage text, with no graph | The same selector, unchanged |

The selector must not branch on arm. Any change to it applies to both arms.

## Inputs (oracle source)

- Each item supplies the question text and the mapped reference passage: caption, section and table.
- **Inference must never see** the gold answer, the annotation labels, `competing_values`, annotator reasons, or any file under `ambiguity/` other than the `question` and passage fields of the item packs.
- Retrieval is out of scope: both arms get the oracle passage.

## Development and freezing

1. **Develop on train only.** Adapters and the selector may be developed and tuned on Telco-DPR **train** questions, including the 150 train items in `ambiguity/pack-{1,2,3}.jsonl` and `ambiguity/majority.json`.
2. **Freeze before predicting.** Record the commit or SHA-256 of the adapter and selector source before generating test predictions.
3. **Predict once.** Generate predictions once for all 519 labelled test items: `ambiguity/test/pack-*.jsonl`, in which `item` maps to `id`. A crash may be fixed and the run repeated, but both runs must be disclosed and no settings may change.
4. **Score last.** Scoring is done by the methodology owner with `score_step3.py`, after both prediction files are complete.

## Prediction format

There is one JSONL file per arm, with one line per test `id` (519 lines, no duplicates, none missing).

```json
{"id": "<test query id>", "status": "ambiguous|single|unresolved|unsupported", "candidates": [{"row": 0, "col": 0, "value": "..."}]}
```

- `row` and `col` are zero-based indices into the passage table as `retrieval.parse_table` returns it, header rows included. `value` is the cell text.
- `ambiguous` needs at least 2 candidates, carrying at least 2 distinct normalised values.
- `single` needs exactly 1 candidate.
- `unresolved` means the selector could not decide: constraints matched nothing usable, or a tie it cannot classify. Candidates are optional.
- `unsupported` means the passage holds no parseable cell or no cell that can answer the question. Candidates are optional and ignored.
- A file that breaks any rule above is **rejected as a whole**. Nothing is silently repaired.

## Labels and populations

Labels come from `ambiguity/test/labels-AC.json`, the consensus of two independent Claude Haiku annotators under frozen [RULES.md](RULES.md) (κ = 0.829 on 519 items). These are model annotations, not human labels.

| Population | n | Role |
|---|---:|---|
| Consensus AMBIGUOUS | 78 | **Primary** |
| Consensus SINGLE | 343 | **False-flag denominator** |
| Consensus GOLD_ISSUE / OTHER | 43 / 11 | Reported descriptively |
| Disputed (A ≠ C) | 44 | Reported descriptively; excluded from primary and false-flag metrics |

## Metrics

1. **Primary: flag recall.** The share of the 78 consensus-ambiguous items predicted `ambiguous`, with a Wilson 95% interval.
2. **False-flag rate.** The share of the 343 consensus-single items predicted `ambiguous`, with a Wilson 95% interval.
3. **Status distribution** for every population, with `unresolved` and `unsupported` counted **separately**. Neither counts as a flag or as a correct single.
4. **Paired graph vs flat comparison**, only when exactly two files are given:
   - discordant counts and an exact two-sided McNemar p-value, on the primary set and on the false-flag set;
   - a passage-clustered bootstrap 95% interval for the recall difference (5,000 resamples, seed 20261215). The cluster is the pack's `source` and caption.
5. **Exploratory candidate-value overlap.** The annotations give competing values only as free text (annotator A and C `competing_values`), not as coordinates. For consensus-ambiguous items predicted `ambiguous`, the scorer reports the share where at least 2 distinct predicted values appear as numbers in the union of the annotators' competing values. This can only be checked for numeric values. Non-numeric items are counted as not checkable. It is never a headline.

## Decision rule (fixed now)

Report "graph detects underspecified questions better than flat" only if **both** hold:
- the graph has higher flag recall, with exact McNemar p < 0.05 on the 78 items;
- the graph's false-flag rate is no more than 5 percentage points above flat's.

Otherwise report either "no detectable difference" or the observed direction with its interval.

**Separately**, an arm may be described as "flags X% of underspecified questions" using its recall and Wilson interval, whatever happens in the comparison. Every result also gets the context number from the V1 full run: the readers answered 88% of these items confidently and matched the gold on 14%.

## Limitations (to be stated with results)

- **The labels are model annotations.** The two Haiku annotators shared a model and rules, so their agreement is not independent human validation. A human spot-check of 30 items is still pending.
- **The disputed items** (44) could shift the true ambiguous share from 15.0% to 18.9%.
- **The source is given as an oracle.** It measures detection when the right table is known, not end-to-end performance.
- **Coordinates are checked for type and range only.** The scorer does not verify that cells exist in the source table. The exploratory value overlap is the only content check.
- **The Telco-DPR corpus has known layout defects** (for example, Tables 6.7.2-2a and 6.7.2-2b are misaligned; see `../openntn-audit/REPORT.md`). Parsers may mislocate cells there, and the effect falls on both arms.
- **Telco-DPR questions are generated one passage at a time**, so ambiguity rates may not carry over to engineers' real requests.

## Command

```sh
python3 ambiguity/score_step3.py graph.jsonl flat.jsonl
```

The arm names come from the file stems. The scorer uses the standard library only and writes JSON to stdout, including the SHA-256 of every input file. Optional flags: `--labels`, `--packs-dir`.
