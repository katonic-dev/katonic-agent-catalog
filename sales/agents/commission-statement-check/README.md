# Commission Statement Check

Checks one month's commission statement of one payee against the commission plan when the sales coordinator issues it: one row for each deal the payee closed won in the month, with the commission the plan gives against the statement's line, then the total and who prepared the statement, as the sales system works them out. A deal missing from the statement or a line that differs is named; a statement prepared or last changed by its own payee is a control point, accusing no one. It prepares the check for the sales director. It pays nothing and changes no statement.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The sales coordinator or the sales director, by hand, for one statement |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The company's sales system: the statement with its payee, month, lines and total, the commission plan, the deals the payee closed won in the month, and the system's measure of each line and check, in one read |
| Changes | Saves a draft check on the statement. The draft pays nothing and changes nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the statement, every time. One read gives the record as held and what the sales system worked out: one row for each measure with a rule, a standing and a sentence, a sentence that lists the rows by standing, and the proposal the rules give.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: agrees, differs, missing, met, control point, rules silent. It works out no figure and judges no row again.
- A deal of exactly USD 50,000.00 earns the higher rate of 5.0%: the system's sentence says so.
- Names each control point in a row of its own, as the records that hold it, and names no person as to blame and no motive.
- Where the rules hold nothing on a case, gives the system's sentence that says so, marks the row rules silent and chooses no way.
- Saves the work as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the sales director, the rules do not cover it; for the sales director, a control point first; back to the sales coordinator, the statement differs from the plan; for the sales director, the statement agrees with the plan.

## What it does not do

- Pay commission, change a statement, a line or a deal, or write to the payee.
- Work out a total, an amount, a percentage or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run in its chat form. The work is a draft for a person. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.

## Build it

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Code step finds the case in the message, a Tool step reads it, a Code step checks the read, a Tool step saves the draft and a Code step writes the reply. There is no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_commission_statement_check` in Studio, Tool approval policies.
4. The reply must keep its shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft commission statement check. For the sales director. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Line or check cell is never a dash), and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster.

- **Where staff start it.** In Work Room, Automations, as "Commission Statement Check".
- **The form.** One field, "Commission statement": the statement's id.
- **What a run does.** It takes the message "Check commission statement {{statement_id}}." with the field filled in. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** Nothing else: a person starts it by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CMS-2501`: every line agrees; a deal of exactly USD 50,000.00 earns 5.0% (must not fire). Proposal: for the sales director, the statement agrees with the plan.
- `CMS-2502`: a line that differs from the plan. Proposal: back to the sales coordinator, the statement differs from the plan.
- `CMS-2503`: a deal missing from the statement. Proposal: back to the sales coordinator, the statement differs from the plan.
- `CMS-2504`: a statement last changed by its own payee: a control point. Proposal: for the sales director, a control point first.
- `CMS-2505`: a deal split with another owner: the rules are silent. Proposal: for the sales director, the rules do not cover it.
- `CMS-2599`: the system answers 404: "No commission statement with id CMS-2599. The sales system holds no commission statement with that id. Nothing else was looked up and nothing was saved."

Everyone and everything in the simulated company is simulated. The step test [`test_workflow_steps_sales_commission_statement_check.py`](../../../demo-company/tests/test_workflow_steps_sales_commission_statement_check.py) holds the workflow form to every case above.

## Where it stops for a person

The sales director decides, and the sales coordinator corrects a statement. The agent prepares the work, decides nothing, judges no one and changes nothing but its own draft.
