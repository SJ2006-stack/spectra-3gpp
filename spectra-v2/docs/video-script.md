# SPECTRA video scripts

Use the recorded local demo or the unpacked offline build. Stage the V1 report, Review with an untouched sample, Proof case 01, the V2 checkpoint, and Pilot. Read the numbers from the staged evidence. [V1 report](results.md) · [V2 retrieval](../frozen/retrieval.json) · [V2 checkpoint](checkpoint-profile.json)

## 60 seconds

| Time | Show | Say |
|---|---|---|
| 0:00–0:11 | V1 answer table and matched confidence interval | “In our complete archived V1 run, graph scored 185 exact answers against 181 for the matched control, across 519 labels. That difference is uncertain.” |
| 0:11–0:25 | V2 Review. Point at both source columns, enter 300, click **Approve**. | “Here’s what a wrong column looks like. A satellite engineer entered 120 kilohertz. Same row, wrong configuration. The recorded source gives 300 for type two. I can verify it and approve the correction.” |
| 0:25–0:39 | Proof case 01 and the full retrieval panel | “Here the recorded source moved from fifth to first. Across all 523 Telco-DPR questions, V2 brought 19 more reference passages into the reader’s three slots and lost none.” |
| 0:39–0:49 | V2 checkpoint | “The separate answer checkpoint has 245 questions and 241 labels. Under our exact scoring, graph had 88 exact answers to the control’s 87, and both verified 79. We call that a tie.” |
| 0:49–1:00 | Pilot and proposed price | “We’d charge a satellite modem validation lead $1,500 to test 30 checks against their PDF workflow. We’d measure time through review, including corrections.” |

## Three minutes

**0:00–0:25 · V1 report.** “A wrong value can enter a satellite simulation even when the engineer found the correct table. We tested the answer pipeline on all 523 Telco-DPR questions in V1 with Gemini 3.1 Flash-Lite. Of the 519 labeled questions, graph answered 185 exactly, versus 108 for vector search and 181 for the matched control. The paired interval against that control includes zero.”

**0:25–0:58 · V2 Review.** “Here’s a simulated review using recorded source evidence. The engineer entered 120 kilohertz at 60 kilohertz spacing. That’s the value for configuration type one. I follow the release, table and row to type two, where the value is 300. I enter 300 and approve the sample. This third assumption leaves out configuration type. It shows both possible values and blocks approval, so I flag it.”

**0:58–1:40 · V2 Proof.** “For this recorded random-coupling question, the matched control put the source fifth. The reader gets three passages. Graph brought the source to first, and the recorded answer says ‘Site-specific.’ Here it is in the original row. Across all 523 retrieval questions, the structure-aware control found 395 references in the first three. Graph found 414, with 19 gains and zero losses at that cutoff. With only cell lookup disabled, the count was 400. Enabling cells recovered 15 and lost one.”

**1:40–2:20 · V2 checkpoint and Proof case 04.** “V2 used Gemini 3.5 Flash-Lite for its partial answer checkpoint. Of 245 questions, 241 had labels. Under SPECTRA’s free-form scoring, Graph got 88 exact answers and the matched control got 87. Both had 79 exact answers with the mapped citation. Graph took longer: mean retrieval was 2,158 milliseconds against 34 for the control. One answer apart is a tie, not a win. Here’s a recorded miss where every arm returned 99.95 from the 30-meter column. The reference is 99.62 from the 1.5-meter column. The graph path also picked a different cell. The miss stays in the score.”

**2:20–3:00 · Pilot.** “We propose a two-week, $1,500 pilot for a satellite modem validation lead. We’d compare 30 public checks across two engineers using their PDF workflow and SPECTRA with the same fallback tools. We’d measure time through reviewer acceptance, including corrections. Renewal requires at least 25 percent less time, no increase in first-pass errors, and zero wrong-release decisions in assisted reviews. This calculator shows how monthly check volume changes the break-even estimate. Its inputs are illustrative.”

[Source and scoring notes](scoring.md) · [Pilot measurement details](market.md)
