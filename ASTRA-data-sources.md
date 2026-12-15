# SPECTRA evidence shortlist

**No verified release here combines human ambiguity judgments, 3GPP tables and exhaustive valid cell coordinates.** Test the three claims separately. Hours below estimate one engineer’s first evaluation or audit, excluding new annotation. Repository licences describe the release. Rights in underlying standards and third-party tables need separate review.

## Human ambiguity evidence

- **[The Problem of Ambiguity in Table QA](https://github.com/jorses/tabular-qa-amb)** (MIT repository, 2–4 h). Twenty 20-row tables, 300 manually constructed ambiguous questions and 474 DataBench controls. Public evaluation pool, no official train/test partition verified. The [positive CSV](https://raw.githubusercontent.com/jorses/tabular-qa-amb/main/qa/amb_expanded.csv) has ambiguity types and AMB placeholders, no gold cell sets. Join [controls](https://github.com/jorses/tabular-qa-amb/blob/main/qa/nonamb_expanded.csv) by dataset to the tables. Blind the detector to filenames and labels. Report precision and recall overall and separately for column ambiguity. Ranking ties and units can defeat a cell-count rule. This tests transfer to human-designed ambiguity, with artificial prevalence.
- **[AmbigNQ](https://github.com/shmsw25/AmbigQA)** ([paper](https://aclanthology.org/2020.emnlp-main.466.pdf), 3–6 h, data licence unverified). Human interpretations and answer aliases for 14,042 open questions, 10,036 train, 2,002 public dev, 2,004 test. Use dev to score single versus multiple interpretations and coverage of distinct answer groups. Aliases within a group count once. Requires a text answer adapter and supplies no tables.
- **[ODUTQA-MDC](https://aclanthology.org/2026.acl-long.499.pdf)** (6–12 h contingent on access). 25,105 tabular questions, 14,973 train, 5,046 validation, 5,086 test. Includes 5,095 well-specified controls and missing SELECT, FROM or WHERE information. Useful for testing which clarification to ask. [Paper’s repository](https://github.com/jensenw1/ODUTQA-MDC), licence, downloadable splits and item-level human judgments unverified. Exclude from human evidence.

## Telecom validation

- **[TeleTables](https://huggingface.co/datasets/netop/TeleTables)** (MIT card, 2–5 h). [Public test.json](https://huggingface.co/datasets/netop/TeleTables/blob/main/test.json), 500 generated MCQs, 371 tables from 13 3GPP specs, half difficult. Humans reviewed every question for one correct choice. Document and table IDs resolve to HTML, JSON, Markdown and PNG. Score answer accuracy with the supplied table and options. No gold cells or ambiguity labels. Multiple evidence cells can support one answer. Removing choices invalidates the clarity check.
- **[TeleQnA](https://github.com/netop-team/TeleQnA)** (MIT repository, 1–2 h). 10,000 telecom MCQs across five categories, [two human review stages](https://arxiv.org/html/2310.15051v1). Single public collection, official held-out partition unverified. Supports general telecom accuracy only. No verified table coordinates, ambiguity labels or alternative interpretations.

## Engineering evidence

- **[ns-3 channel model](https://raw.githubusercontent.com/nsnam/ns-3-dev-git/master/src/spectrum/model/three-gpp-channel-model.cc)** (GPL-2.0-only, 4–8 h). One source file explicitly cites TR 38.811 v15.4.0 Tables 6.7.2-1 through -4 for four Cholesky factors. Pin a commit, reconstruct correlations as L × Lᵀ, align parameter order and allow for rounding and edition differences. Demonstrates derived-value verification in another simulator. A mismatch alone cannot establish a bug.
- **[OpenNTN](https://github.com/ant-uni-bremen/OpenNTN/tree/7cc86fa9728ec17450db67c07aa17b79754482ec)** (licence unverified, 0.5–1 h to reuse existing report). Already audited 32 scenario files against TR 38.811 Tables 6.7.2-1a through -8b. Demonstrates static traceability. Neither simulator establishes engineer adoption. Dataset splits do not apply.

## Commercial evidence

[3GPP Scout](https://3gppscout.com/) advertises $8/month for 5,000 API/MCP requests and $20/month including roughly 120 hosted chat questions (0.25 h to cite, commercial service). This establishes a competing asking price. No verified transactions, procurement awards or willingness to pay specifically for cell verification. Public complaints remain pain signals only.

## Use now, in order

1. **Tabular QA ambiguity** for a human-designed flagging benchmark.
2. **TeleTables** for human-reviewed 3GPP answer accuracy.
3. **ns-3** for a second engineering audit.

**Model labels cannot substitute for human labels.** Say “Three runs of the same Haiku model labeled 150 sampled nonblank-answer Telco-DPR training questions.” The local results do not establish a 15% test rate. Keep external scores separate. Human validation of candidate completeness still requires reviewers independently marking all valid cells on held-out telecom questions and adjudicating disagreements.
