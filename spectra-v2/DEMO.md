# SPECTRA judge walkthrough

[Watch the recorded edition check](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4) · [Inspect all four methods](https://sj2006-stack.github.io/spectra-3gpp/explorer.html)

The 523-question explorer uses the complete V1 run. The original proof viewer retains a dated V2 checkpoint. For later V2 progress, use the separate results file in the release.

Open **Audit CSV** and select **Load sample rows**. Compare the proposed bandwidth with the highlighted cell, fill in the missing configuration and export the audit. CSV files stay in the browser. The checker covers eight cells in 3GPP TR 38.811 Release 15, Table 7.3.5.1.1-1. It labels evidence as live or recorded. Other releases and unsupported inputs remain unresolved.

**Lead with the complete V1 answer run.** All four arms have saved answers for 523 test questions, with 519 labeled. Graph scored 185 exact and 173 verified, versus 181 and 170 with Graph-off. The paired intervals against Graph-off include zero. [Full report](docs/results.md) · [V1 benchmark report](../spectra/V1-results.md)

**Show the V2 product and evidence next.** Extract [SPECTRA-offline.zip](SPECTRA-offline.zip), keep `pilot.html` beside `SPECTRA.html`, and open the demo in a fresh browser profile. The local alternative is `make demo` and [Review](http://127.0.0.1:8788/#review). The Review and Proof examples use recorded HydraDB evidence. A new inference requires the live services and the Investigate tab described in the README.

| Time | Screen action | Point to make |
|---|---|---|
| 0:00–0:20 | Show the V1 answer table and paired interval in the report. | This is the complete four-arm archived answer run. Graph beats vector search, while the matched control comparison remains uncertain. |
| 0:20–0:55 | Open **Review**. Trace 60 kHz spacing across the two columns. Enter 300 for type 2 and click **Approve**. Select the third assumption and click **Flag**. | 120 kHz is valid for type 1. The release, row and column support 300 kHz for type 2. An unspecified configuration blocks approval. |
| 0:55–1:30 | Open **Proof** case 01. Show the source row, then expand **Full retrieval test**. | The recorded random-coupling source rose from rank five to rank one with three available reader slots. Across the full 523-question Telco-DPR retrieval test, Graph kept all 395 Graph-off top-three hits and added 19. |
| 1:30–2:10 | Open the [completed comparisons](docs/results.md). | Graph versus vector RAG yielded 96 wins and 14 losses (+15.80 percentage points, source-clustered 95% interval +11.53 to +20.15). Graph versus graph-off yielded 15 wins and 14 losses (+0.19 percentage points, source-clustered 95% interval -1.89 to +2.23). The earlier 245-question demo was captured before the run finished. |
| 2:10–2:30 | Open **Proof** case 04 and show the 30 m and 1.5 m columns. | All arms gave 99.95. The reference is 99.62 from the 1.5 m column. The graph path also points to a different cell, so the disagreement stays visible and counts as a miss. The gold-audit note questions this reference label ([audit](docs/gold-audit.md)). |
| 2:30–3:00 | Open **Pilot** and adjust monthly check volume. | The proposed buyer is a satellite modem validation lead. A $1,500 two-week pilot measures time through acceptance and rework on 30 paired checks. The calculator uses illustrative inputs. |

[Word-for-word 60-second and three-minute scripts](docs/video-script.md) · [V2 checkpoint](docs/checkpoint-profile.json) · [Review trial design](docs/market.md)
