# Sell a review before a simulator upgrade

A validation lead brings one public reference configuration and the two report editions under review. A radio engineering manager signs off on the budget. Start with teams working on satellite channel models that overlap the [covered tables](release-test/README.md). Disqualify requests outside the covered editions until a source review confirms coverage.

[NVIDIA changed Sionna's default model](https://github.com/NVlabs/sionna/releases/tag/v2.1.0) and [retains the earlier edition](https://nvlabs.github.io/sionna/phy/api/channel/wireless/3gpp.html) for reproducibility. Neither edition is in this demonstration. [3GPP Scout](https://3gppscout.com/benchmark/) says 92 of 100 TeleTables questions used a later edition in the same release. This does not mean 92 errors. Neither organization is a customer.

## What would justify paying?

The corrections are public. The service maps the team's parameters to the correct row, column and edition, records unresolved conditions and hands a reviewer a repeatable audit trail. The [sample CSV](../spectra-v2/web/public/sample-audit.csv) lists public changes only. Our [OpenNTN audit](../openntn-audit/REPORT.md) matched 12,374 cells. It demonstrates a reproducibility check without claiming a simulator defect.

Ask for a [20-minute scoping call](../spectra-v2/web/public/scope.txt) and identify a near-term review, a public example and a decision maker. Offer up to 30 checks over two weeks for $1,500. Compare time and errors against manual review using the [study plan](../spectra-v2/docs/market.md). A 25% time saving without additional errors is a proposed acceptance test.

At five minutes saved per check and $100 per hour, 30 checks save only $250. The pilot needs additional value from avoiding rework or producing sign-off evidence. Ask what the last rerun cost. If the buyer has no such need, decline the pilot. A hypothetical $750 monthly follow-on plus pilot would require 105 checks per month over year one at those assumptions. No savings, budget or repeat volume have been verified.

## Draft for a validation lead

Are you changing 3GPP editions before your next simulation review? We traced 77 changed values in one satellite channel table across two editions of TR 38.811. Could we spend 20 minutes tracing one public input you use and comparing it with your current review process? No proprietary files needed.

Record requests, refusals and paid commitments separately in the [interview log](../spectra-v2/docs/interviews.md). No outreach has been sent.
