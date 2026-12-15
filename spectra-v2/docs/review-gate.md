# Review Desk approval gate

The Review Desk disables approval for **2 of 3 curated proposals** as presented on first load. One conflicts with the recorded source value and one omits the configuration type needed to select a source value. The remaining proposal is eligible for approval, which still requires a reviewer action.

| Sample | Scenario | Proposed | Recorded evidence | Initial approval |
| --- | --- | --- | --- | --- |
| A01 | 60 kHz SCS, configuration type 2 | 120 kHz | 300 kHz | Disabled due to conflict |
| A02 | 30 kHz SCS, configuration type 1 | 60 kHz | 60 kHz | Enabled |
| A03 | 60 kHz SCS, configuration unspecified | 120 kHz | 120 kHz for type 1, 300 kHz for type 2 | Disabled because the configuration type is missing |

The source is 3GPP TR 38.811, Table 7.3.5.1.1-1. The [review loader](../review_desk.py) checks the recorded graph paths, coordinates, values, and table hash against the bundled source. The [Review UI](../web/src/Review.tsx) compares each proposal with that evidence in the browser and enables Approve only when the comparison returns a match. A reviewer can correct A01 to 300 kHz. A03 stays ambiguous when the numeric proposal changes, because the review item still lacks a configuration type. Both proposals can be flagged.

The approval gate uses recorded local evidence ahead of any model reader call. The Review Desk has no reader step in this flow. These three synthetic assumptions illustrate the approval behaviors. Benchmark results come from a separate evaluation, and performance in real review workflows would require a field study.

From the project directory, run `python review_audit.py` to derive the counts from the review loader. Run `python -m pytest -q test_review.py test_review_audit.py` with Node.js available to verify the recorded paths and check that the audit agrees with the comparison function and Approve button predicate extracted from the UI source.
