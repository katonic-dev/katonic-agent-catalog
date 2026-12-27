### Warranty Claim Assessment

Warranty claims WCL-9101 to WCL-9105 on the shipped units SN-40-25061 to SN-40-25092; WCL-9199 is not held. The arrival `warranty-claim-received` adds one from WCL-9170 upward. `get_warranty_assessment` gives the whole case in one call; `get_wc_rules` gives WC-1 to WC-5 and `list_shipped_units` the units. The non-conformance reports linked are those of the Quality Non-Conformance Review above.

| Rule | What is worked out |
|---|---|
| WC-1 | Two years of warranty from the day the unit shipped, to and including the same day two years later; a failure on that last day is in warranty. |
| WC-2 | The claim made within 30 days of the failure; exactly 30 days is in time. |
| WC-3 | The unit's commissioning recorded; without it, whether it was installed to the manual cannot be told. |
| WC-4 | A non-conformance report on a component lot the unit was built from is linked to the claim. |
| WC-5 | The proposal, the first that holds: out of warranty; claim made late; cannot tell; in warranty with a non-conformance on the build; in warranty, nothing else to look at. |

Table heading `Draft warranty assessment. For the warranty administrator. Not a decision on the claim.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `in warranty`, `out of warranty`, `in time`, `late`, `recorded`, `cannot tell`, `linked`, `none`. Proposals, the first that applies: `for the warranty administrator, out of warranty`; `for the warranty administrator, claim made late`; `for the warranty administrator, cannot tell: commissioning not recorded`; `for the warranty administrator, in warranty, with a non-conformance on the build`; `for the warranty administrator, in warranty, nothing else to look at`. Saved with `save_warranty_assessment` (draft); `list_warranty_assessments` lists the drafts; `get_warranty_claim` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| WCL-9101 | a claim made exactly 30 days after the failure, in warranty | 4 rows. Every row in time or in warranty or none or recorded | for the warranty administrator, in warranty, nothing else to look at |
| WCL-9102 | a failure the day after the warranty ends | 4 rows. warranty (WC-1) out of warranty: SN-65-24112 shipped 25 Nov 2024 to CUS-5102 Port Ilvane Process Plants; the warranty runs to 25 Nov 2026; the failure on 26 Nov 2026 is out of warranty.; non-conformances (WC-4) linked: Non-conformance reports on the unit's component lots: NCR-8104 on ITM-2211 CP-65 pump housing, lot LOT-24760, raised 25 Nov 2026, open. | for the warranty administrator, out of warranty |
| WCL-9103 | a claim made 36 days after the failure | 4 rows. claim (WC-2) late: Failed 20 Oct 2026, claimed 25 Nov 2026: 36 days after, more than 30 days. | for the warranty administrator, claim made late |
| WCL-9104 | a failure on the warranty's last day, with a non-conformance on the build | 4 rows. non-conformances (WC-4) linked: Non-conformance reports on the unit's component lots: NCR-8112 on ITM-2201 CP-40 pump housing, lot LOT-24110, raised 29 Jul 2026, closed. | for the warranty administrator, in warranty, with a non-conformance on the build |
| WCL-9105 | a unit with no commissioning recorded | 4 rows. commissioning (WC-3) cannot tell: No commissioning is recorded for SN-40-25092, so whether it was installed to the manual cannot be told.; non-conformances (WC-4) linked: Non-conformance reports on the unit's component lots: NCR-8111 on ITM-2201 CP-40 pump housing, lot LOT-24502, raised 18 Oct 2026, closed. | for the warranty administrator, cannot tell: commissioning not recorded |
| WCL-9199 | not held | `get_warranty_assessment` answers 404: "No warranty claim with id WCL-9199. The QMS holds no warranty claim with that id. Nothing else was looked up and nothing was saved." | nothing saved |

The warranty administrator accepts or rejects a claim, resting on a saved assessment, with `decide_warranty_claim` (change), which no agent holds. "Rules for changes in the QMS" gives the cases.
