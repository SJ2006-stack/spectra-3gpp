# SPECTRA · One minute for judges

[Open the interactive audit](https://sj2006-stack.github.io/spectra-3gpp/impact.html) · [Watch the narrated walkthrough](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4)

**0–15 seconds.** At 10°, the older S-band table gives 0.98 and the corrected table gives 0.69. Click the baseline. Where did 0.68 come from? Open the Ka-band comparison. For a larger difference try [50° ASD–ZSD](https://sj2006-stack.github.io/spectra-3gpp/impact.html#ASD-ZSD-50).

**15–30 seconds.** Choose “Matches neither”. The 52 baseline values that matched neither S-band edition all matched Ka-band at the audit precision. Open the ns-3 audit table to export the 52 rows. The upstream developers proposed a fix. Independent static checks across 1,260 values fell from 330 discrepancies to zero. Simulation output was outside scope.

**30–50 seconds.** Open [the 19 recorded retrieval paths](https://sj2006-stack.github.io/spectra-3gpp/impact.html#retrieval). On Telco-DPR the graph helped retrieve 19 more mapped passages in three excerpts with zero losses against the structured control. Adding direct cell access to the control reduced the gain to four net hits. The V2 pipeline beat vector RAG by 15.8 points on exact answers and statistically tied the structured control. See [the complete results](results.md#v2-full-run).

**50–60 seconds.** Open the [pilot](https://sj2006-stack.github.io/spectra-3gpp/pilot.html). Could one simulation team compare 30 checks against their current process, including review time, false approvals and missed discrepancies?
