# Small training sensitivity run

Run all 20 ablation settings for the first eight labeled training questions in hash order. Cache identical prompts within each question. The reader is Gemini 3.1 Flash-Lite, the same reader used in V1. V2's reader remains dedicated to its ongoing official run. Temperature zero, seed 42, output cap 85 tokens, same instructions within each excerpt count. No more than 80 distinct prompts. Report every setting including ties. This is a smoke test of the implementation and cannot establish significance. No model selection on official labels.
