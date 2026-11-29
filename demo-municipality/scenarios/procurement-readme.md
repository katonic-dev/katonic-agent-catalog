## Table row

| procurement | /procurement | Tenders (TND-) with their lots and published award criteria, bids (BID-) with the evaluators' marks, the evaluation rules TE-1 to TE-8, the debarment list (DEB-), suppliers' tax clearance certificates and insurance, contracts with the authority (CON-) with their milestones, and the due diligence rules SD-1 to SD-7 | 14 (7 tenders and evaluation, 7 suppliers) |

## Things to know

- `get_tender_evaluation` gives one whole tender in one call; what the system worked out sits under `added_by_the_authority`, lot by lot. `get_tender` gives the tender and its bids as received.
- Weighted scores are worked out from exact figures and given to two decimals, a half rounded up; equal totals share a rank. A late bid and a variant bid where the tender is silent are not scored, and their prices are not counted.
- On a limit: a bid at the closing time exactly is on time; a valid-until date on the 90th day meets TE-2; a spread of exactly 3 is not flagged; a price exactly 20% below the mean or exactly 15% below the second lowest is not flagged; on a lot whose price the buyer fixed, TE-6 and TE-7 do not apply.
- Where a bid's form of tender and pricing schedule differ, the evaluation gives a scenario for each record and names neither.
- Every bid stays `pending`. The save is a draft; nothing awards, disqualifies or names a winner.
- Arrivals: `evaluation-marks-in` (names a tender) and `before-award` (names a supplier and a tender) are the procurement system's calls. Each keeps the call as a record of its own (PCL-9401 upward) and adds no tender, bid or supplier.

## Where the built service differs from government/spec/03-grants-and-procurement.md

- The reads have more operations around them. Corrected sentence: "**Reads.** `get_tender_evaluation` (and `get_tender`, `get_evaluation_rules`, `list_tenders`, `get_bid`)." The save has a list of its drafts, `list_evaluation_summaries`.
- Lots of a one-lot tender have ids of their own: LOT-9102-1, LOT-9103-1, LOT-9104-1, LOT-9105-1. TND-9102, TND-9104 and TND-9105 have STF-423 Freya Calloway, the procurement manager, as the committee's chair; TND-9101 and TND-9103 have STF-416 Elspeth Varga.
- The area file says the two calls "add no record". The service keeps each call as a record of the call (PCL-), so that the arrival can be seen and put back like every other arrival (the arrival test needs one new record). No tender, bid or supplier record is added or changed.
- A variant bid is checked as a finding of its own, with the check "variant bid" (the rules hold no id for it).
- A bid's validity under TE-2 and a late receipt under TE-3 are listed for every bid that breaks or sits exactly on the limit; a bid that keeps them with room to spare gives no finding row.
