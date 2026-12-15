# Ambiguity labelling rules (frozen 2026-12-15, before any model labels)

These are **model annotations** (Claude Haiku), not human labels. They are reported as such.

For each item you get a question, the benchmark gold answer, and the single source passage (caption + table) the benchmark maps it to. Decide using only that passage.

Labels:
- **SINGLE**: the question, read literally, picks out exactly one value/cell (or one coherent set of cells) in the passage.
- **AMBIGUOUS**: read literally, the question matches two or more *different* values in the passage because a deciding condition is unstated (e.g. which case, scenario, column, band, height, load, source, LOS/NLOS, release). Give the competing values.
- **GOLD_ISSUE**: the question is specific enough, but the gold does not match the value the passage gives for it (or is not in the passage at all and cannot be derived).
- **OTHER**: anything else (passage unreadable, question not answerable from passage, etc.).

Rules:
- Do not penalise formatting (units, "Tap 7" vs "7").
- A value that differs only by a condition the question DOES state is not ambiguity.
- If both AMBIGUOUS and GOLD_ISSUE apply, choose AMBIGUOUS.
- Judge the question, not whether the gold is one of the candidates.

Output one CSV row per item: `item,id,label,competing_values,reason` (reason ≤ 20 words; competing_values separated by ` || `, empty unless AMBIGUOUS).
