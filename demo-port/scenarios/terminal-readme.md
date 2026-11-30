## Table row

| terminal | /terminal | Vessel calls with their pre-arrival notices, documents, dangerous goods manifests and stowage plans and the berth rules BR-1 to BR-9; the berth and yard plans with the plan rules PL-1 to PL-5; containers with their events and holds; dangerous goods declarations with the invented class table and SG-1 to SG-9; contracts, closures, demurrage and detention disputes with DD-1 to DD-9 and the reply sent | 27 |

## Things to know

- Four reads give a whole case each: `get_vessel_call_readiness`, `get_berth_and_yard_plan` (by date: 2026-11-30, 30 Nov 2026 or PLAN-2026-11-30), `get_dangerous_goods_check` and `get_dispute_review`. Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`.
- Four saves are drafts (`save_vessel_call_readiness`, `save_berth_and_yard_plan_review`, `save_dangerous_goods_check`, `save_dispute_review`). The one change, `send_dispute_reply`, needs `sent_by` and a saved draft, and is refused with 409 otherwise.
- A plan is the snapshot built at 05:30 on its date; it assigns its own cranes, so the same call can carry different cranes in two plans. A dangerous goods pair takes a row of its own when it is short or exactly on the table's distance; a pair further apart is counted in a sentence.
- Distances are straight lines between positions in metres (east and north in a yard block, along and across on board), measured by the system to one decimal place; SG-4 measures against containers in the same block and in the yard now.
- A dispute read gives one reading per way the records can be read: each gate record where the two differ, and both ways on public holidays where the contract says nothing and a day would be taken out for a holiday alone.

## Where the built service differs from logistics/spec/01-port-and-terminal.md

- VC-5110, VC-5131 and VC-5132 are not "calls with every rule met": VC-5110 is the other side of VC-5102's overlap and VC-5131 and VC-5132 overlap each other, so BR-4 is not met on each (5 hours and 3 hours). Corrected sentence: "VC-5111, VC-5120 to VC-5127 and VC-5130 and VC-5133 meet every rule; VC-5110, VC-5131 and VC-5132 carry the designed overlaps."
- DGD-5222 (ILVU 400333 8) and DGD-5223 (ILVU 400344 6) are not "plain declarations with every rule met": the two containers stand 8.0 m apart in BLK-D2 against the table's 12 m, so SG-4 is not met on each, the same finding as the plan review of 30 Nov 2026. The yard declarations are DGD-5220 to DGD-5227 (the area file names no ids); DGD-5227 is ILVU 400377 0, which left the yard.
- PL-5 rows: a pair takes a row of its own when it is short or exactly on the table's distance, and every other pair is counted in a sentence. The area file says both "a row for each pair the system measures" and "every other pair takes no row of its own"; the service follows the second. On 30 Nov 2026 it measures six pairs and four take no row.
- The plans assign their own cranes: VC-5120 and VC-5121 have 2 cranes each in the plan of 29 Nov 2026, VC-5133 has 1 crane on 27 Nov 2026, 2 on 26 Nov 2026 and 4 on 28 and 29 Nov 2026, so that the peaks are 9, 10, 8 and 9 as the area file gives them. VC-5132 was booked on 27 Nov 2026 at 18:00, after the plan of 27 Nov 2026 was built, and VC-5102 on 29 Nov 2026 at 12:00, after the plan of 29 Nov 2026.
- ILVU 400344 6 was discharged on 29 Nov 2026 at 08:15 and ILVU 400423 1 on 26 Nov 2026 at 11:00, so that the plans of 26 to 29 Nov 2026 hold no short pair in BLK-D2.
- DND-5302: the service does not work out "the customer's way"; it gives the claim's USD 400.00, the system's USD 700.00, the difference USD 300.00, and names 21 Nov 2026 and 22 Nov 2026 as counted days at the end of the week.
- The answered disputes DND-5310 to DND-5312 were discharged from three added calls, VC-5145 to VC-5147, and their replies were sent on 21 Oct 2026, 25 Oct 2026 and 31 Oct 2026.
- Ids the area file does not fix: the accounts ACC-1101 to ACC-1106 with invoices TIN-, the contracts CTR-<party>, the dispute invoices DDI-, the closure TCL-11, the engineering record ENG-3001, and the stowage plan containers ILVU 420011 0 to ILVU 420066 1 already on board VC-5122 and VC-5124.
