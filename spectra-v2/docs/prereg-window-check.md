# Graph excerpt development check

Use the first 80 questions in the existing hash-sorted training split. Keep the same graph-ranked three passages. Capture the raw resolver hit from HydraDB before checking visibility. Compare the existing compact excerpt, the experimental lexical control and the graph-selected excerpt at 1,100 UTF-8 bytes per source. Score the number of mapped passages containing the literal normalized reference answer and count clipped hits before and after. Report both gains and losses. Treat this as a development diagnostic, with no claim about reader accuracy. Do not use official test labels to choose parameters.

## Observations

[Captured rankings and raw cell hits](train-hits.jsonl) · [Counts](train-windows-graph.json)

Of the 80 training questions, 64 had a nonblank answer and mapped source in the top three. Fifteen queries returned a resolver hit. Guided selection changed two excerpts. Literal visibility reached 43 for the original, 44 for the lexical variant and 44 for graph-guided packing. The improved lexical baseline already covered the single clipped literal. We observed no additional gains or losses from the graph hint. The remaining missing literals need not be packing errors.

Replay with `.venv/bin/python train_windows_graph.py docs/train-hits.jsonl`.
