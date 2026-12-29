# SPECTRA: audit 3GPP simulation inputs against published table cells

SPECTRA checks proposed wireless simulation inputs against 3GPP reports. A value can appear in the right table and still fail review when the edition, configuration column, or deciding condition is wrong. Each check returns a recorded source cell, a graph path, and a pass, fail, or unresolved decision. An engineer still inspects the original table before sign-off.

[Guided demo](https://spectra-live.shrianshjaiswal.me/) · [Architecture](ARCHITECTURE.md) · [Quickstart](#quickstart) · [V2 results](#v2-results)

**120 kHz is a real value in the right table. It still fails this review.** Configuration type 2 requires 300 kHz. SPECTRA shows the two columns side by side and withholds approval until the input matches.

SPECTRA uses SelfGraph to organize facts from telecom reports and HydraDB to follow references between sections, tables and cells.

## What it audits

| Input | Source of truth | Check |
|---|---|---|
| Proposed coherence-bandwidth rows for TR 38.811 Release 15, Table 7.3.5.1.1-1 | Recorded HydraDB paths in `spectra-v2/frozen/batch-paths.json`, rechecked against the bundled table hash, row, column and value | CSV audit: `supported`, `contradicted`, or `unresolved` |
| Three curated review proposals for the same table | Recorded paths in `spectra-v2/frozen/review-paths.json` | Review Desk: `match`, `conflict`, or `ambiguous`. Approval stays disabled unless the status is `match` |
| Edition-specific cell lookups for TR 38.811 and TR 38.901 | Official document extracts in `evidence/release-test/` | Deterministic lookup: `single`, `ambiguous`, `unresolved`, or `unsupported` |
| Simulator source values against published tables | Recorded ns-3 comparison in `evidence/ns3-official/` | Cell equality at published precision. This is a source audit, not a simulation run |
| Telco-DPR questions and recorded reader traces | Frozen V2 traces in `spectra-v2/results/` | Retrieval hit in the top three excerpts, strict exact match, and exact match with the cited source |

The CSV and Review Desk checks cover eight recorded cells: SCS 15, 30, 60 and 120 kHz, each with configuration type 1 and type 2. Other releases stay unresolved.

## How a check decides pass or fail

**CSV audit** (`spectra-v2/audit_csv.py`, same rules as the browser checker in `spectra-v2/web/src/batchLogic.ts`):

1. Load the eight recorded cells and reject the archive if a path, coordinate, value, release or table hash does not match the bundled source.
2. Accept only Release 15. Any other release is `unresolved`.
3. If configuration type 1 or 2 is missing and both columns exist for that SCS, the row is `unresolved` and both candidate values are listed.
4. If SCS or bandwidth is not a positive number, or no unique cell matches, the row is `unresolved`.
5. If the proposed bandwidth equals the unique verified cell, the row is `supported`. Otherwise it is `contradicted`.

**Review Desk** (`spectra-v2/review_desk.py`):

1. Recheck each recorded graph path against the source table. A damaged path raises an error and produces no approval.
2. `match` when the proposal equals the unique cell. `conflict` when a unique cell exists and the proposal differs. `ambiguous` when the configuration type is missing.
3. Approval is enabled only for `match`. A reviewer still has to record the decision.

**Edition lookup** (`evidence/release-test/lookup.py`): a pinned version with one remaining value is `single`. Distinct values for a release-only request are `ambiguous`. No remaining value is `unresolved`. An unsupported question form is `unsupported`.

**Answer eval** (`spectra-v2/full_stats.py`): a labeled question is exact when the reader status is `ok` and the normalized answer equals the gold string. It is verified when that exact answer also cites the gold source passage. Blank gold labels are excluded. Failures and abstentions count as incorrect.

## Example output

From a fresh environment, `make audit` scores the bundled sample with no API key and no Docker:

```
AUDIT: score the bundled coherence-bandwidth sample against recorded cells
{
  "sample_decisions": 3,
  "blocked_approvals": 2,
  "blocked_by_reason": {
    "conflict": 1,
    "missing_condition": 1
  },
  "decisions": [
    {
      "id": "A01",
      "status": "conflict",
      "approval_enabled": false
    },
    {
      "id": "A02",
      "status": "match",
      "approval_enabled": true
    },
    {
      "id": "A03",
      "status": "ambiguous",
      "approval_enabled": false
    }
  ]
}
3GPP TR 38.811 · Release 15 · Table 7.3.5.1.1-1
3 rows: 1 supported, 1 contradicted, 1 unresolved
A01: contradicted. The verified cell gives 300 kHz.
A02: supported. Bandwidth matches the verified cell.
A03: unresolved. Specify the configuration. Type 1 → 120 kHz · Type 2 → 300 kHz
```

The same command then scores the 32-row synthetic sheet in `spectra-v2/docs/synthetic-input.csv`: 8 supported, 8 contradicted, 16 unresolved. Those 32 rows are deterministic regression cases, not a field study.

`make eval LIVE=0` rescoring of the published V2 traces currently reports `methods.graph.exact` **185** and `methods.vector.exact` **103**. Those figures come from the archived run, not from a new model call.

## Quickstart

Requires Python 3.12 and Make. `uv` is used when present. Node.js 22 or later is required for `make test`. No Gemini key, HydraDB container, or paid API is required for the commands below.

```sh
git clone https://github.com/SJ2006-stack/spectra-3gpp.git
cd spectra-3gpp
make audit
make eval LIVE=0
make test
```

Install `uv` first if you want the documented installer path:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

If `uv` is absent, setup falls back to `python3.12 -m venv` and `pip`.

| Root command | Purpose | Keys |
|---|---|---|
| `make audit` | Score the bundled review sample and CSV sheets against recorded cells | None |
| `make eval LIVE=0` | Rescore 2,092 recorded V2 responses and the saved ns-3 source audit | None |
| `make test` | Run the repository unit tests | None. Node.js 22+ for the Review Desk UI agreement test |
| `make eval LIVE=1` | Fresh V2 inference after the archive score | `GEMINI_KEY_FILE` and Docker |

**Plain `make eval` chooses the mode from your environment.** It replays the archive when `GEMINI_KEY_FILE` is unset. Use `LIVE=0` to guarantee a free replay.

**Fresh inference costs money.** With Docker running and `GEMINI_KEY_FILE` set to a private key file outside the repository, `make eval LIVE=1` builds the HydraDB index and runs 523 questions across four methods using Gemini 3.5 Flash-Lite. It writes new traces to `spectra-v2/rerun-523/` and computes a separate live report. Allow quota for 2,092 reader requests plus retries. New model outputs and timings can vary. Run from a clean checkout to avoid overwriting an existing rerun. V1 and V2 share Docker ports and a container name, so use separate live environments.

`make setup && make verify` replays supplemental studies and frozen hashes, including the historical 245-question checkpoint. Setup also needs Node.js 22+ and npm.

## V2 results

SPECTRA answered **82 more questions correctly than vector RAG** and took **1.85 seconds longer** per question on average. It statistically tied the stronger structured search on answers.

All four methods used Gemini 3.5 Flash-Lite on the [official Telco-DPR test split](https://huggingface.co/datasets/thainasaraiva/Telco-DPR/tree/487c88f90b769efc189caf6ae50886e38eef9f7e). All 523 questions count for retrieval, cost and latency. Four lacked reference answers, leaving 519 for [exact match scoring](spectra-v2/docs/scoring.md). The source column requires both the exact answer and the correct citation.

| Method | Exact / 519 | Exact with source / 519 | Mean time | p95 | Estimated USD per question |
|---|---:|---:|---:|---:|---:|
| Vector RAG | 103 (19.85%) | 92 | 2.80 s | 5.86 s | 0.00038351 |
| Hybrid | 141 (27.17%) | 127 | 2.80 s | 5.87 s | 0.00038588 |
| Structured (graph-off) | 184 (35.45%) | 171 | 2.80 s | 5.97 s | 0.00039871 |
| **SPECTRA (graph)** | 185 (35.65%) | 172 | 4.65 s | 9.81 s | 0.00040395 |

Graph versus vector RAG yielded 96 wins and 14 losses (+15.80 percentage points, source-clustered 95% interval +11.53 to +20.15). Graph versus graph-off yielded 15 wins and 14 losses (+0.19 percentage points, source-clustered 95% interval -1.89 to +2.23).

[Full V2 report](spectra-v2/docs/results.md#v2-full-run) · [Recorded metrics](spectra-v2/results/metrics.json) · [Reader settings](spectra-v2/results/answers-config.json)

## Why follow a link?

[Try the 20-cluster question](https://sj2006-stack.github.io/spectra-3gpp/compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad). Radio waves can bounce off buildings and reach an antenna by many paths. Engineers group similar paths into *clusters*. For 20 clusters, what number should the simulator use to calculate the vertical angles at which signals leave and arrive?

1. **Search finds the explanation.** The paragraph points to Table 7.5-4. The structured search ranks the table fourth. Gemini gets only three excerpts, so it reports insufficient evidence.
2. **The graph follows the citation.** SelfGraph structures the source material. SPECTRA uses HydraDB to follow the [saved path](spectra-v2/frozen/replayed-wins.json) from the paragraph to Table 7.5-4 and the passage containing it. That moves the table into third place.
3. **The engineer can check the answer.** Gemini returns **1.178** and cites excerpt three. In the [recorded comparison](podium-review/neighbor_cases.json), the table ranked fourth both with direct cell access alone and with table references disabled.

## How often does that help?

The correct source appeared in the top three for **414/523** questions with SPECTRA, **395/523** with structured search and **234/523** with vector RAG. SPECTRA gained 19 hits over structured search and lost none. With [direct cell access retained](spectra-v2/docs/graph-contribution.md), the difference narrowed to four net hits (five wins, one loss, p = 0.219).

On those 19 gains, SPECTRA answered nine correctly and structured search answered one correctly. Losses elsewhere offset much of that improvement. The full comparison includes an extra visible-cell check in SPECTRA, so the gain over vector RAG measures the whole pipeline. [See the breakdown](podium-review/JUDGE-NOTES.md).

## What would an engineer do with this?

[**Wrong edition or wrong frequency band?**](https://sj2006-stack.github.io/spectra-3gpp/impact.html#ASD-ZSD-50) At 50° elevation, an older S-band table gives 0.70 and the correction gives 0.62. The ns-3 baseline gives **0.54**, exactly the Ka-band value. All 52 values matching neither S-band edition matched Ka-band at published precision.

Our [separate source-code audit](evidence/ns3-official/REPORT.md) compared four tables and 1,260 values. Discrepancies fell from 330 to zero in the [ns-3 developers’ proposed fix](https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096). We checked source values only. [Reproduce the comparison](spectra-v2/docs/analysis-tools.md).

**Proposed buyer** · A wireless validation lead comparing 30 checks against manual review. The [$1,500 two-week pilot](evidence/buyer-case.md) targets 25% less review time, no additional errors and zero wrong-edition approvals. These are targets, with no paid adoption claimed. [Pilot economics](spectra-v2/docs/cost-study.md)

## Run the submission from the repository root

The archive replay is the same `make eval LIVE=0` command in [Quickstart](#quickstart). Check `methods.graph.exact` for **185** and `methods.vector.exact` for **103**. The report recomputes averages from historical timings and estimated model costs. It also checks citations, retrieval comparisons and saved simulator audit counts.

| Root command | Purpose |
|---|---|
| `make audit` | Score bundled inputs against recorded cells |
| `make eval LIVE=0` | Force archive-only scoring even with a key set |
| `make eval LIVE=1` | Require a key and run fresh V2 inference after scoring the archive |
| `make eval VERSION=v1` | Use the earlier reader, with the same key selection rules |
| `make setup && make verify` | Replay supplemental studies and frozen hashes, including the historical 245-question checkpoint. Setup also needs Node.js 22+ and npm. |

[Rebuild the static source comparison from pinned inputs](spectra-v2/docs/analysis-tools.md) · [Review the full split and its caveats](spectra-v2/docs/results.md#v2-full-run)


<details>
<summary>More evidence, limitations and earlier versions</summary>

- [Technical implementation](spectra-v2/README.md) · [Training study](spectra-v2/docs/train-edge-plan.md) · [Graph path audit](spectra-v2/docs/graph-audit.md)
- [72 cross-table questions](evidence/dependency/README.md) · [375 edition checks](evidence/release-test/README.md) · [3GPP corrections](evidence/cr-verification.md)
- [Ambiguity study](ambiguity/step3/README.md) · [Failed transfer check](evidence/README.md) · [OpenNTN audit](openntn-audit/REPORT.md)
- [V1 archive](spectra/V1-results.md) uses a different reader. Compare methods within each version. The [offline viewer](spectra-v2/SPECTRA-offline.zip) includes an earlier 245-question V2 snapshot. Use the full V2 results above for scoring.
- [Technical article](spectra-v2/docs/x-article.md) · [One-minute audit tour](spectra-v2/docs/judge-walkthrough.md)

</details>
