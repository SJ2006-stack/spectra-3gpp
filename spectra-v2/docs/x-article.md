# One 3GPP release, two scale factors. Which one belongs in your simulation?

At 5° in the CDL-A model, the ZOA scale factor is **0.0352** in 3GPP TR 38.901 v19.0.0. In v19.1.0 it is **0.2397**. Both editions belong to Release 19. A citation that says “Release 19, Table 7.7.5.1-1” leaves you with two possible values.

That is the problem we built SPECTRA to investigate. The prototype uses SelfGraph and HydraDB to follow references from clauses to tables and cells. It displays the document version, table, row, and column for review. If a deciding condition is missing, the review workflow can surface the conflicting cells and leave the input unresolved. The engineer can then check the original table before signing off.

The recorded demo takes about 30 seconds. Keep 5° and 0.0352, select v19.0.0, and watch the check pass. Then switch to v19.1.0 and watch the same input fail. Open the correction and try 0.2397. [Try the edition demo](https://sj2006-stack.github.io/spectra-3gpp/#edition)

## Where the graph helped

We ran V2 retrieval on all 523 questions in the official Telco-DPR test split. Each arm could send three excerpts to its reader. Vector retrieval put the mapped reference in the top three for 234 questions. Hybrid retrieval did so for 313. Adding table and row matching brought the graph-free control to 395. HydraDB paths brought the total to 414, preserving all 395 hits and adding 19. That is a 3.63 percentage point gain against the matched control, with a grouped bootstrap 95% interval of +2.09 to +5.37 points.

How much did following links contribute? With cell access and direct lookups preserved, disabling neighbor scoring left 410 hits. Restoring it added five and lost one. That small difference is inconclusive. With three excerpts, the full system also matched the original control’s four-excerpt hit count while packing 26.2% fewer source bytes in a replay.

We measured answers in a separate V1 run with different rankings. On the 519 labeled questions, the archived Gemini 3.1 Flash-Lite run produced 185 exact answers with Graph, 181 with Graph-off, and 108 with Vector. The Graph versus Graph-off interval was −0.20 to +1.88 percentage points. Median recorded retrieval took 168 ms with Graph and 15 ms with Graph-off. Estimated reader inference cost was roughly $0.00033 per question for each. These are estimates from the trace. The test passages also appear in the training split, so the benchmark measures performance within the corpus. [Demo and recorded evidence](https://sj2006-stack.github.io/spectra-3gpp/#edition)

## Where a version-aware index was enough

In a separate edition diagnostic, HydraDB and a version-aware flat index both resolved all 250 edition-specific requests and flagged all 80 conflicts, with zero false alarms across 45 controls. Remove edition metadata and 160 changed-value lookups become unresolved. Those tests used templates drawn from a small set of corrected tables. They show what the version metadata does in this setting.

Detecting underspecified questions was harder. On an external human-designed dataset, our frozen selector flagged 5 of 300 ambiguous questions and 2 of 474 clear controls. It missed the predeclared threshold. For simulation validation, I would start with explicit editions and source-cell evidence and measure how much review time that saves.

We also tried this outside the benchmark. We reconstructed the Urban NLOS correlation matrix from [pinned ns-3 source](https://github.com/nsnam/ns-3-dev-git/blob/49012d33cb62eb546bcd5eecbf0746dbd3ef187c/src/spectrum/model/three-gpp-channel-model.cc#L330). Across 77 S-band coordinates changed by [CR0008](https://www.3gpp.org/ftp/TSG_RAN/TSG_RAN/TSGR_89e/Docs/RP-201957.zip), it matched 23 newer and two older values. The ns-3 developers had [already proposed a fix](https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096). We independently checked the proposed revision against four tables and all 1,260 comparable values matched. We did not measure simulation impact.

If you maintain a channel-model implementation, validate NTN scenarios, or review simulator upgrades, try the edition switch. Would that evidence be enough for you to sign off on the parameter? I’d like to hear which source detail you would still need, or see one public table or change request that would make a better test. [Open the recorded demo](https://sj2006-stack.github.io/spectra-3gpp/#edition)

[Watch the 60-second demo](https://sj2006-stack.github.io/spectra-3gpp/walkthrough.mp4) · [Inspect all 523 answers side by side](https://sj2006-stack.github.io/spectra-3gpp/explorer.html)
