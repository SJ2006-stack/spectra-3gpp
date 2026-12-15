# Graph-guided excerpt packing

The comparison asks whether a resolver-selected row changes the evidence available to a reader when passage IDs, reader, prompt and excerpt budget are fixed. Use `packing_graph.compact(doc, question)` in the lexical arm and pass the raw resolver hit in the graph-guided arm. Run the same per-passage packer on every supplied passage. Apply graph focus only to the passage named by the hit and only when its zero-based row and column still contain the saved cell value.

Each arm gets 1,100 UTF-8 bytes per passage. For tables, both arms use the same ordered layout of caption, complete stacked headers, selected row, adjacent body rows and lexical fill. Both rank lexical rows by question-token overlap, weighting rare terms, numeric matches, row labels and matches in columns whose headers overlap the question. Ties retain source order. Captions may be shortened to leave space for the selected row. When the graph row is unavailable or cannot fit whole, use the lexical result. If the complete header itself exceeds the budget, emit the caption only and count that case as unavailable for row focus. Keep the production excerpt for prose.

Before held-out evaluation, freeze the packer, resolver, reader and scoring configuration. Record how many valid graph hits appear in the final excerpt and how many fall back because the row or header exceeds the budget. Measure the paired difference in label visibility, cited exact accuracy and mapped-passage verified accuracy. Report matched question counts and paired gains and losses. Keep deterministic resolver answer overrides in a separate arm so their effect can be measured separately from row placement.

## Training evidence

The eight existing `reader-study/visible-prompt.jsonl` records are the source of reader outputs. Use the original prompt output, join IDs against the training split, and retain rows where the ranked first passage is the reference and the saved exact flag is false. All three qualifying records match a freshly rebuilt production context hash. For these records, compare normalized literal labels with the original packed reference and inspect the complete source where the label is missing.

| Failure class | Records | Evidence |
| --- | ---: | --- |
| Literal answer clipped | 1 | SC19 is in the complete table and absent from the excerpt. |
| Visible answer, wrong column | 0 | No qualifying saved response establishes this. |
| Scoring or equivalent formatting | 0 | The saved Doppler answer adds kHz where the table labels the row in Hz. |
| Other | 2 | One label is absent as an exact normalized string from the full source. The other is the Doppler unit mismatch. |

The matched lexical packer still clips SC19. The saved reader run lacks a graph cell trace for this question, so it cannot establish a reduction in clipped reader failures. The 50% reduction criterion remains unverified.

Across all 1,212 nonblank training labels, packing the reference passage directly yielded 828 normalized literal matches with production packing and 833 with the new lexical control, with 9 gains and 4 losses. This diagnostic uses known reference passages and measures string visibility only. All labeled training references parse as tables. The prose regression test checks byte-for-byte equality with production packing.
