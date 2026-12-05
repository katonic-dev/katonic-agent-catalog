# Territory Coverage Check

Each Monday, once for each territory, or for one territory by hand, checks every account the territory holds against its owner and its last activity: an account with no owner, and one with no activity in more than 90 days or none at all, as the sales system works them out. An account its owner assigned to themselves in the last 90 days is a control point, accusing no one. It prepares the check for the sales director. It assigns no account and contacts no one.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Monday at 07:00, once for each territory, or a member of the sales team by hand, for one territory |
| How people meet it | Work Room, Automations, with the form, and a clock |
| Reads from | The company's sales system: the territory with its manager, every account it holds with its owner, its owner history and its last activity, and the system's measure of each account, in one read |
| Changes | Saves a draft coverage check on the territory. The draft assigns no account and changes nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the territory, every time. One read gives the record as held and what the sales system worked out: one row for each measure with a rule, a standing and a sentence, a sentence that lists the rows by standing, and the proposal the rules give.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: covered, no owner, no activity, control point, rules silent. It works out no figure and judges no row again.
- An account whose last activity is exactly 90 days before the company's date is covered: the system's sentence says so.
- Names each control point in a row of its own, as the records that hold it, and names no person as to blame and no motive.
- Where the rules hold nothing on a case, gives the system's sentence that says so, marks the row rules silent and chooses no way.
- Saves the work as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the sales director, the rules do not cover it; for the sales director, a control point first; for the sales director, accounts to assign or contact; for the sales director, every account is covered.

## What it does not do

- Assign an account, change an owner, contact anyone or record an activity.
- Work out a total, an amount, a percentage or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run in its chat form. The work is a draft for a person. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.

## Build it

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Code step finds the case in the message, a Tool step reads it, a Code step checks the read, a Tool step saves the draft and a Code step writes the reply. There is no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_territory_coverage_check` in Studio, Tool approval policies.
4. The reply must keep its shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft territory coverage check. For the sales director. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Account cell is never a dash), and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster.

- **Where staff start it.** In Work Room, Automations, as "Territory Coverage Check".
- **The form.** One field, "Territory": the territory's id.
- **What a run does.** It takes the message "Check the coverage of territory {{territory_id}}." with the field filled in. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** Every Monday at 07:00, once for each of the five territories (TER-2601 to TER-2605). Each schedule carries its territory's id as the value of the form's field. The check is for the company's date, so the run needs no date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `TER-2601`: every account covered; one exactly 90 days since its last activity (must not fire). Proposal: for the sales director, every account is covered.
- `TER-2602`: an account with no owner. Proposal: for the sales director, accounts to assign or contact.
- `TER-2603`: no activity in 91 days, and none at all. Proposal: for the sales director, accounts to assign or contact.
- `TER-2604`: an account its owner assigned to themselves: a control point. Proposal: for the sales director, a control point first.
- `TER-2605`: an account a partner looks after: the rules are silent. Proposal: for the sales director, the rules do not cover it.
- `TER-2699`: the system answers 404: "No territory with id TER-2699. The sales system holds no territory with that id. Nothing else was looked up and nothing was saved."

Everyone and everything in the simulated company is simulated. The step test [`test_workflow_steps_sales_territory_coverage_check.py`](../../../demo-company/tests/test_workflow_steps_sales_territory_coverage_check.py) holds the workflow form to every case above.

## Where it stops for a person

The sales director decides who takes an account. The agent prepares the work, decides nothing, judges no one and changes nothing but its own draft.
