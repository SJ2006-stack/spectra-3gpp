# Protocol A: graph increment on the official Telco-DPR retrieval metric

Frozen 2026-12-15, before any development run. Later changes go only in a dated **Amendments** section at the end; nothing above it is edited.

## Question

Can HydraDB/SelfGraph traversal add more mapped passages to the top 3 than the current graph arm (414 of 523) does, beyond the matched Graph-off control (395 of 523)? The metric is Telco-DPR's own: Top-K passage accuracy.

## Rules

1. **Development uses the train split only:** 1,218 questions, IDs disjoint from test. Test questions, labels and rankings must not be read during development, and that includes the frozen test rankings in `spectra-v2/frozen/`.
2. **Candidate traversal edges**, each one ablatable and recorded:
   - section siblings;
   - caption to table;
   - explicit "See Table / clause" references, resolved within the corpus;
   - same-table rows and cells (as now).

   Fusion weights and hop limits are tuned on train only.
3. **Matched control:** the same seeds, reranker and budget with graph traversal off. This is the existing Graph-off arm, unchanged. The new graph arm differs **only** in graph traversal.
4. **Freeze:** before the single test run, record the source hashes, configuration fingerprint and train results in `freeze.sha256` and `train-results.json`.
5. **One test run** on all 523 test questions. A crash may be fixed with no logic change, and both runs are disclosed.

## Gates (fixed now)

- **Kill:** if the best train configuration adds fewer than +5.0 points top-3 over Graph-off on train, stop and report the train result. Do not run test.
- **Regression guard:** on train, there must be no more than 2 losses against the current graph arm per 100 questions. If there are more, the configuration is rejected.

## Test metrics

Computed the same way as `frozen/paired-top3.json`:
- top-1, top-3 and top-5 counts;
- paired wins and losses against Graph-off and against the current graph arm, with exact McNemar;
- bootstrap 95% interval grouped by reference passage (5,000 resamples, seed 20261215);
- retrieval latency p50 and p95, measured on the same machine as the Graph-off arm.

The answer-stage reader is **not** run in this protocol.

## Reporting

Report the result even if test does not reproduce train. Existing frozen results are never replaced: the new arm is added beside them.

## Amendments

(none)

- **2026-12-15, superseded before any run under it.** The team had already run the equivalent train-only study under `spectra-v2/docs/train-edge-plan.md`. Its best train configuration added +4.02 points, under the five-point gate, so no test run was made. Nothing was run under this file.
