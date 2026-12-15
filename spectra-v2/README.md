# SPECTRA: check simulation inputs against the right 3GPP version

[V2 submission results](../README.md#v2-results) · [Architecture](../ARCHITECTURE.md) · [Guided tour](DEMO.md)

[Open the recorded demo](https://sj2006-stack.github.io/spectra-3gpp/#edition) · [Audit a sheet locally](https://sj2006-stack.github.io/spectra-3gpp/#batch) · [Pilot scope](https://sj2006-stack.github.io/spectra-3gpp/pilot.html)

[60-second walkthrough](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4) · [Compare all 523 V1 questions](https://sj2006-stack.github.io/spectra-3gpp/explorer.html) · [Inference costs and pilot economics](docs/cost-study.md) · [Routing experiment](docs/routing-results.md)

**Try this in 30 seconds.** Keep 5° and 0.0352. Release 19 alone leaves two possible values. Select v19.0.0 to confirm the input, then switch to v19.1.0. The same input now fails. Inspect the correction and try 0.2397. The demo runs in your browser using recorded evidence. No hosted model or database is required.

**The pain.** A simulation input can be copied from a real 3GPP table and still be wrong: the wrong release edition, the wrong configuration column, or a question that never said which condition applies. **SPECTRA** retrieves the table cell with HydraDB SelfGraph, shows the release, table, row and column, and returns UNRESOLVED with the candidate cells when a deciding condition is missing. An engineer still checks the original table before sign-off.

Status: a hackathon research prototype. There are no customers and no outreach replies yet. Every number below links to the file it came from.

## Evidence checklist (GraphRAG "Prove It")

| Challenge requirement | Where it is | Status |
|---|---|---|
| HydraDB + SelfGraph used | [Retrieval results](frozen/retrieval.json), [path audit](docs/graph-audit.md), [How it works](#how-it-works) | Graph arm = Graph-off + HydraDB paths |
| Public benchmark, official split | Telco-DPR, 523 test questions, [manifest](data/manifest.json), [split audit](split_audit.py) | Official test IDs all retained |
| Beat vector RAG | Retrieval and answers below, [retrieval](frozen/retrieval.json), [V2 report](docs/results.md#v2-full-run) | Yes, both |
| Fair controls | Graph-off (hybrid plus table and row matching) with the same three-passage reader budget; [paired analysis](frozen/paired-top3.json), [cell ablation](frozen/no-cells.jsonl) | Retrieval: graph wins. Answers: tie with the control |
| Latency and cost | [Full V2 timing and costs](docs/results.md#v2-full-run) | Graph retrieval is slower |
| Root `make eval` | [Run from the repository root](../README.md#run-the-submission-from-the-repository-root) | Replay with `LIVE=0` for free. Fresh inference requires Docker and Gemini. |
| Buyer and go-to-market | [Buyers](docs/buyers.md), [market](docs/market.md), [public signals](../GTM-public-signals.md) | Hypotheses, nothing validated |

## Headline

**V2 retrieval, official test split, matched control.** On all 523 test questions, only three excerpts reach the reader. HydraDB ranking kept every Graph-off top-three hit and added 19: 414 versus 395, with 19 wins and 0 losses. The gain is +3.63 percentage points, grouped bootstrap 95% interval +2.09 to +5.37. Against vector retrieval the top-three counts are 414 versus 234 ([paired analysis](frozen/paired-top3.json), [retrieval scores](frozen/retrieval.json)).

| Retrieval arm | Top 1 | Top 3 | Top 5 |
|---|---:|---:|---:|
| Vector | 118 | 234 | 281 |
| Hybrid | 171 | 313 | 368 |
| Graph-off (hybrid + table and row matching) | 298 | 395 | 423 |
| Graph (Graph-off + HydraDB paths) | 325 | 414 | 428 |

**Stricter control.** Keeping cell access and disabling neighbor scoring yielded 410 hits. Restoring neighbors gained five and lost one (p = 0.219). The original 19-hit gain covers the full retrieval pipeline. At three excerpts it matched the original control’s four-excerpt hit count with 26.2% fewer packed source bytes in a replay. [Ablations, budget curve and separate V1 answer evidence](docs/graph-contribution.md).

With cell lookup disabled and the same seeds, there were 400 top-three hits. Restoring cells recovered 15 and lost one: an S-band and Ka-band antenna source fell from rank two to five ([cell ablation](frozen/no-cells.jsonl), [replayed paths](frozen/replayed-wins.json)).

**Answers, V1 full run.** Each arm answered all 523 test questions (Gemini 3.1 Flash-Lite). Scores use the 519 labeled questions. Graph beats vector by 14.84 percentage points on exact answers (95% interval +10.96 to +18.80). **It does not beat the strong Graph-off control**: 185 versus 181 exact, interval −0.20 to +1.88, which includes zero ([V1 report](docs/results.md)).

| Arm | Exact / 519 | Verified / 519 |
|---|---:|---:|
| Vector | 108 | 93 |
| Hybrid | 141 | 129 |
| Graph-off | 181 | 170 |
| Graph | 185 | 173 |

**V2 answers, complete.** Gemini 3.5 Flash-Lite processed all 523 questions across four methods (2,092 responses). Four questions lack labels. Timing and estimated inference costs include all 523 questions per method.

| Method | Exact / 519 | Exact with source / 519 | Mean time | p95 | Estimated USD per question |
|---|---:|---:|---:|---:|---:|
| Vector | 103 (19.85%) | 92 | 2.80 s | 5.86 s | 0.00038351 |
| Hybrid | 141 (27.17%) | 127 | 2.80 s | 5.87 s | 0.00038588 |
| Graph-off | 184 (35.45%) | 171 | 2.80 s | 5.97 s | 0.00039871 |
| Graph | 185 (35.65%) | 172 | 4.65 s | 9.81 s | 0.00040395 |

Graph versus vector RAG yielded 96 wins and 14 losses (+15.80 percentage points, source-clustered 95% interval +11.53 to +20.15). Graph versus graph-off yielded 15 wins and 14 losses (+0.19 percentage points, source-clustered 95% interval -1.89 to +2.23).

The graph arm includes an additional visible-cell check. The comparison measures the whole pipeline. The recorded demo retains a historical 245-question V2 snapshot. The two versions use different readers. [Paired statistics](docs/v2-complete.json) · [Run metrics](results/metrics.json)

## What we found that others miss

**1. Many benchmark questions are underspecified (model-annotated).** Two Claude Haiku annotators labelled all 519 test questions; they agreed on 475 (Cohen's κ 0.829). Consensus: 78 ambiguous (15.0%), 343 single-answer ([labels and results](../ambiguity/RESULTS.md)). **These are model annotations, not human labels.** A human spot-check of 30 items is still pending. On the ambiguous questions, the V1 graph and Graph-off arms answered 88% of them and matched the gold 14.1%. No arm flagged the missing condition ([same file](../ambiguity/RESULTS.md)). Given the reference passage, a selector flagged 38 of the 78 (48.7%) and falsely flagged 30 of 343 clear ones (8.7%) ([protocol](../ambiguity/STEP3.md), [scores](../ambiguity/step3/README.md)). The selector often leaves items unresolved, so it supports review alongside the table, not automatic approval.

**2. Wrong-release evidence from 3GPP's own change requests.** Primary sources are 3GPP documents ([verification](../evidence/cr-verification.md)).
- TR 38.811 v15.3.0, Table 6.7.2-4a: the cross-correlation values "are not correct because they do not result in a positive definite matrix and can thus not be used". CR0008 fixed them in v15.4.0. We verified 77 changed cells ([report](../evidence/38811/REPORT.md)).
- CR0007 repaired a mis-implemented CR0006, one version later ([verification](../evidence/cr-verification.md)).
- TR 38.901 Table 7.7.5.1-1, CDL-A ZOA scale factor at 5° spread: 0.0352 in v19.0.0, 0.2397 in v19.1.0, via CR0028. Both are Release 19 ([report](../evidence/38901/REPORT.md)).

**Which edition applies?** In a separate [375-question diagnostic](../evidence/release-test/README.md), HydraDB and a version-aware flat index both resolved all 250 edition-specific requests and flagged all 80 conflicting values with zero false alarms on 45 controls. Removing edition metadata left 160 changed-value lookups unresolved. This tests deterministic lookups on templates. It establishes the value of version tracking. The graph tied the flat index. [Inspect the source paths](web/public/editions.html).


**3. A defect in the benchmark corpus.** In Telco-DPR Tables 6.7.2-2a and 2b, the header repeats the 10° and 20° columns. The duplicate columns hold the next elevation's value (the second "10°" holds the 20° value), while every uniquely labelled column is correct. 4 test and 10 training questions map to these tables ([OpenNTN audit](../openntn-audit/REPORT.md)).

**4. OpenNTN audit.** We compared 32 scenario files of the OpenNTN simulator with TR 38.811: 12,374 cells matched, 1,136 spec cells were N/A, and 80 mismatches all traced to the corpus defect above. **We found no OpenNTN bug** and reported nothing to its maintainers ([audit](../openntn-audit/REPORT.md)).

**5. A second simulator check.** Our [16-table ns-3 audit](../ns3-audit/independent/README.md) found 94 differences among 2,592 comparable correlations, all in Urban NLOS S-band. An [independent reconstruction from the official 3GPP Word document](../evidence/ns3-official/REPORT.md) reproduced those 94 and found 236 further S-band parameter differences (119 Urban NLOS and 117 Suburban NLOS). In those two scenarios the S-band parameter arrays match the Ka-band tables exactly. At 10° Urban NLOS, the cluster delay spread is 1.6 ns in the code and 3.9 ns in the S-band table. The upstream developers already proposed a fix in [ns-3 !3096](https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096) before this hackathon. Our [independent static check](../evidence/ns3-official/REPORT.md#independent-check-of-an-existing-upstream-fix) found all 1,260 comparable values matched at the proposed revision. The 330 differences are cell comparisons, not separate bugs. We did not run simulations or author the fix.


**6. Following cross-table references.** On [72 constructed reference questions](../evidence/dependency/README.md), the graph and a keyed join each returned all 72 numbers and both sources. Hybrid retrieved the correct number for 32 and both passages for 21. The questions cover eight shared pointers and two destination tables. This diagnostic sits outside the official split.

**7. Training-only traversal.** Following clause siblings to their referenced tables found 970/1,218 mapped passages at three, versus 960 for the current graph and 921 for graph-off. The +4.02 point gain fell below our [five-point threshold](docs/train-edge-plan.md). We kept the original test pipeline. [Training results](docs/train-edge-results.json)


## Negative results and limits

- **Transfer failed.** On a human-designed external dataset, the frozen selector flagged 5 of 300 ambiguous questions (1.67%) and 2 of 474 controls (0.42%). It failed the predeclared criterion ([evidence](../evidence/README.md), [protocol](../evidence/PROTOCOL.md), [scores](../evidence/scores.json)).
- **Graph equals flat on ambiguity.** Given the right passage, the graph and flat parser made identical decisions on all 519 questions. The graph adds traversal paths, not detection ([step 3](../ambiguity/step3/README.md)).
- **Graph answers tie the strong control** (see above). The graph's measured gain is retrieval.
- **Latency.** V1 median retrieval is 168.03 ms for Graph versus 15.35 ms for Graph-off. V2 checkpoint mean retrieval is 2,158.33 ms versus 34.48 ms ([V1 timing](docs/results.md), [V2 timing](docs/latency.md)). Reader time dominates the totals, and V1 mean cost per question is $0.00033264 for Graph and $0.00033217 for Graph-off ([V1 report](docs/results.md)).
- **Split limits.** All 523 test questions point to passages also referenced in training. Three test prompts match a training prompt with conflicting answers. We kept all official test IDs, so this measures generalization within the corpus ([split audit](split_audit.py)).
- **Labels and scope.** Ambiguity labels are model-made, and the selector received the oracle passage. The CR evidence covers two specs and few tables. Table 6.7.2-4a supplies most changed cells ([release-test protocol](../evidence/release-test/PROTOCOL.md)).

## Buyer, price anchor, pilot

- **Buyer hypothesis.** Satellite modem and NTN test teams, with a validation or radio-engineering director owning the budget. The named companies come from public test announcements. **No outreach has happened, and there are no customers or replies** ([buyers](docs/buyers.md), [market](docs/market.md)).
- **Pain signals are not demand.** Public forum complaints show pain only, and we found no public post about a wrong 3GPP table value from an AI tool ([public signals](../GTM-public-signals.md)).
- **When to sell.** Before a simulator upgrade, a validation lead needs to explain which inputs will change and which older results can be reproduced. [NVIDIA Sionna](https://nvlabs.github.io/sionna/phy/api/channel/wireless/3gpp.html) supports older channel models for reproducibility. Its edition pair is outside this demo.- **Proposed pilot.** [Review the offer](web/public/pilot.html) and [sample changes](web/public/sample-audit.csv). For $1,500 over two weeks, trace up to 30 agreed public inputs to their source cells, document conflicts and leave unresolved inputs for review. Compare against manual checks. A 25% reduction in review time with no added errors is the target. We have no measured savings or paid orders. [Buyer test and draft](../evidence/buyer-case.md).

## Try it

Open the local demo at http://127.0.0.1:8788/#proof after `make demo`, or [download the offline review](SPECTRA-offline.zip). [V1 report](../spectra/V1-results.md) · [Walkthrough](DEMO.md) · [Review workflow](docs/review-gate.md)

In the combined archive, `spectra/` is the V1 benchmark and `spectra-v2/` is this workbench. For separate downloads, extract the V1 archive into a sibling directory named `spectra`.

## How it works

**What is in the graph?** Think of a technical report with clickable cross-references. A passage can point to a table in another passage. Within a table, each cell belongs to a row and a column. Those links let a reviewer trace a number back to the conditions that give it meaning. The [20-cluster example](../README.md#why-follow-a-link) shows how following one citation changes what the model gets to read.

**When is a simple lookup enough?** In TR 38.811, Table 6.7.2-1a sends the reader to Table 6.6.2-1 for shadow fading, a measure of how signal strength varies with the surroundings. For a dense city, S-band, a clear line of sight and 10° elevation, the destination gives **3.5 dB**. Both HydraDB and a plain lookup following the same references solved [all 72 checks](../evidence/dependency/README.md). The useful part here is preserving the reference and the conditions so a reviewer can retrace the lookup. This separate diagnostic uses prepared questions and a deterministic reader.

```mermaid
flowchart LR
    D[3GPP passages] --> S[MiniLM + BM25 + table matching]
    D --> T[Extract clauses, references and cells]
    T --> H[HydraDB SelfGraph]
    Q[Question] --> S
    S -->|Five seeds| H
    S --> F[Rank fusion]
    H -->|Scoped paths| F
    F -->|Three excerpts| R[Reader]
    H --> C[Cell check]
    R --> C
    C --> U[Answer and evidence or abstention]
```

The structure and graph arms share a constraint-based reranker. HydraDB can follow a reference to a table outside the seed set. Each arm gives the reader up to 1,100 UTF-8 bytes per excerpt. The cell resolver checks graph candidates against visible evidence and declines ambiguous ties.

## Run locally

For the recorded demo, install uv with Python 3.12, Node.js 22+, npm, Make and shasum. No reader key or database is needed.

```sh
make setup
make verify
make demo
```

For live investigations, stop the demo, start Docker, ensure curl and OpenSSL are installed and choose a reader.

- **Hosted**: set `GEMINI_KEY_FILE` to the absolute path of a private file outside the checkout containing only your Gemini key. The recorded reader was Gemini 3.5 Flash-Lite. Questions and excerpts go to Google. Use public data only.
- **Local**: leave that variable unset, start Ollama and run `ollama pull qwen2.5:3b`. Report its results separately.

```sh
make test
make serve
```

First startup downloads dependencies, MiniLM weights and HydraDB, then indexes the corpus. Keep the generated database and token in `.hydradb` private.

## Reproduce the comparison

The [pinned Telco-DPR snapshot](https://huggingface.co/datasets/thainasaraiva/Telco-DPR/tree/487c88f90b769efc189caf6ae50886e38eef9f7e) contains 984 passages, including 283 tables. Four blank test answers count for retrieval, leaving 519 eligible answer labels ([manifest](data/manifest.json)).

`make verify` checks frozen file hashes, replays all 523 retrieval questions and 245 answer questions offline, then runs the Proof tests. It cannot verify provider billing or elapsed time.

To reproduce the complete V1 statistics from the sibling checkout or the V1 archive extracted alongside V2:

```sh
.venv/bin/python full_stats.py ../spectra/results/answers.jsonl
```

The [repository root](../README.md#run-the-submission-from-the-repository-root) runs the full V2 submission with `make eval`. The following development targets apply only when running commands **inside spectra-v2/**. Hosted calls may incur charges.

- `make eval` runs all 523 retrieval questions and 980 reader requests across 245 questions in `rerun-245/`.
- `make full` runs all 523 questions for both stages with 2,092 reader requests in `rerun-523/`.
- To resume an interrupted sample run: `SPECTRA_RESULTS=rerun-245 .venv/bin/python evaluate.py --limit 245 --resume`.

Evidence replays, from the release root:

```sh
python3 ambiguity/score_step3.py ambiguity/step3/graph.jsonl ambiguity/step3/flat.jsonl
shasum -a 256 -c evidence/freeze.sha256
python3 evidence/transfer.py predict transfer-replay.jsonl
cmp transfer-replay.jsonl evidence/predictions.jsonl
python3 evidence/38811/extract.py --cache /tmp/spectra-38811-reproduce --output /tmp/spectra-38811-results
python3 evidence/38901/extract.py | diff -u evidence/38901/changes.json -
```

From `spectra-v2/`, `.venv/bin/python ../openntn-audit/audit_openntn.py <path-to-openntn-clone>` reruns the OpenNTN audit. See each report for prerequisites ([38.811](../evidence/38811/REPORT.md), [38.901](../evidence/38901/REPORT.md)).

## Rebuild the evidence

- `make offline` builds the portable demo after setup.
- `make audit` regenerates the offline pathway report from the frozen rankings.
- `make live-audit` repeats the 19 winning queries and the full retrieval-only cell ablation with the local HydraDB index. It needs no hosted reader and writes traces under rerun-audit.
- V2 costs use estimated Gemini 3.5 Flash-Lite prices of $0.30 per million input tokens and $2.50 per million output tokens. V1 costs (Gemini 3.1 Flash-Lite) are the per-row USD estimates recorded in the V1 trace ([V1 report](docs/results.md)). Measurements exclude initial indexing, query pre-embedding and API retry waits. Timing varies by hardware and service load.
