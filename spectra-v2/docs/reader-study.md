# Experimental table reader

Run `.venv/bin/python trial_reader.py` to reproduce [the training diagnostic](reader-study.json) without LLM calls. The first 850 training questions were available for developing these changes. The remaining 368 were reserved for this comparison, with 365 nonblank labels. Earlier SPECTRA development used training data, so this is an internal development check.

Both versions use the same structure-aware retrieval results and three 1,100-byte excerpts. Retrieval returned the reference passage 274 times. The normalized reference answer was a substring of the reference excerpt 194 times before and 199 times after, gaining six and losing one. This proxy can match an unrelated number in the same passage. It does not measure reader accuracy.

The diagnostic also simulates a reader returning no answer on every question. Existing checks found five values with four correct cited matches in both configurations. Of 23 additional suggestions from the new coordinate selector, only 11 came from the mapped passage and six were exact with that citation. The live experiment leaves abstentions unchanged and labels suggestions for human review. It only shows a suggestion for a unique visible cell after an empty response or UNKNOWN. Neither scoring nor citations use suggestions.

For an isolated live request after normal setup, run the following with HydraDB running and an available reader. The command uses the configured reader and can incur an API charge.

```sh
.venv/bin/python trial_ask.py 'For SCS of 60 kHz, what is the minimum supported coherence bandwidth in Configuration type 2?'
```

The CLI changes the packer only in its own process. No change applies to the main server, the archived results or the ongoing runs. The local Qwen timing trial stopped after two requests when database connections failed. No paired end-to-end estimate is available.

## Follow-up experiments

The source guard in trial_guard.py retained 18 of 41 suggestions on the development slice. On the final training slice it kept nine of 23 suggestions, including only two of the six correct cited matches. Four correct suggestions were lost. The guard remains disabled.

The column projection experiment lost three literal matches without gaining any on the first 847 labeled development examples. It remains disabled too.

Run `.venv/bin/python trial_failures.py` for a read-only snapshot of paired graph and structure-aware answers. Literal presence indicates a matching string in the reference excerpt. It cannot distinguish duplicated numbers or determine whether every necessary condition is visible.

## Resolver and excerpt controls

Run `.venv/bin/python trial_resolver.py` to compute bounds from saved traces. Raw citation indexes were not archived, so the replay considers all compatible indexes. The frozen graph result without the extra resolver is bounded between 80 and 88 exact answers out of 241, compared with 87 for structure-aware retrieval.

The opt-in `.venv/bin/python trial_paired.py --limit 8` command uses live retrieval and the configured reader on training questions only. It can incur Gemini charges. It keeps the same document IDs per arm, disables the extra graph resolver, and varies only the excerpt builder. Identical prompts reuse the answer within a pair. Raw citations are recorded in reader-study/paired.jsonl. The script refuses to overwrite an existing output file. No live A/B accuracy result is claimed.

## Visible-answer misses

On the first 231 labeled pairs of the 245-question checkpoint, 136 graph excerpts contained the reference string and 77 of those answers passed exact match. The remaining 59 comprised nine abstentions, 12 answers without the mapped citation, 16 numerical disagreements, 10 with matching numbers and different wording or units, and 12 other mismatches. Citation mismatch takes priority over numeric disagreement. A matching string may occur in an unrelated cell.

Run `.venv/bin/python visible_audit.py` and `.venv/bin/python visible_replay.py` locally with the original checkpoint in frozen. The [exploratory replay](visible-replay.json) applied the same conservative formatting and abstention rules to all four methods. No outputs changed. This replay cannot measure the new system prompt.

After setting up a reader, `.venv/bin/python visible_trial.py --limit 8` runs 16 reader requests using the same structure-aware top three excerpts per training question, alternating prompt order. Outputs include the original citation indexes, prompt hashes, and exact and verified scores before any postprocessing. This is a reader-only diagnostic. It writes reader-study/visible-prompt.jsonl once and will not overwrite it. Hosted requests can incur charges.


## Gemini prompt pilot

We compared the two prompts on eight sequential training questions with the same three structure-aware excerpts, temperature zero and seed 42. We alternated order. Each prompt got one exact, correctly cited answer and abstained three times. There were no paired gains or losses. The candidate consumed 10,135 input tokens against 8,903 for the original. This is a small feasibility check. We kept the original prompt.

[Prompt records](prompt-pilot.jsonl) · [Results](prompt-results.json). Run `.venv/bin/python visible_report.py --recorded` to check the stored prompts, context hashes and scores without an API call.
