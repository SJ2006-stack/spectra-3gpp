# From a standards correction to a simulator check

[Inspect CR0008](https://sj2006-stack.github.io/spectra-3gpp/impact.html) or open ns3.html from the offline bundle. Choose **Matches neither** to export the coordinates that an edition check alone cannot explain.

The [verified changes](../../evidence/38811/changes.csv) identify 77 correlations in TR 38.811 Table 6.7.2-4a. We join by table, elevation and unordered variable pair because correlation matrices are symmetric. We check both ns-3 revisions against v15.4.0 and compare the baseline against v15.3.0 at the [audit precision](../../evidence/ns3-official/REPORT.md).

Of those 77 baseline values, 23 match v15.4.0, two match v15.3.0 and 52 match neither. All 52 match the corresponding Ka-band value in Table 6.7.2-4b. At 10°, DS–ZSD was 0.98 in the older S-band table and 0.69 in the newer one. The baseline used 0.68, the Ka-band value. The proposed upstream revision matches all 77 corrected S-band values. This is a subset of the 1,260 comparable source checks. The audit cannot establish developer intent, the effect on simulation output or a unique advantage over a relational join. The upstream developers authored [!3096](https://gitlab.com/nsnam/ns-3-dev/-/merge_requests/3096).

## Rebuild the recorded tools

Run from spectra-v2 with the project Python environment active, NumPy and olefile installed. Supply the official 38811-f40.zip and three-gpp-channel-model.cc from proposed revision 77814d152171c4f9d36f1cbccb696c38ae2061df. The generator checks their hashes.

```sh
python review_yield.py >docs/review-yield.json
for tool in review compare breakdown cost report; do python "build_${tool}_ui.py" || exit 1; done
python build_ns3_ui.py /path/to/38811-f40.zip /path/to/three-gpp-channel-model.cc
(cd web && npm ci && npm run build)
python build_impact_ui.py
python offline.py
python static_bundle.py
```

The two runs cover the same 523 questions with four retrieval methods each. The 4,184 responses include abstentions. Only 519 questions have answer labels. Reader versions differ, so disagreement measures review priority and cannot isolate a retrieval effect. See the [review study](review-yield.md) for limitations. Cost projections exclude indexing, hosting and reviewer labor.
