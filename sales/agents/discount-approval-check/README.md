# Discount Approval Check

Checks the discount of one quote against the approval matrix when the quote is put forward for approval: the discount at the price book's prices on the quote's date, the approver the matrix requires, the approver named, whether the approver named prepared the quote or owns the deal, and any rebate promised beside it, as the sales system works them out. An approver named who prepared the quote is named as a control point in a row of its own, accusing no one. It prepares the check for the deal desk manager. It approves no discount and sends no quote.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | An account executive or the deal desk manager, by hand, for one quote |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The company's sales system: the quote with its account, opportunity, preparer, approver named and lines, the discount and the approver the matrix requires, and the system's measure of each check, in one read |
| Changes | Saves a draft discount approval check on the quote. The draft approves nothing and sends nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the quote, every time. One read gives the record as held and what the sales system worked out: one row for each measure with a rule, a standing and a sentence, a sentence that lists the rows by standing, and the proposal the rules give.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: within, approval needed, met, not met, does not apply, nothing found, control point, rules silent. It works out no figure and judges no row again.
- A discount of exactly 5.0% needs no approval and one of exactly 10.0% is for the deal desk manager: the system's sentences say so.
- Names each control point in a row of its own, as the records that hold it, and names no person as to blame and no motive.
- Where the rules hold nothing on a case, gives the system's sentence that says so, marks the row rules silent and chooses no way.
- Saves the work as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the deal desk manager, the rules do not cover it; for the deal desk manager, a control point first; back to the account executive, name the approver the matrix requires; for the deal desk manager, the approver named is the one the matrix requires; for the deal desk manager, no approval is needed.

## What it does not do

- Approve a discount, change a quote, send it or write to a customer.
- Work out a total, an amount, a percentage or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run in its chat form. The work is a draft for a person. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.

## Build it

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Code step finds the case in the message, a Tool step reads it, a Code step checks the read, a Tool step saves the draft and a Code step writes the reply. There is no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_discount_approval_check` in Studio, Tool approval policies.
4. The reply must keep its shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft discount approval check. For the deal desk manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash), and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster.

- **Where staff start it.** In Work Room, Automations, as "Discount Approval Check".
- **The form.** One field, "Quote": the quote's id.
- **What a run does.** It takes the message "Check the discount approval of quote {{quote_id}}." with the field filled in. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** Nothing else: a person starts it by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `QUO-1841`: a discount of exactly 10.0%, for the deal desk manager, who is named (must not fire). Proposal: for the deal desk manager, the approver named is the one the matrix requires.
- `QUO-1842`: 15.0% needs the sales director; the deal desk manager is named. Proposal: back to the account executive, name the approver the matrix requires.
- `QUO-1843`: the approver named prepared the quote: a control point. Proposal: for the deal desk manager, a control point first.
- `QUO-1844`: a rebate promised beside the quote: the rules are silent. Proposal: for the deal desk manager, the rules do not cover it.
- `QUO-1845`: 4.0%, no approval is needed. Proposal: for the deal desk manager, no approval is needed.
- `QUO-1849`: the system answers 404: "No quote with id QUO-1849. The sales system holds no quote with that id. Nothing else was looked up and nothing was saved."
- `QUO-1805`: the quote and the document sent give two discounts with two approvers, and the system answers 409: "QUO-1805 has two discounts that differ on the approval: the quote record: 9.8%, the deal desk manager, Cressida Holm (EMP-3356); QD-1805: 17.2%, the sales director, Saskia Brandreth (EMP-3039). The quote check gives both in full, and the quote is settled there first. Nothing was read or saved."

Everyone and everything in the simulated company is simulated. The step test [`test_workflow_steps_sales_discount_approval_check.py`](../../../demo-company/tests/test_workflow_steps_sales_discount_approval_check.py) holds the workflow form to every case above.

## Where it stops for a person

The deal desk manager decides, and the approver the matrix names approves a discount that needs approval. The agent prepares the work, decides nothing, judges no one and changes nothing but its own draft.
