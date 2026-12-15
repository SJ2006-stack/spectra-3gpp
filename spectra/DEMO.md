# Three-minute demo

1. Open the investigation workspace. Explain that a satellite RAN engineer needs a defensible link-budget assumption. The initial example is read directly from the corpus.
2. Run the example live. Open TR 38.811, table 7.3.5.1.1-1. Follow the 60 kHz row to Configuration type 2 and confirm 300 kHz. Change type 2 to type 1 and check for 120 kHz.
3. Open the comparison. Identify which sources were actually supplied to each reader. If a source is outside the first three, it contributes to Top 5 but cannot support the answer.
4. Open the benchmark. Explain that all four runs used identical document and reader budgets. Of 523 source lookups, vector found 281 in five, hybrid 368, structure 423 and graph 428. Graph recovered 12 misses and introduced 7 against structure. The paired 95% interval for that difference includes zero. It also moved some correct first results down. Use the separate answer sample only as a smoke test.
5. Close on a pilot with a satellite engineering team. Measure time to a correct source and wrong-release errors across 30 real review tasks. Do not claim production readiness.
