# SPECTRA V1 · 3GPP evidence workbench

A radio engineer checking a simulation assumption can ask for a value, open its source table and inspect the clause, release and retrieval path. The starting example is an explicit source lookup. Run a live query to invoke the reader. Compare runs the same question four times and shows what each retrieval strategy gave the model.

[Full V1 results](V1-results.md) · [Raw reader outputs](results/answers.jsonl)

For saved-score verification use Python 3.12 and uv. The following steps do not require a Gemini key or a running database.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
make verify
```

For a new live run, extract a separate copy first. The live evaluator writes into the results directory.

## Run locally

Install Docker with its daemon running, uv, Node.js 22+, npm, curl and OpenSSL. Use Python 3.12 via uv. For the recorded reader, set GEMINI_KEY_FILE to the absolute path of a private file containing your Gemini API key alone. Keep this file outside the checkout. Without it, start Ollama first and setup will install Qwen 2.5 3B. Local runs use a different reader and must be reported separately.

```sh
make setup
make test
make serve
```

Open http://127.0.0.1:8787 and inspect /api/reference for the JSON API. The first run needs network access for packages, the HydraDB 0.5.0 container and pinned MiniLM files. The database listens only on loopback and stores its generated token and data in .hydradb. Keep the project in place while its Docker container exists. Hosted mode sends questions and up to three public excerpts to Google. Never send confidential documents through this demo.

## Evidence

[Telco-DPR](https://huggingface.co/datasets/thainasaraiva/Telco-DPR/tree/487c88f90b769efc189caf6ae50886e38eef9f7e) supplies the frozen small corpus, queries and official train and test mappings. See data/manifest.json for checksums. The 984 passages include 283 tables. The 1,218 training queries and 523 test queries have disjoint IDs but share documents. Four test answers are blank. Their source IDs still count for retrieval.

The parser builds typed facts from titles, clause paths, captions, references, terms and simple numeric grids. SelfGraph insert.text ingests the original content and these deterministic facts into HydraDB. The database stores 5,763 typed relations. Only three simple tables support graph traversal down to a numeric cell. The other tables have passage-level retrieval. Scoped traversal can connect a seed to a referenced table outside the original results. If a seed survives without a graph path, the interface labels it accordingly. A cited passage is evidence to inspect, not a guarantee of correctness.

## Reproduce

- Run `make eval` to rebuild or reuse the index, retrieve for 523 questions and generate 2,092 answers across all 523 test IDs ordered by SHA-256 of spectra-v1/ plus ID. This overwrites results. All 523 queries count toward retrieval. The 519 nonblank labels count toward answer accuracy.
- Run `make verify` to rescore those traces offline after setup. It checks paired coverage, prompts, evidence hashes and citation positions. It cannot independently verify wall time or provider billing.
- Run `make full` for 2,092 model calls across all 523 questions. This is equivalent to make eval. Replay that run with `.venv/bin/python evaluate.py --replay --limit 523`.
- JSONL files contain per-call measurements. JSON summaries include paired wins, losses and bootstrap intervals. Configuration snapshots identify model and source hashes. Results vary with provider updates, hardware and quantization.

Dense retrieval uses the maximum MiniLM chunk similarity per passage. Hybrid adds BM25 with reciprocal rank fusion. Structure adds table and row matching. Graph starts with the same structure ranking and fuses live HydraDB paths. All arms use the same corpus, three excerpts capped at 1,100 UTF-8 bytes each with rows prioritized by question terms, prompt, decoder settings, citation parsing and optional unambiguous visible-cell verification. Raw reader accuracy is recorded separately. Gold answers and passage IDs enter scoring only.

Recall@5 measures whether the mapped passage was among five retrieved candidates. Only the first three reach the model. Answer accuracy requires a cited, non-abstaining answer matching the normalized gold text. Normalization handles case, Unicode, whitespace and trailing periods. Verified accuracy additionally requires the mapped passage as citation. Mean and p95 latency include warm retrieval and generation, excluding initial indexing, query embedding precomputation and retry backoff. Hosted cost estimates use [Google standard pricing](https://ai.google.dev/gemini-api/docs/pricing) of $0.25 per million text input tokens and $1.50 per million output tokens including thinking. Free quotas can reduce invoices. Local API cost excludes hardware and electricity.

## First customer

Pilot with a satellite connectivity team's RAN validation lead. Have two engineers independently check 30 existing link-budget assumptions against their usual PDF workflow, then compare time to a correct citation and count wrong-release answers. Offer a paid team pilot only if the workflow saves time without increasing mistakes. A broader product needs licensed coverage of additional releases, robust merged-cell parsing and human review before engineering sign-off.

An interrupted answer run can be continued with `.venv/bin/python evaluate.py --limit 523 --resume` under the same model configuration. Four hosted requests can run concurrently. No other provider is substituted on rate limits.
