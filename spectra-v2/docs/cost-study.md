# SPECTRA V1 cost, latency, and pilot break-even

The archived Graph arm added six top-three reference hits over Graph-off in 523 questions. Its estimated inference premium was $0.000247 across the run, and the median within-question increase was 149.30 ms for retrieval and 359.74 ms for total elapsed time. The exact-answer comparison against Graph-off remains inconclusive at the reported 95% interval. [Paired retrieval](graph-contribution.json) · [Answer analysis](results.md)

## Recorded V1 run

Each arm ran all 523 Telco-DPR test questions with Gemini 3.1 Flash-Lite and at most three excerpts per reader call. All 523 rows per arm contribute to timing and cost. Figures are computed from recorded fields, with USD summed from per-row inference estimates. [Archived trace](../../spectra/results/answers.jsonl) · [Configuration](../../spectra/results/answers-config.json)

| Arm | Estimated USD, 523 questions | Estimated USD/question | Retrieval p50 / p95 (ms) | Remainder p50 / p95 (ms) | Total p50 / p95 (ms) |
|---|---:|---:|---:|---:|---:|
| Vector | $0.16880975 | $0.0003227720 | 1.76 / 8.39 | 1,948.05 / 6,294.95 | 1,949.20 / 6,297.24 |
| Hybrid | $0.16873575 | $0.0003226305 | 11.31 / 41.33 | 2,108.87 / 8,315.80 | 2,135.96 / 8,331.77 |
| Graph-off | $0.17372525 | $0.0003321707 | 15.35 / 50.83 | 1,878.85 / 7,197.42 | 1,898.98 / 7,207.21 |
| Graph | $0.17397225 | $0.0003326429 | 168.03 / 829.67 | 1,955.95 / 6,189.72 | 2,251.97 / 7,409.06 |

P50 is the median and p95 is the nearest-rank percentile. The remainder is computed row by row as total time less retrieval and includes context packing, the reader call, and answer processing. V1 timing starts after the engine lock. The figures exclude initial indexing, query pre-embedding, retry waits, and lock acquisition. They describe one run under its recorded conditions. Inference estimates do not reflect provider invoices, database or compute costs, ingestion, engineering time, or human review. V2 has a different reader and timing profile. [Timing implementation](../../spectra/engine.py) · [V2 timing](latency.md)

## Proposed $1,500 pilot

The proposed two-week pilot covers up to 30 agreed public inputs. The target is 25% less review time with no added errors. These are buyer-side labor scenarios assuming 30 checks and zero extra onboarding or governance cost. The loaded rates and manual effort are hypothetical. [Pilot offer](../web/public/pilot.html)

| Loaded labor rate | Baseline time per check | Savings at 25% | Net after $1,500 fee | Break-even time saved | Break-even reduction |
|---:|---:|---:|---:|---:|---:|
| $100/hr | 30 min | $375 | −$1,125 | 15 hr / 30 min per check | 100% |
| $150/hr | 60 min | $1,125 | −$375 | 10 hr / 20 min per check | 33.33% |
| $200/hr | 60 min | $1,500 | $0 | 7.5 hr / 15 min per check | 25% |

Divide the pilot fee plus any extra buyer cost by the loaded hourly rate to get break-even hours. Multiply the observed time saved by that rate to estimate labor value. Fewer checks raise the required savings per check. At the 25% target, only the $200/hr scenario covers the fee from labor alone. Any value from avoided reruns or better traceability remains unpriced. The pilot has no measured buyer time savings or commitments. Compare manual and assisted review against the same agreed scope and adjudicated source cells, including unresolved cases, false confirmations, and review overhead. [Pilot and buyer test](../../evidence/buyer-case.md)

## Reproduce offline

From the release root, using Python 3 with no dependencies, credentials, or API calls:

```sh
python3 spectra-v2/cost_study.py | diff -u spectra-v2/docs/cost-study.json -
```

The [saved output](cost-study.json) includes the source checksum, token totals, and paired timing differences.
