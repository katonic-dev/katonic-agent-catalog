# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The procurement desks of the same company are the model, and what [procurement/spec/04-desks.md](../../procurement/spec/04-desks.md) says holds for every desk (one queue with several kinds, the case's own account beside the draft, marks coloured by meaning, four eyes, a register of every decision, dates as 27 Nov 2026, demo cases by their ids with one case of each outcome and the id not held, the three shared decisions "Settle a record first", "Send back" and "The rules do not cover it") and what the engine allows (one chip per case, three middle cells with a first cell that is never a dash, a mark carrying no date, a zero for each mark a kind lists, buttons in the order of the desk's list, the queue written last to first, a case not held still showing its kind's buttons).

A decision on a legal desk records what a named lawyer, or the legal operations manager, decided. It accepts no term, agrees no redline, signs, releases, files, answers, renews, approves and pays nothing. No desk calls a change operation of the company. The one change in the pack, `record_invoice_approval`, is called by Outside Counsel Invoice Review's workflow after the responsible lawyer approves at its approval step, never by the desk. A desk never shows a privileged document's contents, a record of a request for personal data, or another person named in it.

## Legal contracts desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| NDA | NDA Review | Commercial counsel; the general counsel for a position beyond the fallback | Accept the review (recorded: counsel accepts or refuses each position on the NDA's record and sends the reply); to the general counsel; settle a record first; send back |
| Markup | Contract Markup | Commercial counsel; the general counsel for a position beyond the fallback | Accept the review (recorded: counsel decides each change on the markup's record and sends the reply); to the general counsel; settle a record first; send back |
| Signature packet | Signature Packet Check | Commercial counsel | Release for signature (recorded: counsel releases the packet to the named signatory); back to commercial counsel for the final version; back to the requester for a signatory; settle a record first; send back |
| Obligations | Obligation Register | Commercial counsel, with each obligation's owner | Accept the register (recorded: counsel tells each owner what is due and follows an overdue obligation up); settle a record first; send back |

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| NDA | NDA-9601 follows the playbook (exactly 3 years, exactly 30 days); NDA-9602 fallback positions; NDA-9603 beyond the fallback, to the general counsel; NDA-9607 required terms missing; NDA-9604 a control point first (the other side of MAT-4403); NDA-9605 the records disagree (clause against cover schedule); NDA-9606 the playbook does not cover it (export control); NDA-9699 not held |
| Markup | MKP-9701 within the playbook (a cap of exactly 100.0%); MKP-9702 fallback positions; MKP-9703 beyond the fallback; MKP-9704 a control point first (an unmarked change); MKP-9705 the records disagree (record against pricing schedule); MKP-9706 the playbook does not cover it (an added clause); MKP-9749 not held |
| Signature packet | SIG-9801 ready for signature (exactly USD 1,000,000.00); SIG-9802 a signatory with authority; SIG-9803 the final differs; SIG-9804 a control point first (the signatory approved the version); SIG-9805 the records disagree (entity); SIG-9806 the rules do not cover it (OSM); SIG-9807 the set reply (no approved version); SIG-9849 not held |
| Obligations | AGR-9761 obligations due soon (exactly 30 days); CTR-8603 an obligation overdue; AGR-9762 a control point first (done with no evidence); AGR-9763 the records disagree; CTR-8605 the rules do not cover it ("promptly"); AGR-9764 nothing due; the clock's run for today; CTR-8650 the set reply (a draft); AGR-9799 not held |

**Marks.** Quiet, grey with a tick: present, standard, unchanged, same, within authority, met, not due, done. Quiet, grey with a dash: nothing found, waiting. Amber with an exclamation mark: fallback, wording changed, due soon, done late (a position or a date to act on, not a broken rule). Red with a cross: missing, beyond the fallback, differs, no authority, overdue. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Matters desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Dispute file | Dispute File Summary | Disputes counsel | Accept the summary (recorded: counsel records the next steps on the matter); settle a record first; send back |
| Review batch | Privilege Review Check | Disputes counsel | Accept the check (recorded: counsel decides each flagged document's privilege on the batch's record; only counsel releases documents); settle a record first; send back |
| Law firm invoice | Outside Counsel Invoice Review | The matter's responsible lawyer | Approve the amount (recorded: the lawyer approves at the workflow's approval step, then `record_invoice_approval` records the invoice as approved for payment in the lawyer's name; finance pays); decline (recorded: the lawyer declines at the approval step, nothing is recorded, and the legal operations manager raises the query with the firm); settle a record first; send back |
| Matter budget | Matter Budget Report | The matter's responsible lawyer | Accept the report (recorded: the lawyer keeps the budget or asks the general counsel to change it on the matter's record); settle a record first; send back |

The approval decisions show only on an invoice whose saved draft proposes to approve; on any other invoice the decisions are the last two. "Approve the amount" on the desk is the same act as the approval step in Work Room, and the register shows who approved and when as `record_invoice_approval` wrote it.

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Dispute file | MAT-4401 in order; MAT-4402 deadlines due soon (exactly 14 days); MAT-4403 a deadline missed; MAT-4404 a control point first (a privileged memo sent out); MAT-4405 the records disagree (order against letter); MAT-4406 the rules do not cover it ("a reasonable time"); MAT-4411 the set reply (advisory); MAT-4499 not held |
| Review batch | PRV-4501 no document flagged; PRV-4502 documents to review; PRV-4503 a control point first (already produced); PRV-4504 the records disagree (record against header); PRV-4505 the rules do not cover it (a personal address); PRV-4506 the set reply (still being collected); PRV-4599 not held |
| Law firm invoice | OCI-4601 approve as invoiced (exactly 8.0 hours, exactly USD 500.00); OCI-4602 approve with reductions; OCI-4603 above the agreed cap; OCI-4604 a control point first (an entry billed twice); OCI-4605 the records disagree (stated total); OCI-4606 the rules do not cover it (a success fee); OCI-4611 the set reply (already approved); OCI-4699 not held |
| Matter budget | MAT-4401, October 2026 within; MAT-4402, October 2026 near (exactly 100.0%); MAT-4403, October 2026 over; MAT-4404, October 2026 a control point first (a firm not engaged); MAT-4405, October 2026 the records disagree; MAT-4406, October 2026 the rules do not cover it (mediation); MAT-4402, November 2026 the set reply; MAT-4499, October 2026 not held |

A dispute file case and a budget case of one matter are held apart in the queue by their ids: the dispute file is the matter alone, the budget the matter and the month.

**Marks.** Quiet, grey with a tick: listed, on track, done, not flagged, within, as invoiced. Quiet, grey with a dash: nothing found, other side. Amber with an exclamation mark: due soon, awaiting reply, flagged, shared outside, near, reduced, over the rate, over the daily limit, not chargeable, needs approval. Red with a cross: missed, over, over the cap. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Legal front door desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Request to legal | Legal Request Triage | The legal operations manager | Assign as proposed (recorded: the manager assigns the owner on the request's record); assign to another lawyer (recorded, with the note); back to the requester; settle a record first; send back |
| Request for personal data | Data Subject Request Preparation | Privacy counsel | Accept the preparation (recorded: counsel decides each withholding and the reply on the request's record, and the privacy team sends the reply); back to the privacy team for identity; settle a record first; send back |
| IP renewals | IP Renewal Check | IP counsel | Accept the check (recorded: counsel instructs each renewal, or lets a right lapse, on the register); settle a record first; send back |

Legal Policy Q&A is answered in chat and has no desk.

**Demo cases.**

| Kind | Cases, with the outcome each shows |
|---|---|
| Request to legal | LRQ-9501 assign as proposed (exactly USD 250,000.00); LRQ-9502 information missing; LRQ-9503 a control point first (an open matter), with a deadline sooner than the target; LRQ-9504 the records disagree (form against attachment); LRQ-9505 the rules do not cover it (a personal matter); LRQ-9599 not held |
| Request for personal data | DSR-4801 ready to reply; DSR-4802 identity first; DSR-4803 withholdings to decide (exactly 7 days); DSR-4807 records kept by retention; DSR-4804 a control point first (a legal hold); DSR-4805 the records disagree (mailbox against form); DSR-4806 the rules do not cover it (portability); DSR-4899 not held |
| IP renewals | IPR-4901 renewals to instruct (exactly 90 days); IPR-4903 in its grace period; IPR-4907 nothing due; IPR-4904 a control point first (held by a person); IPR-4905 the records disagree (registry against the worked-out date); IPR-4906 the rules do not cover it (a trade name); the clock's run for today; IPR-4999 not held |

**Marks.** Quiet, grey with a tick: listed, complete, proposed, within target, verified, within time, in scope, nothing due. Quiet, grey with a dash: nothing found. Amber with an exclamation mark: sooner than the target, due soon, possible withholding, kept by retention, renew due, in grace. Red with a cross: missing, not verified, overdue, lapsed. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.
