# Record Check

Checks an opportunity's record when it changes, so that the sales operations manager starts from a complete picture: one row for each check, the fields its stage needs, the close date, the amount against the product lines and the latest quote sent, the stage history, the next step, the owner and how often the close date moved later, each with the company sales system's sentence. A close date moved later three or more times in 90 days is named as a control point in a row of its own, as the record that holds it, accusing no one. It changes no field, no stage and no close date: the sales operations manager decides, and the owner completes the record.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An opportunity changing, or the opportunity handed to the desk |
| How people meet it | An opportunity record: the Deal desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the opportunity with its account, owner, stage, amount, close date, product lines, stage history, close date history and next step, the latest quote sent, and the system's measure of each record rule, in one read |
| Changes | Saves a draft check. The draft changes nothing on the opportunity |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the opportunity, every time. One read gives the opportunity as held and what the system worked out: the latest quote sent, a standing and a sentence for each of the seven checks, and the proposal the rules give.
- Writes one row for each check, in the rules' order, with the system's sentence and its standing as the mark: met, not met, nothing found, does not apply, control point, disagree or rules silent. It adds up no line and judges no row again.
- Marks a close date of today met, as not past, with the system's sentence.
- Where the product lines and the latest quote sent give a different total, gives both and chooses neither.
- Where the stage is one the stage table does not hold, marks the stage fields rules silent.
- Names a close date moved later three or more times in 90 days in a row of its own, marked control point, with each move, and names no person and no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the record is complete; back to the owner, fields to complete; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Change a field, a stage, an amount or a close date, or complete the record.
- Write to an owner or a customer.
- Add up the lines, count the moves or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The check is a draft for the sales operations manager. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Deal desk, which sends the opportunity's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_record_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft record check. For the sales operations manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Record Check".
- **The form.** One field, "Opportunity": the opportunity's id.
- **What a run does.** It takes the message "Check opportunity" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A webhook. When an opportunity changes, the arrival `opportunity-updated` calls the workflow's webhook with the opportunity's id. On the invented company, `POST /admin/simulate/opportunity-updated` makes one arrive, numbered from `OPP-1570`.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `OPP-1501`: every row met; the close date is 30 Nov 2026, today, which is not past. Proposal: the record is complete.
- `OPP-1502`: no product line, a close date of 25 Nov 2026 that has passed, and an amount with no line to equal. Proposal: back to the owner, fields to complete.
- `OPP-1503`: the close date moved later three times in the 90 days: a control point. Proposal: a control point first.
- `OPP-1504`: the lines give USD 48,600.00 and QUO-1821 gives USD 46,200.00: disagree. Proposal: the records disagree.
- `OPP-1505`: the stage is "on hold", which the stage table does not hold: rules silent. Proposal: the rules do not cover it.
- `OPP-1599`: the system holds no such opportunity. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The sales operations manager decides on the check, settles a disagreement between the lines and the quote, and decides where the rules are silent. The owner completes the record. The agent decides nothing, judges no one and changes nothing.
