# Train reader and resolver ablation

`ablation_grid.py` prints the train design by default. It requires an explicit
`--run` to rank passages, query the indexed cell resolver, and call a locally
served Ollama reader. Run from the SPECTRA v2 directory.

```sh
.venv/bin/python ablation_grid.py
.venv/bin/python -m unittest test_ablation_grid
.venv/bin/python ablation_grid.py --run --limit 10
```

The live command requires the project's retrieval index and graph service,
the graph packer, and the selected Ollama model. The default model is
`qwen2.5:3b`. An optional `--stronger-model <installed-model>` adds a second
full grid under `sensitivity`; choose the model before running. Omit
`--limit` for all train questions with nonblank golds. The runner exposes
only the train split.

The JSON output includes raw text, parsed answers, citation IDs, context
hashes, per-setting totals, and one paired table. Each lexical setting uses
the same packing function with no graph hint. The graph-guided settings pass
the resolved cell to that function. Each condition slices ranked IDs at its
requested k and caps each excerpt at 1,100 UTF-8 bytes. The prompt tells the
reader which citation indices are available. Within a question and model,
settings with identical prompts share the same raw response.

The answer resolver uses the same indexed cell selection and application
rules across all four retrieval arms. Its candidate is derived from the
ranked shortlist and indexed cells. With the answer resolver on, a candidate
can confirm an identical reader answer or fill a numeric answer after a
reader abstention. The candidate's source row and headers must be visible
in the final excerpt. In graph-guided packing, the candidate can guide
excerpt selection with either answer resolver setting. This keeps excerpt
selection fixed when toggling the answer resolver. This isolated experiment
uses explicit reader citations and a single resolver implementation.
Production-specific shared cell checks and numeric citation recovery are
outside this grid.

| Comparison | Control | Treatment | Held fixed |
| --- | --- | --- | --- |
| Graph retrieval | Structure, lexical | Structure + graph, lexical | Resolver setting, k, reader and packing policy |
| Graph packing | Structure + graph, lexical | Structure + graph, graph-guided | Retrieval, resolver setting, k and reader |

The table includes normalized exact and reference-cited exact, each with
paired wins, losses, ties, and a signed count delta, including zero. These
metrics use the repository's existing exact normalization. The final scoring
configuration and test handoff remain pending. Graph-guided packing is
available only on the graph arm, so the graph-packing contrast measures
the incremental packing change within that arm.

The grid and paired report have been exercised with a stub reader and
retrieval. The Ollama comparison and a stronger-reader sensitivity run remain pending.


## Gemini 3.1 Flash-Lite training pilot

The [pilot plan](prereg-grid.md) selected the first eight labeled training examples. All 20 conditions completed. Reusing identical inputs within each question took 46 distinct model prompts for 160 scored outputs. [All conditions and traces](train-grid.json).

| Pipeline | Exact at three excerpts | Exact at five excerpts |
|---|---:|---:|
| Vector | 1/8 | 3/8 |
| Hybrid | 1/8 | 4/8 |
| Graph-off | 2/8 | 5/8 |
| Graph with lexical packing | 2/8 | 5/8 |
| Graph with guided packing | 2/8 | 5/8 |

Each cell in this summary applies to both resolver settings and verified scores. Including five excerpts also increases the maximum source budget from 3,300 to 5,500 bytes. This small change in coverage is a hypothesis for further testing. It does not establish a graph-specific improvement. The separate [80-question graph-guided excerpt check](prereg-window-check.md) also found no extra literal matches from the graph hint.

With the original V2 graph available, run `.venv/bin/python train_grid.py` to repeat the pilot in a fresh checkout. This reads GEMINI_KEY_FILE and may incur API charges. The adapter reuses prior identical training prompts in reader-study/grid-raw.jsonl when resuming. The current official answer run uses a different reader and retains the original three excerpts.
