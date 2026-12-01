# Contract Markup

For a customer's markup of the company's standard terms of supply, sets out everything commercial counsel needs to decide on it: which clauses are unchanged and which are changed, deleted or added; each change against its playbook position, as wording changed, standard, fallback or beyond the fallback, with the legal system's figure; and the playbook's standard wording as a draft reply for each change not within the standard. A change the customer's own list of changes does not name is a control point in a row of its own, as the record that holds it, accusing no one. It agrees no clause and sends nothing. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A markup received from a customer (the company's arrival `markup-received`), or the markup handed to the desk |
| How people meet it | Markups: the Legal contracts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the markup with its agreement, customer, entity and yearly value by the record and by any pricing schedule, each clause beside the template's, the playbook's positions LPB-7 to LPB-12, and the system's measure of each row with the reply points, in one read |
| Changes | Saves a draft review on the markup. The draft agrees no clause and sends no reply |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the markup, every time. One read gives the markup as received (the agreement, the customer, the contracting entity, the yearly value by the record and any pricing schedule, the template version, who sent it and when, the clauses the customer lists as changed, and each clause beside the template's) and what the system worked out: each clause's status, a standing and a sentence for each row, and the reply points.
- Writes one row for each measure, in the rules' order: the unchanged clauses first, then each clause changed, deleted or added in number order, an unmarked change's control point right after its clause. The mark is the system's standing: unchanged, wording changed, standard, fallback, beyond the fallback, control point, disagree or rules silent. It judges no row again and works out no percentage.
- Marks a liability cap equal to the yearly value standard, and a cap of exactly 150.0%, payment within exactly 45 days and a warranty of exactly 24 months fallback, with the system's sentence. A deleted cap is no cap.
- Where the agreement's record and its pricing schedule give a different yearly value, gives the cap each way and chooses neither.
- Where a clause is added on a topic the playbook does not hold, marks it rules silent.
- Names a change the customer's list does not name, marked control point, and names no motive.
- Gives the playbook's standard wording for each change marked fallback or beyond the fallback, under the heading "Draft reply to" the customer, "Not sent."
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the changes are within the playbook; fallback positions to decide; positions beyond the fallback, for the general counsel; a control point first; the records disagree; or the playbook does not cover it.

## What it does not do

- Agree or refuse a clause, agree a redline with a customer or send a reply.
- Give legal advice as final, or say what the law of any place requires.
- Work out a percentage or a count of its own, or mark a row by its own reading.
- Judge a person or a company, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for commercial counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a markup already gives the playbook positions and the rules measured, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal contracts desk, which sends the markup's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the markup, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_markup_review` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft markup review. For commercial counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Clause cell is never a dash) with one row for each measure, the draft reply where the system gives reply points, and a last line that starts "Proposal:".
4. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Contract Markup".
- **The form.** One field, "Markup", the markup's id.
- **What a run does.** It takes the message "Review the markup" with the markup's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `markup-received`, which adds an agreement from AGR-9770 and its markup from MKP-9720 upward, a wording change only and payment within 45 days in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `MKP-9701`: Brightwell Plumbing Merchants, a delivery wording change and a cap of exactly 100.0% of the yearly value. Proposal: the changes are within the playbook.
- `MKP-9702`: Fallowfield Mechanical, payment within exactly 45 days and a warranty of exactly 24 months, with two reply points. Proposal: fallback positions to decide.
- `MKP-9703`: Inchbrook Shipyard Services, late delivery damages of 10.0%, the cap deleted and the law of Ostrenia. Proposal: positions beyond the fallback, for the general counsel.
- `MKP-9704`: Jessop and Wray Builders, clause 9 changed and not on the customer's list: a control point. Proposal: a control point first.
- `MKP-9705`: Nantwell Engineering, a cap of 150.0% by the agreement's record and 180.0% by the pricing schedule. Proposal: the records disagree.
- `MKP-9706`: Stavely Rail Depots, an added carbon reporting clause the playbook does not hold. Proposal: the playbook does not cover it.
- `MKP-9749`: the system holds no such markup. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented, and no law named here is a real one.

## Where it stops for a person

Commercial counsel decides each change on the markup's record and sends the reply; the general counsel decides each position beyond the fallback. Commercial counsel settles records that disagree, decides an added clause the playbook does not hold, and looks at a change the customer did not list before anything else. The agent decides nothing, judges no one and changes nothing.
