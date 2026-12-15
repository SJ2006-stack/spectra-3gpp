# SPECTRA in 60 seconds

Open **Audit CSV** and select **Load sample rows**. Compare the proposed bandwidth with the highlighted cell, fill in the missing configuration and export the audit. CSV files stay in the browser. The checker covers eight cells in 3GPP TR 38.811 Release 15, Table 7.3.5.1.1-1. It labels evidence as live or recorded. Other releases and unsupported inputs remain unresolved.

Present from the offline build, which replays recorded evidence and runs no live inference. Extract the ZIP, keep `pilot.html` beside `SPECTRA.html`, and use a fresh browser profile so the first assumption opens at **120 kHz · Conflict**. Start on **Review** with the source row and column headers visible. 

| Time | On screen | Say |
| --- | --- | --- |
| 0:00–0:09 | **Review**. Point to **120 kHz**, **60 kHz SCS**, and **Configuration type 2**. | “A satellite modem engineer entered 120 kilohertz for configuration type two. The number is in the right row.” |
| 0:09–0:20 | Trace the recorded graph path to the 60 kHz row. Move the pointer from type 1 to type 2 in the source quote. Enter **300** and click **Approve**. | “In 3GPP TR 38.811, 120 belongs to type one. Type two says 300. I can verify the cell and sign off on the corrected input.” |
| 0:20–0:31 | Open **Proof**, case **01 · Graph win**. Point to matched control rank **5**, graph rank **1**, and the **Site-specific** source row. | “In this recorded test, graph ranking moved the random-coupling table from fifth to first. The reader had three slots. It could now cite ‘site-specific.’” |
| 0:31–0:46 | Expand **Full retrieval test** to show **395 → 414**. Open **Benchmark** for the answer snapshot. | “Across all 523 questions, top-three source hits rose from 395 to 414, with zero losses. In the answer snapshot, 245 completed, 241 labeled, graph scored 88 exact to the control’s 87, a tie, and both scored 79 with the mapped citation.” |
| 0:46–1:00 | Return to SPECTRA and click **Pilot**. Point to **$1,500 proposed pilot**, then the comparison scope. | “We’d sell a two-week, $1,500 pilot to a modem validation lead. Two engineers compare 30 checks against their PDF workflow. We’d renew only if review is at least 25 percent faster and meets the quality gates.” |

The quality gates require all paired checks to resolve, no increase in first-pass errors, and zero wrong releases in assisted reviews. The pilot and targets are proposed. For judge follow-up, the checkpoint exact counts are **87/241** for Graph-off and **88/241** for graph. Both scored **79/241** when the exact answer also had to cite the mapped passage. [Answer checkpoint](checkpoint-profile.json) · [Full retrieval results](../frozen/retrieval.json) · [Pilot design](market.md)
