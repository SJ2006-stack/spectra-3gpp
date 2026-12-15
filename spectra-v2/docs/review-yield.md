# What to review first

From the 519 labeled test questions, V2 Graph answered 402 and abstained on 117. We formed a review queue without consulting the labels. For each non-abstaining V2 response, queue the case if V1 abstained, gave a different normalized answer, or cited a different passage. Only after selection do we use the exact answer and mapped source for evaluation.

| Review group | Answered | Exact with mapped citation | Failed either check |
|---|---:|---:|---:|
| Disagreement or V1 abstention | 161 | 28 | 133 |
| Same answer and citation | 241 | 144 | 97 |
| All V2 answers | 402 | 172 | 230 |

The queue contains 40.0% of the non-abstaining answers and catches 57.8% of their failed checks. A uniform random sample of the same size would have 161 × 230 / 402 = 92.1 expected failures. Agreement still leaves 97 failed checks, so it cannot authorize automatic approval. Format differences and imperfect labels can also cause a failed check. This is a retrospective comparison with two already available runs. Producing both live would require two pipelines. No human review time or business savings were measured.

## Estimated inference cost per exact answer with a matching citation

Divide the total estimated reader cost for all 523 questions by the count of cited exact matches among 519 labeled questions. V2 Graph cost $0.001228 per such result, compared with $0.002180 for vector and $0.001219 for graph-off. Graph's 43.7% reduction against vector reflects more correct outputs despite higher per-question costs. The cost of running both readers for review triage is separate. These figures omit infrastructure, indexing and review labor.

[Review queue](review-queue.csv) · [Counts and IDs](review-yield.json)

To reproduce, run `.venv/bin/python review_yield.py > docs/review-yield.json` in spectra-v2. The script also regenerates the CSV and needs both archived runs.
