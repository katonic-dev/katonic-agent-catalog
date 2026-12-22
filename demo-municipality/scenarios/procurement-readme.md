## Table row

| procurement | /procurement | Tenders (TND-) with their lots and published award criteria, bids (BID-) with the evaluators' marks, the evaluation rules TE-1 to TE-8, the debarment list (DEB-), suppliers' tax clearance certificates and insurance, contracts with the authority (CON-) with their milestones, the due diligence rules SD-1 to SD-7, and the supplier's papers as text (SDP-) with the raw reads and the figures of a supplier check | 14 (7 tenders and evaluation, 7 suppliers) |

## Things to know

- `get_tender_evaluation` gives one whole tender in one call; what the system worked out sits under `added_by_the_authority`, lot by lot. `get_tender` gives the tender and its bids as received.
- Each tender is held as published (`get_tender_as_published`) with its requirements (RQ-) and award criteria (AC-), and each bid's papers as text (BDP-: `get_bid_papers`, `get_bid_paper`), with raw reads of the evaluators' marks and the timetable. `work_out_tender_figures` works out the scores, ranks, spreads, price checks, days and minutes from the facts read off the papers, and saves nothing. TND-9131 to TND-9135 have fields in order and one paper whose words carry the right answer.
- Weighted scores are worked out from exact figures and given to two decimals, a half rounded up; equal totals share a rank. A late bid and a variant bid where the tender is silent are not scored, and their prices are not counted.
- On a limit: a bid at the closing time exactly is on time; a valid-until date on the 90th day meets TE-2; a spread of exactly 3 is not flagged; a price exactly 20% below the mean or exactly 15% below the second lowest is not flagged; on a lot whose price the buyer fixed, TE-6 and TE-7 do not apply.
- Where a bid's form of tender and pricing schedule differ, the evaluation gives a scenario for each record and names neither.
- Every bid stays `pending`. The save is a draft; nothing awards, disqualifies or names a winner.
- Arrivals: `evaluation-marks-in` (names a tender) and `before-award` (names a supplier and a tender) are the procurement system's calls. Each keeps the call as a record of its own (PCL-9401 upward) and adds no tender, bid or supplier.
