# The company and the rules

The procurement pack shares its company, its systems and its rules with the finance and HR packs. The one file for all three is [finance/spec/00-company-and-rules.md](../../finance/spec/00-company-and-rules.md): read it first. It is binding for this pack too.

What is procurement's own:

- **The systems procurement reads.** `registry` (employees, departments, cost centres, vendors, the approval matrix), `payables` (purchase orders, goods receipts and vendor invoices, read for the supplier figures) and `procurement`, the pack's own system: purchase requisitions, requests for quotation and the quotes received, sole-source requests, purchase order change requests, prospective suppliers and their onboarding checks, supplier scorecards, the supplier risk register, the catalogue and the contract price lists, contracts with their clauses and dates, the standard clause library, the procurement rules and the procurement policy as numbered sections.
- **The area files.** [01-requisitions-and-sourcing.md](01-requisitions-and-sourcing.md) (group 1, the requisitions and sourcing desk), [02-suppliers.md](02-suppliers.md) (group 2, the supplier desk), [03-contracts.md](03-contracts.md) (group 3, the contracts desk, and the policy questions in chat), [04-desks.md](04-desks.md).
- **The one approval.** The category manager approves the award of a request for quotation before `record_award` records the award and the award notice as sent.
- **A supplier is a company, and a control point stays a record.** A split purchase under a limit, a requester who is also the approver, a supplier whose owner shares a name or address with an employee's declared interest, a bank account shared by two suppliers, a quote received after the closing time: each is given as the record that holds it, in a row of its own. No agent accuses anyone, and none names a motive.
- **No agent awards, orders, signs or pays.** No procurement agent approves a requisition, raises or changes a purchase order, awards a request for quotation, onboards or blocks a supplier, signs or renews a contract, changes a price or writes to a supplier. A buyer, a category manager or the procurement lead decides.

## The procurement system

Path `/procurement`, record sets starting `pc_`. It reads the register (`rg_`) and the payables records (`ap_`) with `.get(..., {})`. Where a payables record lacks a field procurement needs (a purchase order's promised delivery date, a goods receipt's rejected quantity, an invoice returned to the supplier), procurement holds it beside the payables record in its own set (`pc_delivery_promises`, `pc_receipt_inspections`, `pc_invoice_returns`), with the vendors' categories (`pc_vendor_categories`) and twelve months of spend by category (`pc_category_spend`). Every percentage is worked out in exact decimals, so a value exactly on a limit falls the way the rule says.

### Ids, fixed

| Record | Ids |
|---|---|
| Purchase requisition | PRQ-7601 to PRQ-7699 |
| Request for quotation; quote received | RFQ-7701 to RFQ-7799; QTE-7801 to QTE-7899 |
| Sole-source request | SSR-7901 to SSR-7999 |
| Purchase order change request | POC-8001 to POC-8099 |
| Prospective supplier; supplier onboarding check | SUP-8101 to SUP-8199; SOB-8201 to SOB-8299 |
| Supplier scorecard | SCO-<vendor>-<quarter>, for example SCO-VEN-503-2026-Q3 |
| Supplier risk entry | SRK-8301 to SRK-8399 |
| Catalogue item; contract price line | CAT-8401 to CAT-8499; CPL-8501 to CPL-8599 |
| Contract; contract clause in a contract; standard clause | CTR-8601 to CTR-8699; CLS-<contract>-<n>; STD-1 to STD-30 |
| Purchasing budget of a cost centre for a year | PB-<cost centre>-<year>, for example PB-CC-107-2026 |
| Procurement rule | PU-1 to PU-9 (requisitions), CO-1 to CO-9 (purchase order changes), SO-1 to SO-9 (sourcing and quotes), SS-1 to SS-9 (sole source), OB-1 to OB-9 (onboarding), SP-1 to SP-9 (performance), SR-1 to SR-9 (supplier risk), CP-1 to CP-9 (catalogue prices), CT-1 to CT-9 (contract renewals), CS-1 to CS-9 (contract clauses), OC-1 to OC-9 (off-contract spend) |
| Declaration of interest by an employee | DOI-8701 to DOI-8799 |
| Spend line (a purchase outside a purchase order, by card or direct invoice) | SPL-8801 to SPL-8899; the purchasing cards they are made with are held in `pc_purchasing_cards` by card holder |
| Procurement policy section | PP-1 to PP-40 |

The id ending in 99 of each kind is the id that is not held. Procurement's employees are EMP-3300 to EMP-3349 (buyers, category managers, the procurement lead, requesters in other departments where a case needs one), added to the register by group 1. Its new vendors, where a case needs one the register does not hold, are VEN-560 to VEN-589. Purchase orders it adds are PO-7140 to PO-7169, goods receipts GR-7240 to GR-7269 and vendor invoices INV-7346 to INV-7369; finance's cases hold the ids below those, and finance's vendor-invoice arrival makes PO-7170, GR-7270 and INV-7370 upward, so procurement never uses them.

The ranges are split between the groups: group 1 holds EMP-3300 to EMP-3324, VEN-560 to VEN-571, PO-7160 to PO-7169, GR-7260 to GR-7269, INV-7360 to INV-7369, CAT-8440 to CAT-8449, CPL-8540 to CPL-8549 and CTR-8640 to CTR-8649; group 2 holds EMP-3325 to EMP-3349, VEN-572 to VEN-589, PO-7140 to PO-7159, GR-7240 to GR-7259, INV-7346 to INV-7359, CAT-8401 to CAT-8439 and CPL-8501 to CPL-8539; group 3 holds CTR-8601 to CTR-8639 and CTR-8650 to CTR-8698, CPL-8550 to CPL-8598 and CAT-8450 to CAT-8498, and takes any employee it needs from the earlier groups' records.

### The people who decide

| Role | Decides |
|---|---|
| Buyer | A requisition's sourcing, a purchase order change below the re-approval threshold, a catalogue price query |
| Category manager | A sole-source request, the award of a request for quotation (the approval), a supplier scorecard's action, a contract renewal within the category |
| Procurement lead (EMP-3020 in the register) | A supplier's onboarding, a supplier risk action, a contract clause deviation, an off-contract spend follow-up |
| The approver in the approval matrix | A purchase requisition by its amount, under the purchase order limits of the matrix (AL-1 to AL-9 in the register; the matrix's requisition limits are for HR job requisitions) |

## Types and forms

Eleven of the twelve agents are workflow agents and one, Procurement Policy Q&A, is a chat agent answering from the numbered sections PP-1 to PP-40. Each workflow agent is a chat agent, tested five runs a test, and a workflow (`workflow.yaml`) that wraps it, started from Work Room, Automations with a form, by a clock or by an event. The one approval: in Quote Comparison's workflow the category manager approves the award, then `record_award` records it.
