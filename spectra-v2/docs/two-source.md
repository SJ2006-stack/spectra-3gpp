# Does the training split require two sources?

**0 of 50 sampled questions had an independently necessary second source.** The mapped table supplied the relevant evidence for 41 questions. 9 were unclear because of a conflicting gold answer, a missing value, or an ambiguous extracted header. Even counting every unclear case as requiring two sources would leave this sample below the threshold of 15.

The sample was recorded before inspection, in the order returned by `random.Random(2026).sample(corpus.questions('train'), 50)`. The training population contains 1,218 questions. Each sampled question and its mapped passage were reviewed manually from the local corpus. A second source would count only if it independently supplied information required to answer the question and could be identified by a locator. Multiple rows or columns, a table caption and its cells, and an embedded note that names another table can all provide evidence from one source. “Single document” includes questions where the source displays enough information to describe all matching answers even when the gold chooses one. “Unclear” means the mapped source does not reliably support the reference or requested value. This review measures demonstrated evidence requirements for this sample and was limited to the local corpus.

| Draw | Question ID | Mapped source | Category | Evidence |
| ---: | --- | --- | --- | --- |
| 1 | `01d491f1-a861-4177-9b6a-57e38ae00166` | 3GPP TR 38.811, Table 6.6.6.2.1-1 | Single document | The caption supplies 99% and 20 GHz. The 80° row supplies 0.12 dB. |
| 2 | `6022d19b-edc3-47fa-bded-a623357ee772` | 3GPP TR 38.901, Table 7.7.2-4 | Single document | The tap 5 row lists 1.405 under normalized delay. |
| 3 | `eeb6109b-5780-4bdc-b7f8-6ff064e9db45` | 3GPP TR 36.777, Table F.1.2-4 | Single document | The high-load Case 5, alpha 0.8, P0 −86 percentage row gives −7.6% in the aerial mean column. |
| 4 | `211bcaaa-c78f-457f-9799-1d3f9ec7f3d5` | 3GPP TR 38.821, Table A.1-1 | Single document | The ephemeris field list identifies field 14 as the modulo-10 checksum. |
| 5 | `c5d58ce5-818c-4163-a3b7-ee9334f88145` | 3GPP TR 36.777, Table G-3 | Single document | The enhanced-PDCCH high-traffic column gives 99.12% in the reliability row. |
| 6 | `143da98a-af6f-4fc0-894f-9708fc3f520d` | 3GPP TR 36.777, Table C.2-1 | Unclear | The labeled −15.98 dB belongs to Case 5 Aerial UEs, Source 4. Case 4 shows All UEs rather than an Aerial UEs row. |
| 7 | `89993912-b0c3-42be-a142-444c3f8408a7` | 3GPP TR 38.821, Table 8.8-1 | Single document | The O&M transport row marks Architectures 2, 3 and 4 as full support. The gold picks one of them without a distinguishing condition. |
| 8 | `0b4a6ac6-d4c4-4708-bc32-e4fcc36ad111` | 3GPP TR 38.901, Table 7.5-4 | Single document | The 25-cluster column gives 1.282 in the scaling-factor row. |
| 9 | `57d7e398-d6fd-4486-aa8f-2460fd5484a7` | 3GPP TR 38.811, Table 7.3.8.1.2-1 | Single document | The payload rows enumerate mapping options 1, 2 and 3. |
| 10 | `83fd0208-07ad-4bc2-a2cd-f586d6f76533` | 3GPP TR 36.777, Table F.1.2-2 | Single document | Combination 5 gives −25.70% in the mean throughput-gain row, with the baseline alongside at 0.00%. |
| 11 | `69b631f0-6d21-4e7a-a8b5-bf0323a95a61` | 3GPP TR 36.777, Table E.6-5 | Unclear | The reference 75.13 is the RU value under Case 5. Case 1 has a dash in the RU row. |
| 12 | `ea40980c-1272-49a7-a57f-42e59f97e5d3` | 3GPP TR 38.811, Table A-1 | Single document | The UE distribution row specifies uniform dropping and 25 users per beam. |
| 13 | `76fbcc4d-4d31-4524-a862-4b049109c7bb` | 3GPP TR 38.901, Table 7.8-6 | Single document | The BS antenna configurations row lists all six groups of requested settings. |
| 14 | `03bfde08-9aa8-4a22-995a-48261936171e` | 3GPP TR 38.811, Table 7.3.4.1.2-1 | Single document | The radius column stays at 200 km as elevation changes across rows. |
| 15 | `c90015c6-91da-4827-ab97-b2b2508fa408` | 3GPP TR 38.811, Table 4.4-1 | Single document | The Handheld/IoT column specifies an omnidirectional, linearly polarized antenna. |
| 16 | `9ffe6a0c-548d-4746-9d7e-485c66ef498c` | 3GPP TR 36.777, Table D.3.2-5 | Single document | The embedded note already names the fast-fading model and open-loop power control. It says these assumptions were used as exceptions and omits the power-control symbols, so the question's “not considered” wording is misleading. |
| 17 | `8d2d4213-54ea-4302-ab59-8f997623ff57` | 3GPP TR 38.901, Table 7.6.3.4-1 | Single document | All four named parameters are labeled All-correlated in this table. |
| 18 | `ee459b00-df68-4d47-93a2-abce0d6ec7c5` | 3GPP TR 36.777, Table D.2.3-5 | Unclear | The 11.7% gold is under Case 5. Both Case 1 entries in the 50% throughput-gain row show 0.00%. |
| 19 | `f3be3478-39fb-41e8-ab4c-693011c815e0` | 3GPP TR 38.821, Table 6.1.3.2-1 | Single document | The target-elevation row explicitly lists GEO-Set 1 at 12.5°. |
| 20 | `a7d22355-562c-4f4f-b60b-754b1145e072` | 3GPP TR 38.811, Table 5.3.2.3-1 | Single document | The caption gives the high-speed-train opposition scenario and the 20 GHz column gives −7074 Hz. |
| 21 | `1ba418e3-3b78-417a-aba2-0e07f6fff37c` | 3GPP TR 38.821, Table 6.1.3.3-1 | Single document | SC25's RX G/T cell gives −31.6. |
| 22 | `c2e7b73d-961b-4a3f-86d0-b85928af3f90` | 3GPP TR 36.777, Table E.2-3 | Single document | The two Case 5 non-ideal directional mean values, 18.81 and 16.42 Mbps, are both here. The gold uses the 3.6 Mbps offered-traffic column without stating that condition. |
| 23 | `356d356e-1375-417f-ad1f-3e43c9a2e26f` | 3GPP TR 36.777, Table D.1.2-1 | Single document | Compare the 50% throughput-gain row within each offered-load group. Case 3 leads both groups. |
| 24 | `ecc4cde2-df2c-49b1-aab5-4743ddd29c17` | 3GPP TR 38.901, Table 7.4.3-1 | Single document | The Wood row directly identifies the material. The actual penetration-loss formula is absent in the local extract and is outside the question. |
| 25 | `445600fb-586c-460c-b447-c48e15dfc55c` | 3GPP TR 38.901, Table 7.5-10 | Single document | The table gives the named log parameter and both LOS parameter formulas. The gold records only the log definition. |
| 26 | `b196d4a9-2121-46f4-9cf7-2653c35f8f49` | 3GPP TR 38.821, Table 6.1.1.2-1 | Unclear | The SC10 row gives 125.3 at the 50th percentile. The gold 113.6 appears for SC1 and SC2 instead. |
| 27 | `30d60696-77ce-4eb1-8dbc-be0a89b5151a` | 3GPP TR 38.821, Table 7.2.1.1.1.1-1 | Single document | The FR1 paired, format 2, index 41 row gives 100 opportunities per second. |
| 28 | `14108a1e-d52a-45c1-9bfb-5947676783ac` | 3GPP TR 36.777, Table D.2.1-4 | Unclear | 17.6% is the RU value for one Case 1 column. The offered-traffic metric is in Mbps and its row is blank in the extract. |
| 29 | `fbbc6553-7cc6-47ee-880d-bce0beaf68ed` | 3GPP TR 38.821, Table 8.8-1 | Single document | The software-maintenance row marks only Architecture 5 as unsupported. |
| 30 | `268733a2-5669-4774-be95-c911ccbe87b5` | 3GPP TR 36.777, Table F.2-2 | Single document | The 50% throughput row gives 30.5 Mbps for the first Case 1 column and 22.48 Mbps for the other Case 1 column. The question omits the offered load. |
| 31 | `802619e6-9b86-4db3-ab38-e81940528a54` | 3GPP TR 38.901, Table 6.3-1 | Single document | Both organizations appear together in the Urban micro row for 20–30 and 30–60 GHz. The gold records just the first range. |
| 32 | `9af4418c-2984-4b49-b1f0-7f69dd2a68ad` | 3GPP TR 38.901, Table 6.3-1 | Unclear | Both organizations appear in the Indoor row at 20–30 GHz. They do not appear together in a 30–60 GHz cell in this table. |
| 33 | `130996d8-b050-4c92-b643-be421111d992` | 3GPP TR 36.777, Table D.3.1-4 | Single document | The 95th-percentile IoT row gives 13.28 and 14.83 dB in its two Case 3 columns. Both values are in this table and the gold selects the first. |
| 34 | `c2b45336-56e0-40d0-8b27-c976164a8dec` | 3GPP TR 36.777, Table F.3-4 | Single document | The table note explicitly states fast fading, open-loop power control, the 3D antenna model and peak gain, and the non-ideal tracking error. The referenced antenna model's detailed definition is outside the question. |
| 35 | `fcda3d39-636d-4207-9ca3-9a9aeddfffef` | 3GPP TR 38.811, Table 6.7.2-5a | Unclear | The 70° cluster-count cell shows 2, while the gold's 3 appears at 10–60° in this table. The question omits a band. |
| 36 | `90049caa-717d-4d63-b981-95e8e6a7c727` | 3GPP TR 38.811, Table 6.6.2-2 | Unclear | In the mapped urban table, the first LOS and NLOS columns are constant in both bands. Ka-band NLOS varies most only if the second NLOS series, apparently clutter loss, is compared. The extraction has lost the symbols distinguishing the series. |
| 37 | `d8f7d1e0-dac4-412f-8927-97cc56edce04` | 3GPP TR 36.777, Table D.1.2-1 | Single document | The embedded note names Tables A.1-1 and C.1-1 as the assumptions used, with fast fading as the exception. The question and gold ask for their identification, which the note supplies directly. |
| 38 | `675e3a95-cebd-448a-809c-a4c06707c44f` | 3GPP TR 36.777, Table B-1 | Unclear | The UMa-AV applicability-height cells and gold answer are blank in the local data. The note provides antenna height rather than the requested applicability range. |
| 39 | `b86301c9-6351-47c5-9648-96e8fb90b010` | 3GPP TR 38.821, Table 6.1.1.1-8 | Single document | The oscillator long-term drift row gives [0.5] ppm. |
| 40 | `9ff0e869-ee7a-4f09-b706-00f990c4810c` | 3GPP TR 38.811, Table 6.7.2-1aa | Single document | The AOA/AOD scaling row puts 1.289 under 20 clusters. |
| 41 | `9372866a-057b-4f50-a224-a99c73971b0d` | 3GPP TR 38.821, Table 7.2.3.3-2 | Single document | The 150 ms and 3495 Mbps row gives 500 Byte. |
| 42 | `31ae7d58-6f7f-42af-a33c-00e470950450` | 3GPP TR 38.821, Table 6.1.1.1-8 | Single document | The Ka-band max-Doppler row lists 20 ppm for C2/D2 at 1200 km. |
| 43 | `09b5f100-93db-4199-ac34-efde11a47306` | 3GPP TR 38.811, Table 8.4.2-1 | Single document | The duplexing comment explicitly prefers FDD and identifies HAPS and LEO as candidates for TDD. |
| 44 | `38ed324a-7f46-40c3-aeec-d90337c212b3` | 3GPP TR 36.777, Table F.3-3 | Single document | The RU row has 21.26% and 58.63% for non-ideal LOS at two offered loads. The gold selects the first without specifying a load. |
| 45 | `1fba2bf4-069e-4d48-a090-685435145090` | 3GPP TR 38.821, Table 6.1.1.3-1 | Single document | Study Case 15 at roughly 50% RU gives 0.6 Mbit/s at the median. The same table gives 0.31 and 0.9 at the other percentiles. |
| 46 | `35f7ad23-0e67-486f-9d26-8ce4fd30b314` | 3GPP TR 38.901, Table 7.6.8-1 | Single document | The Brick row gives conductivity coefficient c = 0.038 and d = 0 for 1–10 GHz. |
| 47 | `48ce0b48-e3c8-4477-b78d-15a130fbb008` | 3GPP TR 36.777, Table D.2.2-4 | Single document | Two Case 3 columns at 18.5% RU give 0.00% and −36.21%. Both are in the mapped table. The question omits the additional distinction. |
| 48 | `4bcc08e3-559b-4d12-afd8-cc14af65f233` | 3GPP TR 38.821, Table 6.1.2-4 | Single document | The Ka-band column's subcarrier spacing row lists 60 and 120 kHz. |
| 49 | `46874f3f-832a-42ab-9532-6ddb02c2e574` | 3GPP TR 38.901, Table 7.2-4 | Single document | The InF-HH column places the BS antenna above clutter. |
| 50 | `50193fdc-ab03-41c2-bff1-324e53830fdb` | 3GPP TR 36.777, Table A.2.1-1 | Single document | The UE height row lists 0, 50, 100 and 300 m AGL. |
