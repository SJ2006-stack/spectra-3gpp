# Local HydraDB retrieval profile

Run from spectra-v2 with the local corpus graph already online and the existing
dense corpus index and query vector cache present.

    .venv/bin/python profile_graph.py > /tmp/spectra-graph-profile.json

The script runs eight fixed training questions and the two highest-latency
successful graph rows from the frozen retrieval recording. The saved rows only
select the slow cases and supply historical latency. The script loads query
vectors through a read-only SQLite connection and fails if it would need an
encoder. It issues the same graph reads as the retrieval arm with the current
adjacency wrapper.

Each case reports seed ranking, reranking, expansion, cell lookup, and fusion.
Cell lookup is included in expansion. A round trip here means one adapter
statement through result materialization. Per-kind latency includes both
database and client costs. The total of per-call timings can overlap during
parallel named-anchor and seed-edge reads. The per-case Bolt wall time counts
that overlap once. Pool startup and corpus readiness are outside the timer.

## Local results

The eight training examples took 271 ms to 3.14 s, with a median of 465 ms and
8 Cypher calls. Median Bolt wall time was 451 ms. Median seed ranking and
reranking took 8.5 ms and 7.5 ms respectively. Fusion took under 0.1 ms per case.

| Frozen case ID prefix | Recorded retrieval | Local retrieval | Bolt wall time | Cell lookup | Cypher calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| 853e0dcd | 75.46 s | 13.47 s | 13.41 s | 13.11 s | 20 |
| f0c550a5 | 52.77 s | 24.95 s | 24.87 s | 22.41 s | 19 |

These were single passes over deliberately selected examples. Use the slow
cases to identify expensive stages. Their historical and local times reflect
different runs and cannot quantify a speedup.

| Cypher read | Calls | Returned rows | p50 | p95 | Sum of call times |
| --- | ---: | ---: | ---: | ---: | ---: |
| Column edges | 63 | 5,594 | 115.40 ms | 1,755.21 ms | 24.29 s |
| Cell edges | 14 | 5,594 | 221.97 ms | 3,926.62 ms | 12.80 s |
| Incoming expansion edges | 10 | 2,135 | 147.98 ms | 2,433.20 ms | 3.85 s |
| Row edges | 10 | 771 | 28.27 ms | 2,889.16 ms | 3.39 s |
| Table ownership edges | 10 | 35 | 4.64 ms | 388.40 ms | 0.48 s |
| Seed edges | 10 | 300 | 30.43 ms | 86.03 ms | 0.41 s |
| Named anchors | 8 | 54 | 6.43 ms | 87.35 ms | 0.14 s |
| Typed named anchors | 3 | 3 | 3.08 ms | 5.00 ms | 0.01 s |

The 128 reads completed successfully. The column hop accounts for 63 calls
because the wrapper batches at most 96 cell IDs per read. Taken together, the
cell and column reads account for 37.08 of 45.35 summed call seconds. The
profile measures returning full rows to the client and cannot distinguish
server execution, transport, and result decoding within an individual call.

## Database changes to compare on train

- Combine the cell and column read by projecting stable column ID, label, and
  column index onto cell records at build time. A table-keyed cell projection
  with the owning passage and row coordinates would also eliminate repeated
  ownership and row hydration. Check complete source coordinates, path
  multiplicity, and final ranking against the current path.
- Apply safe filters in the database before expanding candidate cells. The
  current scorer discards header rows, column zero, and cells belonging to a
  different passage after hydration. Store those fields as scalar values that
  can be filtered before transferring rows. Keep the existing lexical label
  scoring in place unless database parity has been checked.
- Compare larger batches and compact typed edge projections on the training
  questions. Count rows and statement calls alongside wall time and timeout
  rate. The slow examples show that high per-statement time also needs
  attention, so measuring only round trips could hide a regression.
