# Duplicate Record Check

For an account, sets out everything the sales operations manager needs to decide on a merge: each other account that may be the same company, by web domain, registration number and name, whether it is a duplicate or a possible duplicate, which record would survive a merge and what a merge would move, each with the company sales system's sentence. Two records that each hold an open opportunity with a different owner are named as a control point in a row of their own, as the records that hold them, accusing no one. It merges nothing and changes no record.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An account being created (the company's arrival `account-created`), or the account handed to the desk |
| How people meet it | Accounts: the Leads and accounts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the account, the other accounts with the same web domain, registration number or name, their open opportunities, the contacts, opportunities and activities a merge would move, and the system's measure of each, in one read |
| Changes | Saves a draft check on the account. The draft merges nothing and changes no record |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the account, every time. One read gives the account as held (its name, web domain, registration number, town, country, owner, created date and parent) and what the system worked out: each candidate with what it shares, the open opportunities on both records, and a standing and a sentence for each candidate, each control point, the survivor and the records to move.
- Writes one row for each candidate, a row of its own for each control point, then the survivor and the records to move, with the system's sentence and its standing as the mark: duplicate, possible duplicate, nothing found, met, does not apply, control point, disagree or rules silent. It judges no row again and counts nothing.
- Marks a candidate that shares the web domain or the registration number a duplicate, and one that shares the name only a possible duplicate.
- Gives the older record as the one that would survive, and the system's counts of the contacts, opportunities and activities a merge would move.
- Where two records share a web domain and give different registration numbers, gives both and chooses neither.
- Where a candidate is recorded as the parent or a subsidiary, marks it rules silent: the rules hold nothing on group companies.
- Names two records that each hold an open opportunity with a different owner in a row of their own, marked control point, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: merge as proposed; no duplicate found; possible duplicates to look at; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Merge two records, or change an account, a contact, an opportunity or an owner.
- Write to an owner or a customer.
- Compare names or count records of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the sales operations manager. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The duplicate read already gives the candidates, their opportunities and the counts a merge would move, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Leads and accounts desk, which sends the account's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the account, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_duplicate_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft duplicate check. For the sales operations manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Record or check cell is never a dash) with one row for each measure, and a last line that starts "Proposal:".
4. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Duplicate Record Check".
- **The form.** One field, "Account", the account's id.
- **What a run does.** It takes the message "Check account" with the account's id and "for duplicates." It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `account-created`, which adds an account from ACC-1270 upward: one with no candidate, and one sharing the domain and number of ACC-1201 and ACC-1211, in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `ACC-1201`: Pellworth Estates and ACC-1211 Pellworth Estates Ltd share the domain and number; ACC-1211, the older, survives. Proposal: merge as proposed.
- `ACC-1202`: Gallowhill Joinery, no candidate. Proposal: no duplicate found.
- `ACC-1203`: The Ruddock Group and ACC-1212 Ruddock share the name only. Proposal: possible duplicates to look at.
- `ACC-1204`: Hexworthy Marine and ACC-1213 each hold an open opportunity with a different owner: a control point. Proposal: a control point first.
- `ACC-1205`: Corvey Building Services and ACC-1214 share a domain and give different registration numbers. Proposal: the records disagree.
- `ACC-1206`: Linthorpe Care and its recorded parent ACC-1215. Proposal: the rules do not cover it.
- `ACC-1299`: the system holds no such account. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The sales operations manager decides on a merge and merges the records in the sales system, settles two registration numbers that disagree, looks at two open opportunities with two owners before a merge, and decides on group companies. The agent decides nothing, judges no one and changes nothing.
