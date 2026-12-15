# Ambiguity in Telco-DPR training questions: model-annotated results

**These are model annotations, not human labels.** Three Claude Haiku 5.5 annotators worked independently (separate runs, no shared files) under [RULES.md](RULES.md), which was frozen before any labelling. All three used the same model and rules, so their agreement is not independent human validation.

- **Sample:** 150 nonblank-answer **train** questions.
  - Items 1–50 are the gate sample (`random.Random(20261215)`), also rated by Astra (GPT-6.3) in `../ASTRA-gate.csv`.
  - Items 51–150 come from `random.Random(20261216)`.
  - No test questions were used.
- **Agreement:**
  - Fleiss κ = 0.917; all three annotators agree on 140 of the 150 items.
  - Reasons are worded differently from file to file, which suggests the labellers did not copy each other.

| Majority label | Count | Share |
|---|---:|---:|
| SINGLE | 96 | 64.0% |
| **AMBIGUOUS** | **31** | **20.7%** (bootstrap 95% CI 14.7–27.3%) |
| GOLD_ISSUE | 16 | 10.7% |
| OTHER | 7 | 4.7% |

**Against Astra's independent gate labels (items 1–50):**
- Astra marked 20 items UNCLEAR. The Haiku majority labelled 12 of them AMBIGUOUS, 5 GOLD_ISSUE, 1 OTHER and 2 SINGLE.
- Of Astra's 30 SINGLE items, the Haiku majority agreed on 28 and marked 2 as OTHER.

**Examples.** The gold value is one of several cells that match the question as asked:

| Item | Question | Gold | Competing cells |
|---:|---|---|---|
| 11 | Mean throughput for Case 5 at 6.6 Mbps offered traffic | 19.22 | 13.42 (DoT), 19.22 (non-ideal LOS), 32.51 (ideal LOS), 2.48 (Omni) |
| 18 | 95th-percentile IoT for Case 5 | 17.22 | 13.80 (RU 20%), 17.22 (RU 50%) |
| 8 | Ka-band 3 dB beamwidth | 4.4127° | 0.4412° (GEO), 4.4127° (LEO) |

**What this means:**
- Roughly one in five benchmark questions leaves a deciding condition unstated.
- A strict scorer rewards guessing the same condition the gold happens to use.
- An auditor should instead return UNRESOLVED and list the candidates.

**Next steps, in order:**
1. Apply the same frozen rules once to the 523 test questions.
2. Measure each arm's confident-answer rate and accuracy on the ambiguous subset.
3. Measure candidate recall from the graph's cell index against a flat table parser.
4. Have a human spot-check 30 items.

Files: `A|B|C-pack-{1,2,3}.csv` (labels), `majority.json`, `pack-*.jsonl` (inputs).

## Test split (labelled once with the frozen rules, 2026-12-15)

Two independent Haiku annotators (A and C roles) labelled all 519 labelled test questions. They agreed on 475 (Cohen's κ = 0.829). Consensus labels: SINGLE 343, **AMBIGUOUS 78 (15.0%)**, GOLD_ISSUE 43, OTHER 11. The 44 disagreements are left unresolved; 20 of them involve AMBIGUOUS, so the true rate is between 15.0% and 18.9%. Files: `test/A-*.csv`, `test/C-*.csv`, `test/labels-AC.json`.

Behaviour of each arm in the full V1 answer run (Gemini 3.1 Flash-Lite, all 519 labelled test questions), split by consensus label:

| Label | Arm | n | Answered (did not abstain) | Exact match with gold |
|---|---|---:|---:|---:|
| SINGLE | vector | 343 | 63% | 28.0% |
| SINGLE | graph_off | 343 | 86% | 46.1% |
| SINGLE | graph | 343 | 86% | 46.9% |
| AMBIGUOUS | vector | 78 | 62% | 7.7% |
| AMBIGUOUS | graph_off | 78 | 88% | 14.1% |
| AMBIGUOUS | graph | 78 | 88% | 14.1% |
| GOLD_ISSUE | graph | 43 | 74% | 7.0% |

On ambiguous questions, the strongest arms still give one confident answer 88% of the time and match the gold only 14% of the time. None of the arms, SPECTRA's graph included, flags the missing condition. This measures a shortcoming common to all arms, not a graph win. Next step: a candidate-listing auditor, compared head-to-head with a flat table parser.
