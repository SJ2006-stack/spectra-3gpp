# SPECTRA architecture

[Guided demo](https://spectra-live.shrianshjaiswal.me/) · [V2 results](README.md#v2-results) · [Run the evaluation](README.md#run-the-submission-from-the-repository-root)

Start in [engine.py](spectra-v2/engine.py#L67-L79). This is where the search methods diverge. The browser demo reads saved outputs. A fresh evaluation runs the pipeline below.

```mermaid
flowchart TD
    D["984 Telco-DPR passages"] --> I["Build the search index"]
    D --> F["Extract table facts and references"]
    F --> S["SelfGraph inserts text and facts"]
    S --> H[("HydraDB")]
    I --> V["Vector search"]
    I --> B["Hybrid search"]
    B --> C["Structured search"]
    C --> G["Expand five starting passages"]
    H --> G
    G --> R["Merge evidence paths into the ranking"]
    V --> P["Select three excerpts per method"]
    B --> P
    C --> P
    R --> P
    P --> M["Gemini 3.5 Flash-Lite"]
    M --> A["Check answers and citations"]
    A --> E["Save traces and score results"]
```

## Follow one question

[Open the recorded question](https://sj2006-stack.github.io/spectra-3gpp/compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad) about the scaling factor for 20 clusters. The first entry in the [saved paths](spectra-v2/frozen/replayed-wins.json) is this case.

| Step | Open this code | What happens |
|---|---|---|
| 1. Build the graph | [Extract facts](spectra-v2/graph_engine.py#L186) · [Insert a batch](spectra-v2/graph_engine.py#L324-L332) | SPECTRA parses the report structure. SelfGraph accepts the text, source identifiers and supplied facts through [HydraDBStore](spectra-v2/graph_engine.py#L103-L108). |
| 2. Find candidates | [Search](spectra-v2/retrieval.py#L305-L320) · [Rank](spectra-v2/engine.py#L67-L79) | Vector search ranks passages by similarity. Hybrid adds keywords. Structured search adds table and row matching. The graph starts from the same structured ranking. |
| 3. Follow the reference | [Expand](spectra-v2/graph_engine.py#L578) · [Merge rankings](spectra-v2/fusion.py#L8) | Section 7.5 points to Table 7.5-4. The graph links that table to its containing passage. Its rank changes from fourth to third. |
| 4. Read and check | [Pack excerpts](spectra-v2/engine.py#L62-L64) · [Check cells](spectra-v2/engine.py#L180-L202) | Each method supplies at most three excerpts of 1,100 bytes each. Gemini reads **1.178** from excerpt three. The graph pipeline also checks whether a proposed cell is visible. |
| 5. Verify | [Evaluation runner](spectra-v2/evaluate.py#L146) · [Report](spectra-v2/submission_report.py#L25) | The runner saves rankings, answers, citations, timing and estimated costs. The report scores the saved rows. |

[Remove the table reference](podium-review/neighbor_cases.json) and this passage ranks fourth again. Across all questions, [retaining cell access while disabling neighbor scoring](spectra-v2/docs/graph-contribution.md) left 410 hits versus 414 with the full graph. The difference was inconclusive.

## Where to look next

- **Website** · [Guided examples](spectra-v2/web/src/Home.tsx), [review and approval rules](spectra-v2/web/src/Review.tsx), [version comparison](spectra-v2/web/src/Edition.tsx) and [recorded or live data access](spectra-v2/web/src/api.ts).
- **Benchmark** · [Dataset manifest](spectra-v2/data/manifest.json), [scoring rules](spectra-v2/docs/scoring.md) and [complete V2 traces](spectra-v2/results/). The earlier [V1 implementation](spectra/) has its own reader and index.
- **Separate audits** · The [ns-3 comparison](evidence/ns3-official/REPORT.md) checks simulator code against published tables. The [edition study](evidence/release-test/README.md) measures version selection. Neither contributes to the official test score.
