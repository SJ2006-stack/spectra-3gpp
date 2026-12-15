# What did following links add?

On 523 official Telco-DPR test questions, the V2 graph ranking placed 414 reference passages in the first three excerpts. The original structured control placed 395. The stronger direct lookup control placed 410. The latter retained cell and term lookups, including identical seed-to-table keys for cell selection. It disabled only the neighbor scoring from seed passages. Both original rankings reproduced exactly through position five before scoring the ablation.

| V2 retrieval method | Hits at three | Full graph wins / losses against method | Two-sided exact McNemar p |
|---|---:|---:|---:|
| Structured control | 395 | 19 / 0 | 0.0000038 |
| Direct anchors and same cell access, neighbor scoring disabled | 410 | 5 / 1 | 0.219 |
| Only seed REFERENCES_TABLE edges removed | 412 | 4 / 2 | 0.688 |
| Full graph | 414 | — | — |

The extra four net hits over direct lookup are inconclusive. The source-cluster bootstrap interval runs from 0 to +1.76 percentage points. The direct arm still uses a graph-derived index. This isolates scoring from neighbors, without testing whether another database could do the same job. These exploratory comparisons overlap and cannot be added together. [Protocol](neighbor-protocol.md) · [All rankings and paired tests](neighbor-results.json)

## How much evidence reaches the reader?

The graph at depth three and the original control at depth four both found 414 mapped sources. They shared 404 successes with ten unique to each. Repacking the frozen lists used 1,401,328 versus 1,899,876 UTF-8 bytes, a 26.2% reduction in source text. Every three-excerpt hash matched the recorded input. Four excerpts are a hypothetical budget. This comparison measures neither token charges nor answer quality. [All depths](budget-replay.json)

## What happened in the separate V1 answer run?

The V1 answer traces have different rankings. They include 400 versus 394 top-three hits. All six recovered passages were cited, but only two yielded exact answers. Across 519 labeled questions Graph scored 185 vs 181 exact and 173 vs 170 exact with a matching citation (five wins, two losses, p = 0.453). A correct passage does not guarantee that the selected cell is right. [Paired diagnostics](graph-contribution.json)

## Reproduction

From spectra-v2 in the combined release, run the following after setup.

```sh
.venv/bin/python graph_contribution.py | diff -u docs/graph-contribution.json -
.venv/bin/python budget_replay.py | diff -u docs/budget-replay.json -
# To regenerate the neighbor experiment, first export the indexed HydraDB corpus.
make project
.venv/bin/python neighbor_trial.py
```

The last experiment requires the same index and model cache as the [projection trial](projection-plan.md). No new reader responses are requested.
