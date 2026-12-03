# Contract Expiry and Notice Watch

For one term contract, or for every contract of the register on a given day, sets out the last day to give notice of non-renewal (the end date less the notice period), whether that day is within 90 days, has passed with no notice, or a notice is already given, and which contracts end without renewing, as the legal system works them out. It prepares the contract notice watch for commercial counsel, who decides. It sends no notice, renews or ends no contract and writes to no counterparty. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, scheduled |
| What starts it | A clock each working day at 07:30, for today, or commercial counsel by hand |
| How people meet it | The Legal contracts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the register of term contracts: each contract with its counterparty, entity, owner, end date, whether it renews automatically, the notice period and to whom notice goes, and any notice recorded as given, and the system's measure of each row, in one read |
| Changes | Saves a draft contract notice watch. The draft changes nothing else |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the case, every time, in one read, with every rule (CE-1 to CE-9) measured.
- Writes one row for each measure, in the rules' order: one row for each contract the watch read, in the order the system gives: for today, in the order of the last day to give notice or the end date, those with no date last. The mark is the system's standing: notice due, passed, expires, notice given, nothing due, not recorded. It judges no row again and counts no days.
- A last day to give notice exactly 90 days ahead is notice due, and 91 days ahead is nothing due. The row gives the system's sentence that says so.
- Where the last day to give notice is before today and no notice is recorded, the mark is passed and the system's sentence says the contract renews on its terms.
- A contract that does not renew and ends within 90 days is marked expires. No notice is needed: its owner plans for the end.
- A contract that renews with no end date or no notice period recorded is marked not recorded. It names it in the summary to settle first and gives no last day of its own.
- Saves the contract notice watch as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for commercial counsel, a record is incomplete; for commercial counsel, a notice day has passed; for commercial counsel, notices to send; for the contract owner, a contract expiring; for commercial counsel, no notice to send.

## What it does not do

- Send a notice, renew or end a contract, or write to a counterparty.
- Give legal advice as final, or say what the law of any place requires.
- Count days or work out a figure of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The contract notice watch is a draft for commercial counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal contracts desk, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the case, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_contract_notice_watch` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft contract notice watch. For commercial counsel. Not issued.", a five-column table with its rule line under the header, and a last line that starts "Proposal:".
4. The eleven tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LCT-5101`: the last day to give notice 30 days ahead. Proposal: notices to send.
- `LCT-5102`: the last day 91 days ahead, one day past the window. Proposal: no notice to send.
- `LCT-5103`: the last day exactly 90 days ahead, the edge. Proposal: notices to send.
- `LCT-5104`: the last day passed 14 days ago with no notice. Proposal: a notice day has passed.
- `LCT-5105`: a contract that ends without renewing in 51 days. Proposal: a contract expiring, for its owner.
- `LCT-5106`: notice already given. Proposal: no notice to send.
- `LCT-5107`: no notice period recorded. Proposal: a record is incomplete.
- `today`: every contract that needs a look, in date order, the one with no date last. Proposal: a record is incomplete.
- `LCT-5199`: the system holds no such term contract. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The contract's owner and commercial counsel decide whether notice goes out. Commercial counsel settles every row marked not recorded or rules silent before deciding. The agent decides nothing, judges no one and changes nothing but its draft.
