# Deal Approval Pack

For an opportunity whose quote needs a decision, sets out the quote the approval is for, the discount and the approver the discount matrix names, the margin, the payment terms, any term the quote adds to the standard terms, the approver and whether the approver is independent of the deal, each with the company sales system's sentence, so that the approver starts from a complete picture. An approver who owns the deal or prepared the quote is named as a control point in a row of its own, as the record that holds it, accusing no one. Where the records allow a decision, it drafts the approval pack. The workflow then stops for the approver the matrix names, who approves or declines; only on approval is the approval recorded, in the approver's name. It approves nothing and changes no quote.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, with an approval |
| What starts it | A deal approval requested, or the opportunity handed to the desk |
| How people meet it | A deal approval: the Deal desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the opportunity with its account, owner and lines, the latest quote sent with any quote document, earlier approvals, the system's measure of each deal approval rule and, where a pack is drafted, its figures, in one read |
| Changes | Saves a draft, with the approval pack where one is drafted. The draft approves nothing. The workflow records the approval only after the approver approves |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder, with the approver's Approve step before the approval is recorded. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the opportunity, every time. One read gives the opportunity as held and what the system worked out: the quote the approval is for, a standing and a sentence for each of the seven checks, the proposal the rules give and, where a pack is drafted, the figures of the pack.
- Writes one row for each check, in the rules' order, with the system's sentence and its standing as the mark: met, not met, within, approval needed, nothing found, does not apply, control point, disagree or rules silent. It works out no figure and judges no row again.
- Gives a discount exactly on a limit of the matrix to the approver of that limit, with the system's sentence: 20.0% is the sales director's.
- Names the approver the matrix names, and the managing director or the finance controller as well where the margin or the terms need them: a route, not a broken rule.
- Where the quote record and the quote document sent give a different total, gives the discount, the margin and the approver each way and chooses neither.
- Where the quote adds a term to the standard terms, gives its words and marks it rules silent.
- Names an approver who owns the deal or prepared the quote in a row of its own, marked control point, and names no person as to blame and no motive.
- Only where the system gives the figures of a pack, writes the approval pack in a fixed pattern from those figures.
- Saves the deal approval as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a pack is drafted; back to the account executive, the quote is not ready; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve or decline a deal, or record an approval. The workflow records it after the approver approves.
- Change a discount, a price or a quote, or send a quote.
- Write to a customer.
- Work out a discount, a margin or an approver of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The pack is a draft for the approver. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save. `record_deal_approval` is the workflow's own step after the approver's Approve step, and the agent never holds it.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Deal desk, which sends the opportunity's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply and the pack, a Tool step saves the draft, a Code step lets only a saved pack go on, then an Approve step for the approver the matrix names and the Tool step that records the approval. No model step, since the system gives every finding and every figure of the pack. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_deal_approval_pack` in Studio, Tool approval policies. Leave `record_deal_approval` held: it runs only after the Approve step.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft deal approval. For the approver. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, the heading "The approval pack" with the pack only where one is drafted, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Deal Approval Pack".
- **The form.** One field, "Opportunity": the opportunity's id.
- **What a run does.** It takes the message "Prepare the deal approval pack for" with that id. It is the same message the tests send, so what was tested is what runs. Where the saved draft holds a pack, the run stops at an approval step for the approver the matrix names, who sees the table and the whole pack. Only on approval does the next step record the approval, in the approver's name. On a decline nothing is recorded. The workflow's result is the reply, word for word, either way.
- **What else starts it.** A webhook. When a deal approval is requested, the arrival `approval-requested` calls the workflow's webhook with the opportunity's id. On the invented company, `POST /admin/simulate/approval-requested` makes one arrive, numbered from `OPP-1580`.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, one approval and one decline by a person, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `OPP-1511`: QUO-1811 at 20.0%, exactly the sales director's limit; margin 31.3%; the pack is drafted for Saskia Brandreth. Proposal: a pack is drafted. After she approves, the workflow records DAP-1811; a second record is refused.
- `OPP-1512`: QUO-1812 is still a draft, so no quote is sent. Proposal: back to the account executive, the quote is not ready.
- `OPP-1513`: QUO-1813 at 8.0%, for the deal desk manager, who prepared it: a control point. Proposal: a control point first.
- `OPP-1514`: the quote record gives 18.0% for the sales director and QD-1814 22.0% for the managing director, with a margin of 29.5%: disagree. Proposal: the records disagree.
- `OPP-1515`: QUO-1815 adds a most favoured customer price clause: rules silent. Proposal: the rules do not cover it.
- `OPP-1599`: the system holds no such opportunity. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The approver the discount matrix names approves or declines the deal, settles a disagreement between the quote record and the document sent, and decides where the rules are silent. The managing director or the finance controller approves as well where the pack names them. The account executive sends a quote that is not yet sent. The agent decides nothing, judges no one and changes nothing.
