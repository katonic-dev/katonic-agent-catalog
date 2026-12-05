# Reference Customer Check

Checks a request to use a reference customer when an account executive asks for one: the reference and the kind of use asked for, the customer's consent and whether it is in force and covers that use, the uses in the last 90 days, and who recorded the consent, as the sales system works them out. A reference used twice in the 90 days is overused; consent recorded by the person who now asks is a control point, accusing no one. It prepares the check for the sales operations manager. It asks no customer and arranges nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | An account executive or the sales operations manager, by hand, for one reference request |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The company's sales system: the request with the reference it names, the kind of use and who asked, the customer's consent and its uses, and the system's measure of each check, in one read |
| Changes | Saves a draft reference check on the request. The draft asks no customer and changes nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the request, every time. One read gives the record as held and what the sales system worked out: one row for each measure with a rule, a standing and a sentence, a sentence that lists the rows by standing, and the proposal the rules give.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: given, met, not met, within, overused, control point, rules silent. It works out no figure and judges no row again.
- A use exactly 90 days before the request's date counts, and one use held is within: the system's sentences say so.
- Names each control point in a row of its own, as the records that hold it, and names no person as to blame and no motive.
- Where the rules hold nothing on a case, gives the system's sentence that says so, marks the row rules silent and chooses no way.
- Saves the work as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the sales operations manager, the rules do not cover it; for the sales operations manager, a control point first; back to the requester, consent is not held for this use; for the sales operations manager, the reference is overused; for the sales operations manager, the reference may be asked.

## What it does not do

- Ask a customer, arrange a call, a visit or a case study, record or change a consent or write to anyone.
- Work out a total, an amount, a percentage or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run in its chat form. The work is a draft for a person. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.

## Build it

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Code step finds the case in the message, a Tool step reads it, a Code step checks the read, a Tool step saves the draft and a Code step writes the reply. There is no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_reference_check` in Studio, Tool approval policies.
4. The reply must keep its shape: a "Summary" heading whose last line starts "Saved:", the heading "Draft reference check. For the sales operations manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash), and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster.

- **Where staff start it.** In Work Room, Automations, as "Reference Customer Check".
- **The form.** One field, "Reference request": the request's id.
- **What a run does.** It takes the message "Check reference request {{request_id}}." with the field filled in. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** Nothing else: a person starts it by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RRQ-2701`: consent in force; one use, an older use not counted (must not fire). Proposal: for the sales operations manager, the reference may be asked.
- `RRQ-2702`: consent ended before the request. Proposal: back to the requester, consent is not held for this use.
- `RRQ-2703`: two uses in 90 days, one exactly 90 days before: overused. Proposal: for the sales operations manager, the reference is overused.
- `RRQ-2704`: consent recorded by the requester: a control point. Proposal: for the sales operations manager, a control point first.
- `RRQ-2705`: a consent that names no kind of use: the rules are silent. Proposal: for the sales operations manager, the rules do not cover it.
- `RRQ-2799`: the system answers 404: "No reference request with id RRQ-2799. The sales system holds no reference request with that id. Nothing else was looked up and nothing was saved."

Everyone and everything in the simulated company is simulated. The step test [`test_workflow_steps_sales_reference_customer_check.py`](../../../demo-company/tests/test_workflow_steps_sales_reference_customer_check.py) holds the workflow form to every case above.

## Where it stops for a person

The sales operations manager decides whether the reference is asked. The agent prepares the work, decides nothing, judges no one and changes nothing but its own draft.
