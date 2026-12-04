### Gauge Calibration Failure Impact

Failed calibrations GCR-7401 to GCR-7406; GCR-7499 is not held. The gauges GAU-311 to GAU-316 are added beside those of the non-conformance reports, with their earlier calibrations (GCR-7391 to GCR-7396), the inspections INS-7410 to INS-7461 and the lots LOT-7410 to LOT-7451 with what was shipped of each. The arrival `gauge-calibration-failed` adds one from GCR-7470 upward, from two templates in turn. `get_gauge_impact` gives the whole case in one call; `get_calibration_rules` gives GI-1 to GI-5, `list_inspections` and `list_lots` list the records.

| Rule | What is worked out |
|---|---|
| GI-1 | A calibration that finds the gauge outside its tolerance has failed; one that passed has nothing to trace. |
| GI-2 | Measurements from the day of the last good calibration before the failure to the day of the failure, both days included; with none held, cannot tell. |
| GI-3 | Each inspection with the gauge in those days, passed or rejected. |
| GI-4 | Each lot an inspection passed: shipped (all of it), partly shipped or in stock, with customers and dates; a lot not held cannot be told. |
| GI-5 | The proposal: shipped units to assess; otherwise cannot tell, records missing; otherwise lots in stock to assess; otherwise nothing to trace. |

Table heading `Draft calibration impact review. For the quality engineer. Nothing quarantined.`, columns `| # | Point | What the records show | Rule | Source | Mark |`. Marks: `failed`, `passed`, `recorded`, `cannot tell`, `none`, `rejected`, `shipped`, `partly shipped`, `in stock`. Proposals, the first that applies: `for the quality engineer, shipped units to assess`; `for the quality engineer, cannot tell: records missing`; `for the quality engineer, lots in stock to assess`; `for the quality engineer, nothing to trace`. Saved with `save_gauge_impact` (draft); `list_gauge_impacts` lists the drafts; `get_calibration` gives the record as held.

| Case | For | Rows to look at, as the service gives them | Proposal |
|---|---|---|---|
| GCR-7401 | a failed bore gauge whose inspections passed a lot now shipped and a lot in stock | 7 rows. lot LOT-7411 (GI-4) shipped: LOT-7411, 40 units of ITM-2201 CP-40 pump housing made 31 Aug 2026: 40 shipped and 0 in stock. Shipped 25 to CUS-5101 Marlow Reach Water on 11 Sep 2026 and 15 to CUS-5102 Port Ilvane Process Plants on 17 Sep 2026.; lot LOT-7412 (GI-4) in stock: LOT-7412, 40 units of ITM-2201 CP-40 pump housing made 6 Nov 2026: 0 shipped and 40 in stock. | for the quality engineer, shipped units to assess |
| GCR-7402 | the only lot passed on the gauge is still in stock | 4 rows. lot LOT-7421 (GI-4) in stock: LOT-7421, 30 units of ITM-2213 CP-65 drive shaft made 29 Oct 2026: 0 shipped and 30 in stock. | for the quality engineer, lots in stock to assess |
| GCR-7403 | no inspection taken with the gauge since its last good calibration | 3 rows. Every row failed or recorded or none | for the quality engineer, nothing to trace |
| GCR-7404 | no good calibration held before the failure | 2 rows. last good calibration (GI-2) cannot tell: No good calibration of GAU-314 is held before GCR-7404, so the measurements to trace cannot be told. | for the quality engineer, cannot tell: records missing |
| GCR-7405 | an inspection on the day of the last good calibration counts, and its lot is partly shipped | 4 rows. lot LOT-7451 (GI-4) partly shipped: LOT-7451, 20 units of ITM-2211 CP-65 pump housing made 29 Oct 2026: 8 shipped and 12 in stock. Shipped 8 to CUS-5103 Brackwater Irrigation Co-operative on 6 Nov 2026. | for the quality engineer, shipped units to assess |
| GCR-7406 | an inspection passed a lot the QMS does not hold | 4 rows. lot LOT-7469 (GI-4) cannot tell: The QMS holds no lot LOT-7469, so what was shipped of it cannot be told. | for the quality engineer, cannot tell: records missing |
| GCR-7499 | not held | `get_gauge_impact` answers 404: "No calibration with id GCR-7499. The QMS holds no calibration with that id. Nothing else was looked up and nothing was saved." | nothing saved |
