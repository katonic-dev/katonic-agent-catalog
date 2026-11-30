# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The finance and HR desks of the same company are the model. A decision on a desk records what a member of the procurement team, or the approver named on a requisition, decided; it approves, orders, awards, onboards, blocks, signs, renews, changes a price and sends nothing. No desk calls a change operation of the company. The one change in the pack, `record_award`, is called by Quote Comparison's workflow after the category manager approves at its approval step, never by the desk.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message ("Check purchase requisition PRQ-7601.", "Compare the quotes for RFQ-7701.", and so on, as the area files give them).
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick; no mark is green. A control point shows a chip of its own, names the records, and accuses no one. Only the last four digits of a bank account appear on any desk screen.
- Four eyes: the person who entered a case cannot decide it.
- A register of every decision: case, kind, decision, who, when, the note and the draft version.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and the id the system does not hold. A set reply (a request not yet closed, a month not yet ended, a contract that is not a draft) is a case of its own, so the person sees the two sentences and nothing saved.
- Three decisions are shared by most kinds. "Settle a record first": two records disagree, or a control point is named, and the person settles it before deciding. "Send back": the draft goes back with the person's note, and nothing else changes. "The rules do not cover it" is decided by the same person, who records the ruling in the note.

## What the engine allows

- **One chip per case**, the first flag that fits, in this order: control point, records disagree, rules silent. A case whose rows hold two of these shows only the first; the rows below show both. A closed case shows no chip.
- **Three middle cells.** The engine reads the three cells between `#` and `Mark` and drops a row whose second cell is a dash. Every table of the pack has exactly three middle columns, and the first of them is a name that is never a dash: Line or check, Quote or check, Check, Measure or check, Risk or check, Line, Contract, Spend line, Clause or check. A summary row names itself there ("Required number", "Cumulative change", "Weighted score", "Band", "Month's overcharge", "Cost centre's month"). An empty cell holds `-`, and no other cell starts with a dash.
- **The first middle cell is never a dash**, even on a control point row: it names the check ("Split requisition", "Late quote QTE-7810", "Spend above the yearly value, CTR-8603"), and the records go in the second cell.
- **A mark cannot carry its own date.** The pill shows the mark's label only, so a notice date or an expiry date is written in the row's sentence.
- **A kind's count shows a zero for each mark it lists**, so each kind lists only the marks worth a zero.
- **The buttons follow the order of the desk's whole list of decisions**, so the decisions are listed in the order each kind should show them.
- **The queue order is set by hand.** The engine lists the newest case first, so `cases.json` is written last to first.
- **A case not held still shows the buttons of its kind.** The person sends it back or removes it.

## Requisitions and sourcing desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Purchase requisition | Purchase Requisition Check | The approver named on the requisition | Ready to approve (recorded: the approver approves it in the procurement system, and the buyer then sources it); back to the requester; settle a record first; send back |
| Request for quotation | Quote Comparison | The category manager named on the request | Approve the award (recorded: the category manager approves at the workflow's approval step, then `record_award` records the award and the notice as sent in the category manager's name; the buyer raises the purchase order); decline the award (recorded: the category manager declines at the approval step, nothing is recorded and the run ends); back to the buyer to invite more suppliers; settle a record first; send back |
| Sole-source request | Sole-Source Justification Check | The category manager named on the request | Accept the justification (recorded: the category manager approves or refuses the request in the procurement system); back to the requester for evidence; to the buyer for a request for quotation; settle a record first; send back |
| Purchase order change | Purchase Order Change Review | The buyer named on the order; the approver named where re-approval is needed | Accept the review (recorded: the buyer changes the order in the procurement system); to the approver for re-approval (recorded: the approver re-approves, then the buyer changes the order); back to the requester; settle a record first; send back |

The award decisions show only on a request whose saved draft holds an award; on any other request the category manager's decisions are the last three. "Approve the award" on the desk is the same act as the approval step in Work Room, and the register shows who approved and when as `record_award` wrote it.

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Purchase requisition | PRQ-7601 ready to approve (the total exactly the budget left); PRQ-7602 back to the requester; PRQ-7603 a control point first (the approver is the requester, and a split requisition with PRQ-7613); PRQ-7604 the records disagree (catalogue against contract price); PRQ-7605 the rules do not cover it (a monthly charge); PRQ-7699 not held |
| Request for quotation | RFQ-7701 an award is drafted, with the award notice; RFQ-7702 too few compliant quotes; RFQ-7703 a control point first (QTE-7810, 40 minutes after the closing time); RFQ-7704 the records disagree (portal entry against quote document); RFQ-7705 the rules do not cover it (a price tied to an index); RFQ-7706 closes on 3 Dec 2026, the set reply; RFQ-7799 not held |
| Sole-source request | SSR-7901 the justification is complete; SSR-7902 back for evidence; SSR-7903 to the buyer for a request for quotation; SSR-7904 a control point first (earlier sole sources together above the limit); SSR-7905 the records disagree (request form against quote); SSR-7906 the rules do not cover it (a supplier the customer names); SSR-7999 not held |
| Purchase order change | POC-8001 within the buyer's authority (exactly 10.0%); POC-8002 re-approval needed; POC-8003 back to the requester; POC-8004 a control point first (the buyer requested it; above the next-ranked quote); POC-8005 the records disagree (receipt against delivery note); POC-8006 the rules do not cover it (a change of entity); POC-8099 not held |

**Marks.** Quiet, grey with a tick: met, within, scored, recommended, highest score, reached, within the threshold. Quiet, grey with a dash: nothing found, does not apply. Amber with an exclamation mark: re-approval needed, over the limit (a sole source that goes to a request for quotation; a route, not a broken rule). Red with a cross: not met, over (the budget or the approver's limit), not compliant, not reached. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Supplier desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Supplier onboarding | Supplier Onboarding Check | The procurement lead | Accept the check (recorded: the lead onboards or refuses the supplier in the procurement system); back to the supplier onboarding officer to complete the record; settle a record first; send back |
| Supplier scorecard | Supplier Performance Scorecard | The category manager | Accept the scorecard (recorded: the category manager keeps the supplier as approved, holds a review with it or starts an improvement plan, on the scorecard record); settle a record first; send back |
| Supplier risk | Supplier Risk Review | The procurement lead | Accept the review (recorded: the lead records the action on the supplier risk register: none, watch or act now); settle a record first; send back |
| Catalogue prices | Catalogue Price Check | The buyer | Accept the check (recorded: the buyer raises a price query with the supplier, or asks for the price lines to be renewed or added, in the procurement system); settle a record first; send back |

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Supplier onboarding | SOB-8201 ready to decide (insurance, cover and screening each exactly on the limit); SOB-8202 back to the supplier onboarding officer; SOB-8203 a control point first (a declaration of interest names the owner); SOB-8204 the records disagree; SOB-8205 the rules do not cover it (a possible screening match, given as the service recorded it); SOB-8299 not held |
| Supplier scorecard | SCO-VEN-504-2026-Q3 keep as approved; SCO-VEN-507-2026-Q3 review with the supplier (exactly 75.0); SCO-VEN-511-2026-Q3 an improvement plan; SCO-VEN-537-2026-Q3 a control point first (a receipt recorded by the order's requester); SCO-VEN-512-2026-Q3 the records disagree; SCO-VEN-501-2026-Q3 the rules do not cover it; SCO-VEN-599-2026-Q3 not held |
| Supplier risk | VEN-504 no action (a share exactly 70.0%); VEN-520 watch; VEN-503 act now; VEN-501 a control point first (an open bank change request); VEN-507 the records disagree (certificate against letter); VEN-511 the rules do not cover it (a change of owner); VEN-599 not held |
| Catalogue prices | VEN-525, November 2026 prices as contracted (a line exactly 1.0% above); VEN-538, November 2026 a price query for the supplier; VEN-540, November 2026 price lines to renew or add; VEN-537, November 2026 a control point first (a price line created after the line it prices); VEN-518, November 2026 the records disagree; VEN-512, November 2026 the rules do not cover it (a surcharge line); VEN-599, November 2026 not held |

The risk case and the catalogue case of one vendor are held apart in the queue by their ids: the risk case is the vendor alone, the catalogue case the vendor and the month.

**Marks.** Quiet, grey with a tick: met, on target, keep as approved, clear, within tolerance. Quiet, grey with a dash: nothing found. Amber with an exclamation mark: below target, review, improvement plan, watch, act, expired, not in catalogue (each a level or a gap to act on, not a broken rule). Red with a cross: not met, over tolerance. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Contracts desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Renewal watch | Contract Renewal Watch | The category manager of each contract listed | Accept the watch (recorded: the category manager renews, gives notice or reviews the terms in the procurement system, and gives any notice to the supplier); settle a record first; send back |
| Off-contract month | Off-Contract Spend Review | The procurement lead | Accept the review (recorded: the lead records the follow-up with the cost centre, if any, in the procurement system); settle a record first; send back |
| Draft contract | Contract Clause Check | The procurement lead | Accept the check (recorded: the lead accepts or refuses each deviation on the draft contract's record); back to the category manager for the missing clauses; settle a record first; send back |

Procurement Policy Q&A is answered in chat and has no desk.

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Renewal watch | CTR-8601 a renewal to decide (notice exactly 60 days ahead); CTR-8602 give notice (spend exactly 10.0% above, not a control point); CTR-8603 review terms, with a control point row (spend above the yearly value); CTR-8604 nothing due; CTR-8605 the records disagree (record against clause); CTR-8606 the rules do not cover it (month to month); the clock's run for today, 30 Nov 2026; CTR-8699 not held |
| Off-contract month | CC-113, October 2026 nothing to follow up (a share exactly 10.0%); CC-115, October 2026 off-contract spend to follow up; CC-114, October 2026 a control point first (a split purchase on one card); CC-125, October 2026 the records disagree; CC-126, October 2026 the rules do not cover it (a line of two categories); CC-115, November 2026 the set reply (the month has not ended); CC-199, October 2026 not held |
| Draft contract | CTR-8650 the clauses follow the library (cap exactly 100.0%, payment exactly 30 days); CTR-8651 required clauses missing; CTR-8652 deviations to decide; CTR-8653 a control point first (the signatory submitted the draft); CTR-8654 the records disagree; CTR-8655 the rules do not cover it (a clause the library does not hold); CTR-8601 the set reply (active, not a draft); CTR-8699 not held |

The renewal watch has no control point proposal: CTR-8603's proposal is review terms, and its control point row gives the case its chip. The clock's run lists several contracts in one case; its decision is recorded once for each category manager named in it.

**Marks.** Quiet, grey with a tick: renew, nothing due, on contract, within, present, met. Quiet, grey with a dash: no contract, nothing found, does not apply. Amber with an exclamation mark: give notice, review terms, off contract, follow up, deviation. Red with a cross: missing. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.
