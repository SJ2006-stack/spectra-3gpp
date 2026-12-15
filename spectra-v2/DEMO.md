# SPECTRA in 90 seconds

[Open the guided demo](https://spectra-live.shrianshjaiswal.me/) · [Backup](https://sj2006-stack.github.io/spectra-3gpp/?demo=guided) · [Video](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4)

The hosted examples replay saved evidence. You can change inputs and inspect the results without an account.

| Time | Click | Check |
|---|---|---|
| 0–15s | **Try the demo → v19.1.0** | Keep 0.0352. The corrected table gives 0.2397, so the verdict changes to **Mismatch**. |
| 15–40s | **Next · Trace the graph → With graph** | Table 7.5-4 moves from fourth to third. Gemini sees three excerpts and can now cite **1.178**. [Compare responses](https://sj2006-stack.github.io/spectra-3gpp/compare.html#01ef7bd8-aa2b-4aac-ab24-dcfb3da943ad). |
| 40–60s | **Next · See results** | The graph pipeline finds 414 sources versus 234 for vector search. It answers 185 questions exactly versus 103. Structured search gets 184, a statistical tie. |
| 60–90s | **Review inputs → Graph path** | On the first sample, 120 kHz belongs to configuration 1. Configuration 2 requires 300 kHz. Enter 300 and watch approval become available. The third sample lacks a configuration and stays unresolved. |

## Verify the run

From the **repository root**, run `make eval LIVE=0` to score the published V2 responses with no API key. [Fresh inference instructions](../README.md#run-the-submission-from-the-repository-root) · [Architecture](../ARCHITECTURE.md) · [Full V2 results](docs/results.md#v2-full-run)

## Optional checks

- [Audit CSV](https://spectra-live.shrianshjaiswal.me/#batch) → **Load sample rows**. The recorded checker covers eight cells in TR 38.811 Table 7.3.5.1.1-1. Files stay in the browser.
- [Investigate the simulator discrepancy](https://sj2006-stack.github.io/spectra-3gpp/impact.html#ASD-ZSD-50) · [One-minute audit walkthrough](docs/judge-walkthrough.md) · [Pilot scope](https://sj2006-stack.github.io/spectra-3gpp/pilot.html).
- [Offline viewer](SPECTRA-offline.zip) contains an earlier checkpoint. The [V1 explorer](https://sj2006-stack.github.io/spectra-3gpp/explorer.html) uses a different reader. Use the full V2 report for the submitted comparison.
