# What changed at the three-passage cutoff?

Graph recovered 19 additional reference passages and lost 0 across 523 paired test questions versus graph_off. Both hit on 395. Of the wins, 17 promoted a seed from rank four or five and 2 brought the reference in from outside the five seeds.

## Recorded path to the first result

| Relations | Questions | All top 3 seeded | First outside seeds | Wins | Losses | Wins with reference first |
|---|---:|---:|---:|---:|---:|---:|
| CONTAINS_TABLE | 32 | 32 | 0 | 0 | 0 | 0 |
| HAS_ROW → HAS_CELL → IN_COLUMN | 326 | 312 | 1 | 16 | 0 | 6 |
| IN_CLAUSE → IN_CLAUSE | 56 | 56 | 0 | 2 | 0 | 0 |
| MENTIONS_TERM | 34 | 33 | 0 | 1 | 0 | 0 |
| No recorded path | 55 | 49 | 0 | 0 | 0 | 0 |
| REFERENCES_TABLE → CONTAINS_TABLE | 20 | 18 | 0 | 0 | 0 | 0 |
| Total | 523 | 500 | 1 | 19 | 0 | 6 |

76 first-result paths crossed between distinct passages. 500 questions kept all three results within the seed pool.

The five graph_off results are the expansion seeds. A clause or table-reference crossing connects two distinct passages, which can both be seeds. Cell paths show table structure. Direct table and term paths start at the question. Seed membership alone says nothing about whether graph scoring changed the order.

Only rank one has a path field. For wins at ranks two and three the reference route is unknown. A missing path at rank one leaves other candidates unobserved. Fusion also scores ten base candidates, so outside the five seeds does not imply absent from the base ranking. These descriptive groups cannot isolate individual edge effects or establish answer accuracy.

## Changed questions

| Question ID | graph_off reference rank | Graph reference rank | Graph first-result relations |
|---|---:|---:|---|
| 01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad | 4 | 3 | IN_CLAUSE → IN_CLAUSE |
| 022b34b5-1d92-4826-ad30-f3eb6eca96f9 | 4 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 00060870-ad56-4724-9507-d210ff161782 | 5 | 1 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 8345fe7d-cd62-4b82-8284-ab04c9648f8c | 4 | 1 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 7ee7c657-27c4-4500-aec8-9acdc39087b2 | 4 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 4e3f6a0f-cd85-4a26-a470-f0b458baa989 | 5 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 3d216de2-69de-4242-a94c-1ebb72df24aa | 4 | 1 | HAS_ROW → HAS_CELL → IN_COLUMN |
| c4bbbe79-562a-4cdf-ac33-91b03aec38d9 | 5 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 7716c2a7-01e2-4518-893b-86330b7c3add | 5 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 05c16a93-0558-4dfd-8dfc-a6002c3fb8d1 | 5 | 2 | MENTIONS_TERM |
| 69dd8946-16f0-4e36-a69e-bced8da02b5c | 5 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 08e63625-2679-4309-be1d-4f8f153927b3 | 4 | 1 | HAS_ROW → HAS_CELL → IN_COLUMN |
| d821875e-f244-4e5f-8903-87f7f7ba96a0 | 4 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| a911e5eb-523a-47de-bb7f-a5a46ab5329f | 5 | 2 | IN_CLAUSE → IN_CLAUSE |
| a012e3e4-3ca5-4e70-952d-7d6abb59d996 | 4 | 1 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 6b6debca-de9a-4894-949a-7b165c89a147 | >5 | 1 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 2edb4a87-5eed-4df6-be2c-4af5db7eb73b | >5 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 7eaefc57-18d1-422d-98be-f46a3fe2c4ec | 4 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |
| 0d9a4a25-a38a-4515-b63b-afb4b6e2501a | 5 | 3 | HAS_ROW → HAS_CELL → IN_COLUMN |

Run `python graph_audit.py` from the project root. The script checks the frozen retrieval log and local Parquet inputs against their manifests. See [paired estimates](../frozen/paired-top3.json) for source-cluster uncertainty.
