# GTM public signals: 3GPP spec pain

**Public signals of pain — not evidence of willingness to pay.**

Collected 2026-12-15 from public pages only. Nothing was contacted or posted.

## Coverage limits (read first)
- Reddit and Stack Exchange are blocked for this crawler. No Reddit, Stack Exchange or X/Twitter posts could be searched or opened, so none are included. Searching X for 3GPP and LLM-hallucination content returned only generic hallucination posts.
- I found no public post where someone says "ChatGPT gave me a wrong 3GPP table value". The closest items are telecomHall threads where an AI tool gave a wrong 3GPP answer, plus academic papers (marked as papers).
- I found no public NTN-specific complaint such as "38.811 table X conflicts with 38.821". The NTN items are indirect: correction commits and a critique paper.
- Every URL below was fetched or appeared in search results. "Snippet only" means the page could not be fetched (403, 999 or 404) and the text comes from the search summary. The search tool returns summaries, not raw snippets, so treat snippet-only quotes as lower confidence.
- A quote ending in "..." is truncated. Dates are as shown on the page.

## Table

| # | Source | URL | Date | Handle | Quote (verbatim) | Pain category | Persona guess | Rel |
|---|---|---|---|---|---|---|---|---|
| 1 | telecomHall | https://www.telecomhall.net/t/5g-nr-rsrq-and-sinr-measurement-report-mapping/10811 | 2021-02-27 | Cesar_Nunes | "Where can I find 5G NR RSRQ and SINR Measurement Report Mapping?" | Finding the right table or value | RF/optimization engineer | 2 |
| 2 | telecomHall | https://www.telecomhall.net/t/rsrp-threshold-mapping-in-5g-nr-and-lte-what-the-rrc-message-actually-reports/36657 | 2026-05-28 | hicelltek | "If you apply the wrong offset, your handover analysis is off by 16 dB." | Wrong column or config (LTE vs NR mapping) | RAN/optimization engineer | 3 |
| 3 | telecomHall | https://www.telecomhall.net/t/standard-range-for-signal-strength-quality/8364 | 2023-04-21 | Alihadian93 | "As of 3GPP 38.215, 38.133, the range for L1-RSRP is from -44 to -140, for L1-SINR -23 to 40, and L1-RSRQ -3 to -19.5 ." | Cross-spec values (user compiling ranges from several TSs) | Engineer or student | 1 |
| 4 | telecomHall | https://www.telecomhall.net/t/what-is-the-difference-between-cdl-and-tdl-channel-model/14936 | 2021-10-15 | shanjaffry | "TR 38.901 gives details about he implementation, but I don't know what CDL and TDL models actually are?" | Simulation parameter setup (38.901) | Student or researcher | 2 |
| 5 | telecomHall | https://www.telecomhall.net/t/cdl-and-tdl-channel-models/11620 | 2021-03-28 | baghdady.youssefrawy | "What is CDL A B and C for NLOS? Those have different angles and which one is best for model for CDL." | Which profile and config to choose | Student or researcher | 2 |
| 6 | telecomHall | https://www.telecomhall.net/t/differences-between-3gpp-release-15-and-16/11560 | 2021-01-30 | Cesar_Nunes | "Does anyone have any document or chart on the differences between release 15 and 16?" | Wrong release or version, release deltas | Telecom engineer | 2 |
| 7 | telecomHall | https://www.telecomhall.net/t/train-a-self-developed-model-with-3gpp-ts-docs/30659 | 2024-09-09 | choleraparth91 | "You have to manual check docs" | Manual spec navigation, no summaries | Engineer or ML developer | 2 |
| 8 | telecomHall | https://www.telecomhall.net/t/train-a-self-developed-model-with-3gpp-ts-docs/30659 | 2024-08-30 | R_S | "there is always a delta in the next release" | Wrong release or version | Engineer or ML developer | 2 |
| 9 | telecomHall | https://www.telecomhall.net/t/what-is-difference-between-ts-and-tr-specs-in-3gpp/11287 | 2020-12-23 | techieambitious | "Do we need to refer TR as well, for day to day work? Is it only for high level?" | Spec navigation (TS vs TR) | Junior engineer | 1 |
| 10 | telecomHall | https://www.telecomhall.net/t/what-is-the-best-simulation-program-deals-with-non-terrestrial-networks-ntn/28940 | 2024-06-30 | Tele.Eng | "Dear All kindly , what is the best simulation program deals with Non-Terrestrial Networks (NTN)" | NTN simulation setup | Student or researcher | 1 |
| 11 | telecomHall | https://www.telecomhall.net/t/open-source-ai-that-speaks-3gpp-fluently/36503 | 2026-04-15 | TechRadar | "answered Zadoff-Chu. Wrong — NR PSS uses m-sequences." | AI wrong on 3GPP | Telecom engineer or tool builder | 3 |
| 12 | telecomHall | https://www.telecomhall.net/t/open-source-ai-that-speaks-3gpp-fluently/36503 | 2026-04-16 | rkumar | "Else if you blindly rely on then you r filling the garbage." | Distrust of AI answers, need for citations | Telecom engineer | 2 |
| 13 | telecomHall | https://www.telecomhall.net/t/day-5-when-ai-makes-things-up/37353 | 2026-11-28 | Mr.Brightside | "AI sometimes invents things: a standard that doesn't exist, a wrong number, a reference that was never published." | AI wrong on 3GPP | Telecom engineer, educator | 2 |
| 14 | telecomHall | https://www.telecomhall.net/t/a-noc-engineer-typed-this-into-an-ai/36536 | 2026-07-18 | Stanis | "And yes, LLMs hallucinate." | AI wrong on 3GPP | NOC or ops engineer | 1 |
| 15 | telecomHall | https://www.telecomhall.net/t/track-and-download-3gpp-specs/36667 | 2026-06-03 | ch_s | "I built a simple Chrome extension to make dealing with 3GPP specs less painful." | Spec version tracking and download | Engineer or tool builder | 2 |
| 16 | Hacker News | https://news.ycombinator.com/item?id=42607843 | 2025-01-06 | femto | "the amount of information that has to be understood and digested" | Spec volume and navigation | Developer or engineer | 1 |
| 17 | Hacker News | https://news.ycombinator.com/item?id=43027789 | 2025-02-12 | yaantc | "a readable introduction is the 38.300 spec" | Spec readability | Developer or engineer | 1 |
| 18 | GitHub (Sionna issue #814) | https://github.com/NVlabs/sionna/issues/814 | 2025-04-01 | Kostas-Konstantinou | "The formula in 3GPP TR 38.900 is 32.4 + 20_log10(d_3D) + 20_log10(f_c)" | Wrong spec version (38.900 v15 vs 38.901); closed as not a bug | Researcher, simulation | 3 |
| 19 | GitHub (Sionna PR #1155) | https://github.com/NVlabs/sionna/pull/1155 | 2026-05-01 | Vinu2111 | "was being sampled from a continuous uniform distribution" | Implementation differs from spec table (38.901 Table 7.4.1-1 needs a discrete uniform in 3 m steps) | Simulator developer | 2 |
| 20 | GitHub (Sionna discussion #1009) | https://github.com/NVlabs/sionna/discussions/1009 | 2025-09-18 | rbachu21 | "I did try to reproduce. Could not match the pathloss cdf closely. Maximum 5 dB difference observed." | Simulation parameter setup, reproducing 38.901 calibration | Researcher | 2 |
| 21 | GitHub (Sionna issue #555) | https://github.com/NVlabs/sionna/issues/555 | 2024-08-27 | majestichou | "However the unit test failed" | Test against 38.901 Table 7.7.1 values failed (reported error ~0.82 vs 0.01 tolerance) | Researcher | 1 |
| 22 | GitHub (OpenNTN PR #6, commit) | https://github.com/ant-uni-bremen/OpenNTN/pull/6 | 2026-06-16 (batch date) | llagona | "Urban NLOS Ka band: cluster ASA at 30, 40 and 50 degrees is 16.4, 17.86 and 19.74 degrees (TR 38.811, Table 6.7.2-4b)." | NTN parameters corrected cell by cell against TR 38.811 tables (the PR is a code fix; the page does not say the TR is wrong) | NTN channel-model researcher | 3 |
| 23 | LinkedIn article | https://www.linkedin.com/pulse/how-navigate-risks-standard-essential-patents-seps-tim-pohlmann | 2022-10-17 | Tim Pohlmann | "conducting claim charts is a manual, expensive and time-consuming exercise" | SEP claim charting | SEP analyst, licensing, IP counsel | 3 |
| 24 | arXiv paper (not a forum post) | https://arxiv.org/abs/2601.04202 | 2025-12-05 (v1), v2 2026-09-04 | Ezzakri et al. | "yet perform poorly on 3GPP specifications." | LLMs wrong on 3GPP tables (TeleTables benchmark) | Researcher | 2 |
| 25 | arXiv paper (not a forum post) | https://arxiv.org/abs/2611.03869 | 2026-11-02 | Chiu, Buck, Roy | "TR 38.811 substantially overestimates the K-factor at low elevations" | NTN model accuracy and reproducibility. Snippet and abstract only. The listed v3 was withdrawn on 2026-11-11, so treat with caution | NTN researcher | 2 |
| 26 | LinkedIn profile (snippet only) | https://www.linkedin.com/in/mehrnaz-afshang-5815ab49/ | unknown | Mehrnaz Afshang | No verbatim quote. The search summary paraphrased a post saying 3GPP TRs have merged table cells, equations as images and per-scenario conditions, and that LLM failures look plausible | AI wrong on 3GPP tables; hand-verified conversion | Ericsson researcher | 3 |
| 27 | Quora (snippet only, fetch 403) | https://www.quora.com/How-can-I-read-3GPP-specs-efficiently | unknown | unknown | "The detailed stage 3 specs are harder and the ASN.1 code in the back of some of them is almost unreadable." | Spec readability. Quote is from the search summary | Newcomer | 1 |

## Synthesis

**Personas that recur.**
1. RF/RAN optimization and ops engineers on telecomHall. Their pain is picking the right mapping or offset (rows 1-3) and release deltas (6, 8).
2. Students and link-level or system-level simulation researchers (rows 4, 5, 10, 18-22). Their pain is parameter setup, reproducing calibration, and spec-version mix-ups.
3. NTN channel-model researchers (rows 22, 25). They work table by table through TR 38.811 and have already been correcting transcription errors in code.
4. Tool builders and ML developers who want grounded 3GPP answers (rows 11, 12, 15, 24, 26). They name the same problem: plausible but wrong answers.
5. SEP and licensing analysts (row 23). The only evidence is one 2022 article, and I found no direct public complaint from the analysts themselves.

**Recurring pains.** Evidence for each is thin: a few dozen posts, mostly a handful of forum threads.
- Finding where a value lives (1, 6, 7).
- Wrong version or release, or a superseded spec (8, 18).
- Wrong column or configuration (2, 5).
- Simulation values that do not reproduce (19, 20, 21).
- LLMs that sound right but cite the wrong signal, number or standard (11, 13, 26).
- Manual, costly claim charting (23).

**Matches to SPECTRA** (traces a 3GPP answer to the exact table cell and flags a wrong column or missing configuration):
- Strongest: row 2, the LTE vs NR offset error, a wrong-column/config failure with a stated cost.
- Row 22, cell-level NTN table values.
- Row 18, a wrong-version trace.
- Row 11, a wrong AI answer that a cited cell would have prevented.
- Row 26, the plausible-but-wrong failure mode on merged table cells.
- Row 23, if the claim-chart use case is pursued. That is a different buyer and would need separate validation.

**Gaps.** No evidence of paid intent. No Reddit, X or Stack Exchange data was reachable. No direct NTN "conflicting values between TR 38.811 and TR 38.821" posts were found.

## Five outreach targets (public profiles or communities; no contact made)
1. **telecomHall Forum, AI and Tools categories** (https://www.telecomhall.net). The builders and commenters in the rows 11-15 threads (TechRadar, rkumar, ch_s, Mr.Brightside) are already discussing AI that cites specs and spec-tracking pain. Add value in-thread, not by cold pitching.
2. **ant-uni-bremen/OpenNTN maintainers and contributors (e.g. llagona)** (https://github.com/ant-uni-bremen/OpenNTN). They validate parameters against TR 38.811 tables and have corrected values by hand. They are good candidates for a design-partner conversation on cell-level verification.
3. **NVlabs/Sionna community** (issues #814 and #555, discussion #1009, PR #1155). Users hit version mix-ups (38.900 vs 38.901) and calibration mismatches. The discussions and issues are open to the public.
4. **Mehrnaz Afshang (Ericsson Research), LinkedIn** (https://www.linkedin.com/in/mehrnaz-afshang-5815ab49/). She has worked on hand-verified table extraction from 3GPP reports, which is directly adjacent to SPECTRA. Treat as a peer and benchmark source (snippet only, not opened).
5. **Tim Pohlmann (IPlytics) and the SEP claim-chart audience on LinkedIn** (https://www.linkedin.com/pulse/how-navigate-risks-standard-essential-patents-seps-tim-pohlmann). A public voice on charting cost, and a way to test the SEP use case. Unproven demand.
