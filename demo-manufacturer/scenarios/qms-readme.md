| qms | /qms | Quality management: specifications, gauges, rework instructions, non-conformance reports with their measurements, the plant procedures, and the other quality records the agents read | 0 |

Things to know

- One read gives each whole check, for example `get_non_conformance_review`; `get_non_conformance` (the MCP read) gives the report as held.
- A value exactly on a specification limit is within it; a value taken with a gauge due for calibration before the day of the measurement cannot be told either way.
- A warranty runs two years from shipping, to and including the same day two years later; a claim exactly 30 days after the failure is in time.
- The plant procedures PP-1 to PP-20 are searched by any word with `search_plant_procedures` and read one at a time with `get_procedure_section`; PP-7 and PP-8 give different times for reporting a near miss, on purpose.
- Arrival: `non-conformance-raised` (NCR-8170 onwards), from two rotating templates.
- Arrival: `warranty-claim-received` (WCL-9170 onwards), from two rotating templates.
- A failed calibration GCR-7401 to GCR-7406 is traced by `get_gauge_impact`: measurements from the day of the gauge's last good calibration to the day of the failure, both days included, and the lots they passed with what was shipped of each (GI-1 to GI-5).
- Arrival: `gauge-calibration-failed` (GCR-7470 onwards), from two rotating templates.
- An inspection lot ILT-7601 to ILT-7606 is checked by `get_inspection_readiness`: the plan at the lot's revision, each specification at the plan's revision, each gauge due for calibration on or after the day the lot is due, and the inspector authorised for the plan's highest class (IK-1 to IK-5).
- Arrival: `inspection-lot-created` (ILT-7670 onwards), from two rotating templates.
- A quality review area QRA-7801 to QRA-7804 is read by `get_pattern_list`: the non-conformance reports of the 90 days up to the company date at its work centres (the first day counts), grouped by specification, work centre and supplier, three, four and three reports making a pattern (RN-1 to RN-5).
- A part approval package PAP-7901 to PAP-7906 is checked by `get_part_approval_check`: the drawing at its current revision, then each element its submission level requires, every balloon inside its tolerance (a limit included) and every key characteristic with an index of at least 1.67 (PA-1 to PA-5).
- Arrival: `part-approval-submitted` (PAP-7970 onwards), from two rotating templates.
- A report caused by supplier material NCR-7821 to NCR-7824 is read by `get_supplier_notice`: the supplier, the supplier lot and goods receipt with the quantity affected, each measurement outside its specification, each cost with the total, and the request to contain within 2 and answer within 10 working days (SN-1 to SN-5).
- Arrival: `supplier-non-conformance-raised` (NCR-7870 onwards), from three rotating templates; the third, such as NCR-7872, was measured with a gauge out of calibration.
- Arrival: `supplier-response-received`: a supplier answers SCA-8503, then SCA-8509, then the other requests that wait, the highest number first; with none waiting, a request raised and answered on the company date arrives (SCA-8570 onwards).
- A first article report FAI-8001 to FAI-8006 is checked by `get_first_article_check`: the drawing revision it was measured to, then each ballooned characteristic in tolerance (a limit included), out of tolerance or not measured, each value counting only with a gauge in calibration on the day (FA-1 to FA-5).
- Arrival: `first-article-submitted` (FAI-8070 onwards), from two rotating templates.
- A warranty trend scope WFT-8801 to WFT-8803 is read by `get_warranty_trend_report`: the warranty claims of the six months up to the company date on one finished item, by failed component against the scope's threshold and by build lot against 2 per cent of the units built, each with the months in service; a claim with no failed component and a lot with no units built cannot be told (WT-1 to WT-5).
- A compliance scope MCG-9001 to MCG-9003 is read by `get_declaration_gaps`: for each finished item, the components of its released bill of materials whose substance declaration is missing, expired, failing or incomplete against the restricted substance list RSL-9001 to RSL-9005, the item taking its first gap (MC-1 to MC-5).
- Five operations of the QMS are changes, each made in the name of a member of staff: `record_containment`, `record_disposition`, `send_supplier_notice`, `record_effectiveness_check` and `decide_warranty_claim`. A disposition, a notice and a decision on a claim rest on a saved draft, named by its version.
- `get_qms_decision_rules` gives the rules a change by a named member of staff is held to: who may decide, that a decision is recorded once, and the conditions of each decision (DR-1, DR-2, DR-3, DR-4, DR-5, DR-6, DR-7, DR-15).
