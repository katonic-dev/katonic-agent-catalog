# NDA Review

For an NDA received from a counterparty, sets out everything commercial counsel needs to decide on it: each term the company's legal playbook requires, present or missing; each term the NDA gives against its playbook position, as standard, fallback or beyond the fallback; each clause on a topic the playbook does not hold; and whether the counterparty is the other side of an open matter of the company, each with the legal system's sentence. For each term that is not standard it gives the playbook's standard wording as a draft reply. A counterparty in an open matter is named as a control point in a row of its own, as the record that holds it, accusing no one. It accepts no term, signs nothing and sends nothing. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An NDA received for review (the company's arrival `nda-received`), or the NDA handed to the desk |
| How people meet it | NDAs: the Legal contracts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the NDA as received, its clauses and any cover schedule, the playbook's NDA positions LPB-1 to LPB-6, the open matters, and the system's measure of each row with the reply points, in one read |
| Changes | Saves a draft review on the NDA. The draft accepts no term and sends no reply |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the NDA, every time. One read gives the NDA as received (the counterparty and its country, who asked for it and when, its purpose, whether it is mutual, the entity it binds, each clause with its topic and figures, and any cover schedule) and what the system worked out: a standing and a sentence for each row, the reply points, and the open matters naming the counterparty.
- Writes one row for each measure, in the rules' order, with the system's sentence and its standing as the mark: present, missing, standard, fallback, beyond the fallback, nothing found, control point, disagree or rules silent. It judges no row again and works out no period.
- Marks a period of exactly 3 years and a return within exactly 30 days standard, and a period of exactly 5 years and mutual non-solicitation of exactly 12 months fallback, with the system's sentence.
- Names each term the playbook requires that no clause gives, a row each.
- Where a clause and the cover schedule give a different period, gives the position each way and chooses neither.
- Where a clause is on a topic the playbook does not hold, marks it rules silent.
- Names a counterparty that is the other side of an open matter in the row of the open matters check, marked control point, and names no motive.
- Gives the playbook's standard wording for each term that is not standard, under the heading "Draft reply to" the counterparty, "Not sent."
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the NDA follows the playbook; fallback positions to decide; positions beyond the fallback, for the general counsel; required terms missing; a control point first; the records disagree; or the playbook does not cover it.

## What it does not do

- Accept or refuse a term, sign an NDA or send a reply to a counterparty.
- Give legal advice as final, or say what the law of any place requires.
- Work out a period or a count of its own, or mark a row by its own reading.
- Judge a person or a company, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for commercial counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of an NDA already gives the playbook positions, the open matters and the rules measured, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal contracts desk, which sends the NDA's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the NDA, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_nda_review` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft NDA review. For commercial counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Term or check cell is never a dash) with one row for each measure, the draft reply where the system gives reply points, and a last line that starts "Proposal:".
4. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "NDA Review".
- **The form.** One field, "NDA", the NDA's id.
- **What a run does.** It takes the message "Review NDA" with the NDA's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `nda-received`, which adds an NDA from NDA-9670 upward, an NDA that follows the playbook and one with fallback positions in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `NDA-9601`: Pennock Agritech, exactly 3 years and exactly 30 days. Proposal: the NDA follows the playbook.
- `NDA-9602`: Ostley Hydraulics, exactly 5 years, the law of Ostrenia and mutual non-solicitation of exactly 12 months, with three reply points. Proposal: fallback positions to decide.
- `NDA-9603`: Gorringe Construction, no end, 10 days to return, a residuals clause and liquidated damages. Proposal: positions beyond the fallback, for the general counsel.
- `NDA-9604`: Vellacott Engineering, the other side of the open matter MAT-4403: a control point. Proposal: a control point first.
- `NDA-9605`: Harbridge Coatings, 2 years by clause 3 and 4 years by the cover schedule. Proposal: the records disagree.
- `NDA-9606`: Tolverne Robotics, with an export control clause the playbook does not hold. Proposal: the playbook does not cover it.
- `NDA-9607`: Quillan Composites, no return or destruction and no governing law. Proposal: required terms missing.
- `NDA-9699`: the system holds no such NDA. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented, and no law named here is a real one.

## Where it stops for a person

Commercial counsel decides each position, accepts or refuses it on the NDA's record and sends the reply; the general counsel decides each position beyond the fallback. Commercial counsel settles records that disagree, decides a clause the playbook does not hold, and looks at an NDA from the other side of an open matter before anything else. The agent decides nothing, judges no one and changes nothing.
