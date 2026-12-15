# SPECTRA · One minute for judges

[Open Version check](https://sj2006-stack.github.io/spectra-3gpp/#edition) · [Audit before and after](../../evidence/ns3-official/REPORT.md#independent-check-of-an-existing-upstream-fix) · [Benchmark results](results.md) · [Inspect individual V1 questions](https://sj2006-stack.github.io/spectra-3gpp/explorer.html)

**0–15 seconds.** Leave the spread at 5° and the scale factor at 0.0352. Choose v19.0.0 and switch to v19.1.0.

“Same release, same table, same row. Now the input fails. The new edition says 0.2397. A validation engineer needs to know exactly which edition a simulator used.”

**15–30 seconds.** Show the independent static audit of the satellite channel model.

“We compared four 3GPP tables with ns-3 source. We found 330 cell differences. The maintainers had already proposed a fix, so we checked that revision too. All 1,260 comparable values matched. We checked source data only.”

**30–48 seconds.** Open the retrieval and answer results. Keep the strong control visible.

“On 523 telecom questions, SelfGraph and HydraDB put the reference in the first three excerpts 19 more times than our structured control, with zero losses. Adding cell access to that control closed most of the gap. Answers beat vector search and tied the stronger control.”

**48–60 seconds.** Open the [pilot](https://sj2006-stack.github.io/spectra-3gpp/pilot.html).

“We’d start with a modem validation lead preparing a simulator upgrade. The proposed two-week review checks 30 inputs against the team's manual workflow. We’ll measure time through sign-off and wrong approvals.”

The public demo replays recorded evidence. The audit used separate scripts, and proposed pricing has no customer commitments.
