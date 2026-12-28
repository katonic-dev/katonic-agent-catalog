### Supplier Non-Conformance Notice Draft

Non-conformance reports caused by supplier material NCR-7821 to NCR-7824, from the reports added for Repeat Non-Conformance Pattern List; NCR-7899 is not held, and a report with no supplier recorded, such as NCR-8101, answers 404 here. The supplier lot and goods receipt of each report and the costs NCC-7901 to NCC-7905 are added; NCR-7822 has no cost and NCR-7823 no supplier lot, on purpose. The arrival `supplier-non-conformance-raised` adds one from NCR-7870 upward, from three templates in turn, ready for a notice. The third, such as NCR-7872, was measured with GAU-305 on a day after its calibration fell due: the notice lists the measurement and says so, while `get_non_conformance_review` of the same report holds that it cannot be told. `get_supplier_notice` gives the whole case in one call; `get_supplier_notice_rules` gives SN-1 to SN-5 and `list_non_conformance_costs` lists the costs.

| Rule | What is worked out |
|---|---|
| SN-1 | The notice goes to the supplier the report records; a supplier not held cannot be told. |
| SN-2 | The supplier lot, the goods receipt, the quantity affected and each measurement outside its specification; a lot or receipt not recorded is missing. |
| SN-3 | Each cost recorded with its total; none recorded is missing. |
| SN-4 | Contain the stock within 2 working days and answer within 10 working days of the company date. |
| SN-5 | The proposal: evidence missing before the notice; otherwise cannot tell; otherwise notice ready to send. |

Table heading `Draft supplier non-conformance notice. For the supplier quality engineer. Nothing sent.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `listed`, `missing`, `cannot tell`. Proposals, the first that applies: `for the supplier quality engineer, evidence missing before the notice`; `for the supplier quality engineer, cannot tell: records missing`; `for the supplier quality engineer, notice ready to send`. Saved with `save_supplier_notice` (draft); `list_supplier_notices` lists the drafts; `get_supplier_non_conformance` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| NCR-7821 | a report with every piece of evidence and two costs | 5 rows. Every row listed | for the supplier quality engineer, notice ready to send |
| NCR-7822 | a report with no cost recorded | 5 rows. cost (SN-3) missing: No cost is recorded against the report. | for the supplier quality engineer, evidence missing before the notice |
| NCR-7823 | a supplier lot not recorded | 5 rows. lot (SN-2) missing: The supplier lot the material came in on is not recorded; 1 affected of a lot of 20. | for the supplier quality engineer, evidence missing before the notice |
| NCR-7824 | another supplier, with sorting and return freight | 5 rows. Every row listed | for the supplier quality engineer, notice ready to send |
| NCR-7899 | not held | `get_supplier_notice` answers 404: "No non-conformance report caused by supplier material with id NCR-7899. The QMS holds no non-conformance report caused by supplier material with that id. Nothing else was looked up and nothing was saved." | nothing saved |

The supplier quality engineer sends a saved notice, and so opens the corrective action request, with `send_supplier_notice` (change), which no agent holds. "Rules for changes in the QMS" gives the cases.
