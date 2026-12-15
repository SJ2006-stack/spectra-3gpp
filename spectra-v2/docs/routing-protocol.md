# Offline routing protocol

Fixed before computing policy outcomes. Route the raw question to the V1 graph arm if it explicitly mentions the standalone word `table`, `annex`, `clause`, `section`, or `figure` (case-insensitive). Otherwise use V1 graph-off. The rule treats explicit structural references as a reason to traverse document relationships. No thresholds or terms will be selected using test outcomes.

Use the full V1 paired test set. Compare routed answers with always graph and always graph-off on accuracy and verified accuracy for nonblank gold labels. Report projected mean and p95 warm latency, retrieval latency, and hosted cost using the selected arm's recorded measurements. Use both arms' recorded answers for paired correctness transitions. This is an offline replay of historical arm outcomes, with no new retrieval, inference, or measurement of router overhead.
