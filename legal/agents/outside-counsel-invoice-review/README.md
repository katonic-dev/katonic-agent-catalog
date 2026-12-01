# Outside Counsel Invoice Review

For a law firm's invoice, sets out each time entry against the engagement's rates and the daily hours limit, the charges that may not be billed, each expense against the billing guidelines, the fees invoiced on the engagement to date against its cap, the stated total against the entries, any entry billed twice and any charge outside the guidelines, each with the company legal system's sentence, and the amount the rules give, so that the matter's responsible lawyer starts from a complete picture. An entry billed on an earlier invoice of the engagement is named as a control point in a row of its own, as the record that holds it, accusing no one. The workflow then stops for the responsible lawyer, who approves or declines; only on approval is the invoice recorded as approved for payment, in the lawyer's name. It approves nothing and pays nothing: finance pays.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, with an approval |
| What starts it | A law firm's invoice received, or the invoice handed to the desk |
| How people meet it | A law firm invoice: the Matters desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the invoice with its firm, matter, engagement and responsible lawyer, its entries, expenses and charges, the engagement's rates and fees estimate, the earlier invoices of the engagement, and the system's measure of each billing guideline with the amount the rules give, in one read |
| Changes | Saves a draft review. The draft approves nothing. The workflow records the invoice as approved for payment only after the responsible lawyer approves |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder, with the responsible lawyer's Approve step before the approval is recorded. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the invoice, every time. One read gives the invoice as held and what the system worked out: a standing and a sentence for each check, the reductions, the amount the rules give, the rows by standing, and the proposal the rules give.
- Writes one row for each check, in the order of the guidelines, with the system's sentence and its standing as the mark: within, over the rate, over the daily limit, not chargeable, needs approval, over the cap, as invoiced, reduced, nothing found, control point, disagree or rules silent. It works out no figure and judges no row again.
- Keeps exactly 8.0 hours in a day and an expense of exactly USD 500.00 within, with the system's sentences.
- Names each reduction with the amount the system gives: a rate above the agreed one, hours above the daily limit, training, file opening or billing work, and an expense above USD 500.00 with no prior approval.
- Names fees to date above the engagement's cap, with the amount above and the percent.
- Where the stated total and the entries differ, gives the amount each way and chooses neither.
- Where the invoice holds a charge the engagement and the guidelines do not hold, such as a success fee, gives its words and marks it rules silent.
- Names an entry billed on an earlier invoice of the engagement in a row of its own, marked control point, and names no person or firm as to blame and no motive.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: approve as invoiced; approve with reductions; above the agreed cap; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve or decline an invoice, or record an approval. The workflow records it after the responsible lawyer approves.
- Pay an invoice, change an amount or write to a firm.
- Work out a rate, an overcharge, a total or an amount of its own, or mark a row by its own reading.
- Say whether a charge the rules are silent on should be paid.
- Judge a person or a firm, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The review is a draft for the responsible lawyer. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save. `record_invoice_approval` is the workflow's own step after the responsible lawyer's Approve step, and the agent never holds it.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Matters desk, which sends the invoice's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft, a Code step lets only a review that proposes to approve go on, then an Approve step for the matter's responsible lawyer and the Tool step that records the approval. No model step, since the system gives every finding and the amount. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_counsel_invoice_review` in Studio, Tool approval policies. Leave `record_invoice_approval` held: it runs only after the Approve step.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft invoice review. For the responsible lawyer. Not approved.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
5. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Outside Counsel Invoice Review".
- **The form.** One field, "Law firm invoice": the invoice's id.
- **What a run does.** It takes the message "Review outside counsel invoice" with that id. It is the same message the tests send, so what was tested is what runs. Where the saved review proposes to approve, the run stops at an approval step for the matter's responsible lawyer, who sees the table and the amount the rules give. Only on approval does the next step record the invoice as approved for payment, in the lawyer's name. On a decline nothing is recorded, and the legal operations manager raises the query with the firm. The workflow's result is the reply, word for word, either way.
- **What else starts it.** A webhook. When an invoice is received, the arrival `counsel-invoice` calls the workflow's webhook with the invoice's id. On the invented company, `POST /admin/simulate/counsel-invoice` makes one arrive, numbered from `OCI-4670`.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, one approval and one decline by a person, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `OCI-4601`: 8.0 hours on 10 Nov 2026 and a court fee of USD 500.00, both exactly on the limit and within; fees to date USD 26,450.00 of USD 80,000.00, 33.1%. Proposal: approve as invoiced, USD 8,950.00. After the responsible lawyer approves, the workflow records it as approved for payment by EMP-3442; a second record is refused.
- `OCI-4602`: a partner at USD 540.00 (USD 260.00 over), 9.5 hours in a day (USD 600.00) and training (USD 500.00). Proposal: approve with reductions, USD 9,450.00.
- `OCI-4603`: fees to date USD 30,625.00 of USD 30,000.00, 102.1%. Proposal: above the agreed cap.
- `OCI-4604`: 3.5 hours of 12 Oct 2026 also billed on OCI-4620: a control point. Proposal: a control point first.
- `OCI-4605`: stated USD 6,200.00, entries USD 5,800.00: disagree. Proposal: the records disagree.
- `OCI-4606`: a success fee of USD 5,000.00: rules silent. Proposal: the rules do not cover it.
- `OCI-4611`: the system's sentence that it was approved on 15 Oct 2026, and nothing is saved.
- `OCI-4699`: the system holds no such invoice. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented. Nothing here is legal advice.

## Where it stops for a person

The matter's responsible lawyer approves or declines the amount the rules give, decides on an invoice above the cap, settles a stated total that disagrees with the entries, decides on a charge the rules are silent on, and decides what is done about an entry billed twice. Finance pays an approved invoice. The agent decides nothing, judges no one and changes nothing.
