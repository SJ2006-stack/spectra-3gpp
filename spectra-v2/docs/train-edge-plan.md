# Training-only traversal evaluation

Run the 1,218 Telco-DPR training questions against the local graph projection. Use the existing structured retriever and reranker to generate ten base candidates. Compare top-three target passage recall for graph-off, current graph expansion from the leading five base candidates, and section-guided reference traversal.

The candidate adds a bounded second traversal step through numbered table references. From the ten base candidates, retain the five existing seeds and add up to five passages reached by following a seed's clause to sibling passages in the same specification and clause. A sibling qualifies only if it references a numbered table and shares at least two non-stopword query tokens with its section heading or first line. Prioritize more shared terms, then passage ID. Expand from this seed set with the standard limits and fuse using the existing graph path weights. This tests whether a clause neighbor can supply a relevant table reference when the base seeds omit it.

The gate is an absolute improvement of at least five percentage points in Recall@3 over graph-off on all training questions. Report current graph recall and paired gains and losses as diagnostics. Freeze the implementation before examining evaluation scores. A training pass would warrant a separate test decision. This run uses only the training split and does not evaluate test questions.

Run from the `spectra-v2` directory using the existing virtual environment, dense retrieval cache, and graph projection.

```sh
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OPENBLAS_NUM_THREADS=1 .venv/bin/python train_edges.py
```

The command writes per-question top-three rankings, bridge seeds, and aggregate counts to `docs/train-edge-results.json`. Preparation time includes loading the graph projection and warming the retriever.
