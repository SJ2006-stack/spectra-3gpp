# Protocol B: reference-dependent cells in TR 38.811 ("See Table 6.6.2-x")

Frozen 2026-12-15, before any item or gold exists. Later changes go only in a dated **Amendments** section at the end; nothing above it is edited.

## Question

When a table cell says "See Table X" instead of giving a value, can a system return the **actual value** from the referenced table, along with the evidence for it? In TR 38.811 this happens in the 6.7.2 channel-model tables, whose shadow-fading rows point to Tables 6.6.2-1 and 6.6.2-2. The cell is identified by scenario, LOS/NLOS, band and elevation.

## Source of truth

- **Documents:**
  - TR 38.811 v15.4.0, `38811-f40.zip` from the 3GPP archive (SHA-256 `fff99141ab5f93fcfbca8321de8c4eb48b98347d01c5be53baf5c782308f37b3`);
  - the Telco-DPR corpus passages for the same tables, used only to identify which cells carry the reference.
- **Gold:**
  - A reference cell is eligible only if the official v15.4.0 table prints the "See Table 6.6.2-x" text in that cell.
  - Its gold value is the cell of the referenced table that matches the source cell's scenario, LOS/NLOS state, band and elevation, read from the **official document**.
  - Every gold value is checked against the rendered page of the official document, with the page number recorded. Values that cannot be verified are excluded and counted.
  - If the referenced table has no single matching cell (for example, the band or condition is missing), the item's gold is `ambiguous`, with the candidate cells listed. Such items are kept.
- **No model-generated labels.**

## Items

| Type | Question template | Gold |
|---|---|---|
| `reference` | "In 3GPP TR 38.811 v15.4.0, what is the shadow fading standard deviation (σSF) in dB for the <scenario> <LOS/NLOS> scenario at <band> band and <elevation>° elevation?" | the value from Table 6.6.2-x, with its table and cell path |
| `control` | the same template, for a parameter whose value is printed directly in the 6.7.2 table (for example μlgDS) | that direct value |

- There is one control for each reference item, sampled with seed 20261215 from the same table and elevation.
- Items are shuffled with seed 20261215 and given opaque IDs.
- `items.jsonl` contains only `id` and `question`. `gold.jsonl` holds the rest.
- `freeze.sha256` covers the protocol, the builder, the items and the gold, and is written before any system sees the items.

## Arms (for the evaluation run)

| Arm | What it does |
|---|---|
| vector | |
| hybrid | |
| Graph-off | The same seeds and reranker, with graph traversal off |
| graph | The same, with reference edges traversed |
| non-graph resolver | **Stricter control:** a deterministic regex that follows the "See Table X" text and looks up the cell, with no graph |

Every arm uses the same reader, prompt and evidence budget.

## Metrics (fixed now)

- **Primary:** exact numeric match on `reference` items, comparing graph with Graph-off by exact McNemar and a 95% interval grouped by target table.
- **Secondary:**
  - accuracy on controls, which checks that no arm regresses;
  - the share of `reference` answers that just return the pointer text ("See Table…");
  - wrong-condition errors, where a value from the referenced table is returned for a different scenario or elevation;
  - graph against the non-graph resolver, reported **whatever the outcome**.

## Limitations

- The benchmark is custom, built from an official specification. It is not an official split.
- The references point to only two target tables, so results are clustered there and the interval is wide.
- The questions come from templates.

## Amendments

(none)

- **2026-12-15, withdrawn before any items were built.** The team's independent dependency study ([`../dependency/README.md`](../dependency/README.md)) already covers this question with 72 reference questions and a keyed-join control. To avoid duplicate test sets, this protocol was stopped. No items or gold were produced, and no system was run under it.
