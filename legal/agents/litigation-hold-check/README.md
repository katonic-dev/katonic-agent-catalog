# Litigation Hold Check

For one legal hold notice, sets out each custodian on the matter's custodian list: whether the notice was sent to them, and whether they acknowledged it within 7 calendar days, as the legal system works it out. A matter with no custodian list on record cannot be checked. It prepares the litigation hold check for disputes counsel, who decides. It sends no hold notice or reminder, chases no custodian and releases no hold. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, started by hand |
| What starts it | Disputes counsel or the legal operations lead, by hand, for one hold notice |
| How people meet it | The Matters desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the hold notice with its matter, the day it was issued, what it covers, the matter's custodian list and to whom it was sent, with each acknowledgement, and the system's measure of each row, in one read |
| Changes | Saves a draft litigation hold check. The draft changes nothing else |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the case, every time, in one read, with every rule (LH-1 to LH-5) measured.
- Writes one row for each measure, in the rules' order: one row for each custodian on the matter's custodian list, in the order of the list, or one row for the custodian list where none is on record. The mark is the system's standing: acknowledged, awaiting, not acknowledged, not notified, not recorded. It judges no row again and counts no days.
- A custodian sent the notice exactly 7 days ago with no acknowledgement is awaiting, not late. The row gives the system's sentence that says so.
- A custodian on the list who was not sent the notice is marked not notified.
- Where the matter has no custodian list on record, the one row is marked not recorded: who must be sent the notice cannot be told. It makes up no list.
- Saves the litigation hold check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for disputes counsel, the custodian list is not on record; for disputes counsel, custodians not notified; for disputes counsel, acknowledgements to chase; for disputes counsel, acknowledgements awaited; for disputes counsel, every custodian has acknowledged.

## What it does not do

- Send a hold notice or a reminder, chase a custodian, or release a hold.
- Give legal advice as final, or say what the law of any place requires.
- Count days or work out a figure of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The litigation hold check is a draft for disputes counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form the tests try, a model for the Reasoning tier.
- The Matters desk, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the case, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_litigation_hold_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft litigation hold check. For disputes counsel. Not issued.", a five-column table with its rule line under the header, and a last line that starts "Proposal:".
4. The eight tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LHN-5201`: every custodian acknowledged. Proposal: every custodian has acknowledged.
- `LHN-5202`: a custodian on the list who was not sent the notice. Proposal: custodians not notified.
- `LHN-5203`: a custodian with no acknowledgement after 14 days. Proposal: acknowledgements to chase.
- `LHN-5204`: a custodian sent the notice exactly 7 days ago, the edge. Proposal: acknowledgements awaited.
- `LHN-5205`: a matter with no custodian list on record. Proposal: the custodian list is not on record.
- `LHN-5299`: the system holds no such hold notice. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

Disputes counsel decides whom to chase and whether the hold is complete. Disputes counsel settles every row marked not recorded or rules silent before deciding. The agent decides nothing, judges no one and changes nothing but its draft.
