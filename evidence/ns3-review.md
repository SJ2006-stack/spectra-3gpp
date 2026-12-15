# Does the simulator use the corrected S-band inputs?

We reviewed [one pinned ns-3 implementation](https://github.com/nsnam/ns-3-dev-git/blob/49012d33cb62eb546bcd5eecbf0746dbd3ef187c/src/spectrum/model/three-gpp-channel-model.cc#L330-L351). It documents the parameter order and stores a triangular factor per elevation angle. At [the assignment](https://github.com/nsnam/ns-3-dev-git/blob/49012d33cb62eb546bcd5eecbf0746dbd3ef187c/src/spectrum/model/three-gpp-channel-model.cc#L2244-L2259), the implementation selects this factor by elevation without an explicit band key.

We reconstructed the correlation matrix as L times its transpose. We selected only the [77 S-band coordinates changed by CR0008](38811/changes.csv) in TR 38.811 Table 6.7.2-4a. With an absolute tolerance of 0.005001, 23 matched v15.4.0 and two matched v15.3.0. The values therefore cannot be explained by simply retaining the older table.

This is a static source check on a selected set of changed cells. We did not run the simulator, quantify downstream effects or confirm the intended band coverage with maintainers. The discrepancy warrants review. No simulator defect or customer impact is established.

Run `python3 evidence/check_ns3.py` from the distribution root. It reads a local copy if present or downloads the pinned source and verifies SHA-256 before parsing. Pass the source path as an argument for a network-free check.
