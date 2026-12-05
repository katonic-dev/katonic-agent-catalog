# Account Plan Preparation

Prepares the account plan of one account when its owner asks: the account and its owner, the contacts with the decision maker, the orders booked in the last 12 months with their total, the support cases open, any case the owner closed, and the open opportunities with their total, as the sales system works them out. A case closed by the account's own owner is named as a control point in a row of its own, accusing no one. It prepares the plan for the sales director. It sends nothing to the customer and changes no record.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | An account owner or the sales director, by hand, for one account |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The company's sales system: the account with its owner, its contacts, the orders booked on it, its support cases and its open opportunities, and the system's measure of each section, in one read |
| Changes | Saves a draft account plan on the account. The draft sends nothing and changes no record |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the account, every time. One read gives the record as held and what the sales system worked out: one row for each measure with a rule, a standing and a sentence, a sentence that lists the rows by standing, and the proposal the rules give.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: given, met, not met, review, nothing found, control point, rules silent. It works out no figure and judges no row again.
- An order booked more than 12 months before the company's date is named as not counted, and one open support case is not for review: the system's sentences say so.
- Names each control point in a row of its own, as the records that hold it, and names no person as to blame and no motive.
- Where the rules hold nothing on a case, gives the system's sentence that says so, marks the row rules silent and chooses no way.
- Saves the work as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the sales director, the rules do not cover it; for the sales director, a control point first; back to the account owner, the record is incomplete; for the sales director, open cases to review first; for the sales director, the plan is ready to agree.

## What it does not do

- Send the plan, write to a customer, book a meeting or change a record.
- Work out a total, an amount, a percentage or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run in its chat form. The work is a draft for a person. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.

## Build it

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Code step finds the case in the message, a Tool step reads it, a Code step checks the read, a Tool step saves the draft and a Code step writes the reply. There is no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_account_plan` in Studio, Tool approval policies.
4. The reply must keep its shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft account plan. For the sales director. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Section cell is never a dash), and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster.

- **Where staff start it.** In Work Room, Automations, as "Account Plan Preparation".
- **The form.** One field, "Account": the account's id.
- **What a run does.** It takes the message "Prepare the account plan of {{account_id}}." with the field filled in. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** Nothing else: a person starts it by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `ACC-1601`: every section complete; one open case is not for review and an order older than 12 months is not counted (must not fire). Proposal: for the sales director, the plan is ready to agree.
- `ACC-1602`: no contact is the decision maker. Proposal: back to the account owner, the record is incomplete.
- `ACC-1603`: two support cases open, for review. Proposal: for the sales director, open cases to review first.
- `ACC-1604`: a support case closed by the account's own owner: a control point. Proposal: for the sales director, a control point first.
- `ACC-1605`: an order with no amount: the rules are silent on the total. Proposal: for the sales director, the rules do not cover it.
- `ACC-1699`: the system answers 404: "No account with id ACC-1699. The sales system holds no account with that id. Nothing else was looked up and nothing was saved."

Everyone and everything in the simulated company is simulated. The step test [`test_workflow_steps_sales_account_plan_preparation.py`](../../../demo-company/tests/test_workflow_steps_sales_account_plan_preparation.py) holds the workflow form to every case above.

## Where it stops for a person

The account's owner keeps the plan and the sales director agrees it. The agent prepares the work, decides nothing, judges no one and changes nothing but its own draft.
