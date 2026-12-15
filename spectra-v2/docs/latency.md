# Latency in the 245-question checkpoint

These are per-question means from the saved four-arm checkpoint. Each arm uses
the same 245 questions with complete records, including four without answer labels.
The reader was Gemini 3.5 Flash-Lite. [Saved answers](../frozen/answers.jsonl) ·
[Run configuration](../frozen/answers-config.json) ·
[Profile JSON](checkpoint-profile.json)

| Arm | Mean retrieval (ms) | Mean remaining (ms) |
| --- | ---: | ---: |
| `vector` | 3.28 | 2,600.97 |
| `hybrid` | 16.74 | 2,494.48 |
| `graph_off` | 34.48 | 2,614.53 |
| `graph` | 2,158.33 | 2,504.78 |

The retrieval timer starts after the request acquires the engine lock. It
covers ranking and, for `graph`, cell resolution and its visibility check.
Remaining time is the recorded request latency minus retrieval time for each
row. It includes context packing, the reader call, and answer and citation
processing up to the total-latency measurement. The timer does not isolate
reader latency or include time waiting for the engine lock. [Engine timing](../engine.py)

Compared with `graph_off`, `graph` spent about 2.12 seconds more per question
in retrieval and about 0.11 seconds less in the remaining measured work. These
means describe the saved checkpoint and provide no estimate of tail latency
or performance on a fresh run.

From the project root, reproduce the split with the local checkpoint and
corpus. The profiler reads saved data without calling the reader or database.

```sh
python checkpoint_profile.py
python -m pytest -q test_checkpoint_profile.py
```
