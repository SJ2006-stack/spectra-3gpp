# Ambiguity pilot protocol

Before labeling, draw 30 training questions and 30 test questions independently with Python random.Random(38115).sample(sorted(eligible IDs),30) per split. Eligible means a nonblank reference answer and a reference passage with a table. Show only question and reference passage with its original headers and notes. Blind both model raters to the gold answer, system results and one another's labels. This is a retrospective pilot with two instances of the same model, not independent human validation. Prior work has used the test set.

Classify as clear when the selectors identify one answer or a defined list, including equivalent repeated values. Mark ambiguous only when two or more distinct values satisfy all stated conditions and a missing selector would decide between them. Record competing values and the missing condition. Mark unclear for corrupt evidence, unanswerable, unsupported, or uncertain cases. Measure raw agreement and Cohen's kappa on all three labels. Use only unanimous clear and ambiguous examples for a descriptive breakdown of how often each saved reader arm answered or abstained. An abstention does not establish detection of ambiguity. A mismatch with the single benchmark reference does not establish a wrong engineering value. Do not tune on test cases.

## Pilot results

Two separate GPT-6.2 Sol agents used the same instructions with no shared conversation. Both saw the same reference passages. Their errors can be correlated. The sample assesses ambiguity given the intended passage. It cannot measure ambiguity introduced by retrieving the wrong passage.

| Split | Agreement | Cohen's κ | Both clear | Both ambiguous | Both unclear | Disagreement |
|---|---:|---:|---:|---:|---:|---:|
| Train | 28/30 | 0.8404 | 21 | 6 | 1 | 2 |
| Test | 29/30 | 0.8936 | 24 | 4 | 1 | 1 |

For example, the moving-beam LEO question leaves out the satellite payload. A transparent payload yields C2 and a regenerative payload yields D2. The other three disputed selectors were resource utilization, correlation-distance quantity and propagation state. Four examples are too few to estimate the frequency in production.

| V1 reader | Answers on 4 ambiguous cases | Exact matches among those answers | Abstentions on 24 clear cases |
|---|---:|---:|---:|
| Vector | 2 | 0 | 10 |
| Hybrid | 3 | 0 | 8 |
| Structure | 4 | 0 | 4 |
| Graph | 4 | 0 | 4 |

The saved reader did not produce an explicit ambiguity flag. The auditor below implements that behavior for a different, narrowly scoped table. We have no evidence it resolves the four cases above.

Run `.venv/bin/python ambiguity.py` with the sibling V1 archive to reproduce [all counts](ambiguity.json) using the saved [A training](amb-a-train.json), [B training](amb-b-train.json), [A test](amb-a-test.json) and [B test](amb-b-test.json) labels.

## Auditor stress test

Run `.venv/bin/python batch_stress.py` with Node 22.6 or later. Import the [32 synthetic rows](synthetic-input.csv) into Audit CSV and compare with the [exported report](synthetic-audit.csv). Each of eight source cells generates four checks. The TypeScript auditor matched the flat source table on eight correct inputs and detected all eight swapped columns. It listed both candidates for all eight missing configurations and left all eight unsupported releases unresolved. These are deterministic regression tests. A flat table lookup has the same data and can perform the same checks.
