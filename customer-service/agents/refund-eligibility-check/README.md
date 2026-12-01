# Refund Eligibility Check

For a refund request, sets out the order and its payment, the return window or the warranty, a line made to order, the quantity, the refund the rules give with any restocking charge, the account the refund would go to and who decides by the amount, each with the company support system's sentence, so that the person who decides starts from a complete picture. A refund asked to an account other than the one that paid is named as a control point in a row of its own, as the record that holds it, accusing no one. It issues no refund and no credit: the refunds and credits officer, the customer service lead or the managing director decides.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A refund requested, or the request handed to the desk |
| How people meet it | A refund request: the Resolutions desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the refund request with its order, lines, reason, amount asked and the account it is asked to, and the system's measure of each refund rule, in one read |
| Changes | Saves a draft. The draft refunds and credits nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the refund request, every time. One read gives the request as held and what the system worked out: a standing and a sentence for each check, the refund the rules give and the proposal the rules give.
- Writes one row for each check, in the order of RF-9, with the system's sentence and its standing as the mark: met, not met, within, above the limit, does not apply, control point, disagree or rules silent. It works out no figure and judges no row again.
- Gives a change of mind asked exactly 30 days after delivery as within the window, with the system's sentence.
- Names who decides by the amount: the refunds and credits officer up to USD 1,000.00, the customer service lead above that up to USD 5,000.00, the managing director above.
- Where the delivery note and the proof of delivery give a different delivery date, gives the days each way and chooses neither.
- Where the refund is asked in a currency other than the one paid, gives the figure at each rate and marks it rules silent.
- Names a refund asked to another account in a row of its own, marked control point, by the last four digits of each account, and names no person as to blame and no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: eligible as asked; not eligible as asked, back to the adviser; above the officer's limit; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve, refuse, issue or promise a refund, a credit or a replacement.
- Change an account or a record, or write to a customer.
- Work out a refund, a restocking charge, a rate, a warranty end or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The check is a draft for the person who decides. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Resolutions desk, which sends the refund request's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft. No model step, since the system gives every finding and every figure. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_refund_eligibility` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft refund check. For the refunds and credits officer. Not refunded.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Refund Eligibility Check".
- **The form.** One field, "Refund request": the request's id.
- **What a run does.** It takes the message "Check refund request" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A webhook. When a refund is requested, the arrival `refund-requested` calls the workflow's webhook with the request's id. On the invented company, `POST /admin/simulate/refund-requested` makes one arrive, numbered from `RFD-4670`.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RFD-4601`: a change of mind on ORD-4531, delivered 31 Oct 2026 and asked 30 Nov 2026, exactly 30 days; USD 250.00 less 15.0% gives USD 212.50, as asked. Proposal: eligible as asked.
- `RFD-4602`: support channels cut to length, made to order, returned for a change of mind. Proposal: not eligible as asked.
- `RFD-4603`: a wrong item, USD 2,220.00, above the officer's USD 1,000.00. Proposal: for the customer service lead.
- `RFD-4604`: faulty valves within the warranty, the refund asked to the account ending 9921 while the invoice was paid from 3307: a control point. Proposal: a control point first.
- `RFD-4605`: by DN-66535, 33 days; by the proof of delivery, 28 days. Proposal: the records disagree.
- `RFD-4606`: paid OSM 960.00, asked in USD: USD 691.20 at the rate of the payment, USD 657.60 at the rate of the request date. Proposal: the rules do not cover it.
- `RFD-4607`: a valve whose 12 months' warranty ended 1 Oct 2026. Proposal: not eligible as asked.
- `RFD-4699`: the system holds no such request. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The refunds and credits officer approves or refuses a refund up to USD 1,000.00 in the finance system, the customer service lead up to USD 5,000.00 and the managing director of Tarnwell Distribution above. The officer settles a disagreement between the delivery note and the proof of delivery and a refund asked to another account; the customer service lead rules where the rules are silent. The adviser takes a request that is not eligible back to the customer. The agent decides nothing, judges no one and changes nothing.
