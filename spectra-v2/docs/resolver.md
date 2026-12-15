# Resolver sensitivity on checkpoint 245

From the repository root, run:

```sh
.venv/bin/python -c 'import asyncio, trial_resolver as r; print(asyncio.run(r.audit(r.corpus.ROOT / "frozen/answers.jsonl")))'
```

The snapshot contains 980 rows across four arms for 245 questions, with unique
question/arm keys and one run fingerprint. The audit scores the 241 questions
with both graph arms and nonblank gold answers. Exact matches require an OK
answer and normalized equality with the gold. Reference-cited exact matches
also require a citation to the labeled reference passage.

| Condition | Exact | Reference-cited exact |
| --- | ---: | ---: |
| Recorded graph | 88 | 79 |
| Recorded graph_off | 87 | 79 |
| Graph with resolver disabled, fixed saved trace | 80–88 | 65–79 |

The graph arm recorded 27 visible resolver hits across those pairs. Removal
produced multiple possible answer/citation outcomes on 16 pairs. A row can
have several possible outcomes that score identically.

For a visible hit with cell verification, the audit holds the ranked IDs and
raw answer fixed and checks that the reconstructed reader context hashes to
the saved context hash. The original raw citation was discarded by the
trace. The reader parser can return no citation or one of the first three
positions. The audit tries all four, retaining each value whose resolver-on
replay agrees with the saved answer, status, citations, cell-verification
flag, and highlight. It then disables the graph-only resolver and reuses
each compatible input through the rest of the same answer processing,
including shared cell checks and numeric citation recovery. Rows without a
visible hit or without a verified cell retain their recorded output. No live
reader or retrieval service is called.

The audit takes each row's minimum and maximum score for each metric and sums
these separately. Relative to recorded graph on this checkpoint, removing the
resolver can cost 0–8 exact matches and 0–14 reference-cited exact matches,
conditional on the saved traces and current replay logic. The endpoints for
different metrics need not describe the same assignment of raw citations.
The intervals give no probability for any assignment and do not quantify
sampling uncertainty. The recorded graph_off arm also changes retrieval and
is scored directly from its own saved outputs.

The reconstruction relies on the current corpus, packing, reader parser, and
post-processing. It checks context hashes on replayed rows and matches
selected output fields. It leaves latency, token counts, and graph paths out
of the comparison. The snapshot reader consumes newline-terminated records
and skips an unterminated tail. The resolver audit indexes by question and arm
and checks fingerprint equality within each pair. Use a single run with
unique keys when auditing another snapshot.
