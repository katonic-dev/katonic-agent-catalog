# Order Form Check

Checks an order form a customer returned, so that the deal desk manager starts from a complete picture: one row for each check, the lines against the accepted quote, the customer's name against the register, the signatory, the date signed against the quote's valid-until date, the payment terms, the deal approval a discount above 5.0% needs, the company's countersignature and any clause added by hand, each with the company sales system's sentence. A countersignature by the deal's own owner is named as a control point in a row of its own, as the record that holds it, accusing no one. It books nothing and signs nothing: the deal desk manager decides whether the order is booked.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An order form received from a customer, or the form handed to the desk |
| How people meet it | An order form: the Deal desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the order form as received (the scanned form and any e-signature record), the quote it accepts, the account with its customer and signatories, the deal approvals, and the system's measure of each order form rule, in one read |
| Changes | Saves a draft check. The draft books nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the order form, every time. One read gives the form as received and what the system worked out: a standing and a sentence for each of the eight checks, and the proposal the rules give.
- Writes one row for each check, in the rules' order, with the system's sentence and its standing as the mark: met, not met, nothing found, does not apply, control point, disagree or rules silent. It adds up nothing and judges no row again.
- Marks a form signed on the quote's valid-until date met, as in time, with the system's sentence.
- Where the scanned form and the e-signature record give a different total, gives both and chooses neither.
- Where a clause is written by hand on the form, gives its words and marks it rules silent.
- Names a countersignature by the deal's own owner in a row of its own, marked control point, and names no person as to blame and no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to book; back to the account executive for corrections; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Book an order, sign or countersign a form, accept or strike a clause, or change a quote or a form.
- Write to a customer.
- Work out a total or a discount of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The check is a draft for the deal desk manager. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Deal desk, which sends the order form's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_order_form_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft order form check. For the deal desk manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Order Form Check".
- **The form.** One field, "Order form": the order form's id.
- **What a run does.** It takes the message "Check order form" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A webhook. When a customer returns an order form, the arrival `order-form-received` calls the workflow's webhook with the form's id. On the invented company, `POST /admin/simulate/order-form-received` makes one arrive, numbered from `ORF-1970`.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `ORF-1901`: every row met; signed on 30 Nov 2026, the valid-until date of QUO-1831 itself, which is in time. Proposal: ready to book.
- `ORF-1902`: the form names "Pickering Vale Construction" where the register gives Pickering Vale Contractors, and a site manager signed who is not a signatory. Proposal: back to the account executive for corrections.
- `ORF-1903`: countersigned by Rollo Fenwick, the owner of the deal: a control point. Proposal: a control point first.
- `ORF-1904`: the scanned form gives USD 48,600.00 and the e-signature record ES-7718 USD 46,200.00: disagree. Proposal: the records disagree.
- `ORF-1905`: "delivery to site in two drops at no charge" written by hand: rules silent. Proposal: the rules do not cover it.
- `ORF-1999`: the system holds no such order form. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The deal desk manager decides whether the order is booked, settles a disagreement between the scanned form and the e-signature record, and decides where the rules are silent. The account executive gets corrections back to the customer. The agent decides nothing, judges no one and changes nothing.
