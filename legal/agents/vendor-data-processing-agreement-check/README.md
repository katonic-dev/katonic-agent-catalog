# Vendor Data Processing Agreement Check

For one set of data processing terms a vendor sent, sets out each of the company's required data clauses: whether the vendor's terms hold it under the same heading with the required words, hold other words, or leave it out, as the legal system works them out. Terms received without their clauses cannot be checked. It prepares the vendor data terms check for privacy counsel, who decides. It agrees or accepts no vendor's terms, sends no markup and writes to no vendor. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, started by hand |
| What starts it | Privacy counsel or the legal operations lead, by hand, for one set of vendor data terms received |
| How people meet it | The Legal contracts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the vendor's terms with the vendor, the services and each clause under its heading, and the company's required data clauses with their headings and words, and the system's measure of each row, in one read |
| Changes | Saves a draft vendor data terms check. The draft changes nothing else |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the case, every time, in one read, with every rule (DP-1 to DP-6) measured.
- Writes one row for each measure, in the rules' order: one row for each required data clause, in the order of the required clauses, or one row for the terms received where no clause was received. The mark is the system's standing: as required, altered, missing, not recorded. It judges no row again and counts no days.
- A vendor's clause answers a required clause by its heading, whatever its number: clauses in another order are as required. The words are compared as written.
- Where the vendor's clause holds other words, the row gives the required words and the vendor's words, as the system's sentence does. It judges neither.
- Terms received without their clauses cannot be checked: the one row is marked not recorded. It makes up no clause.
- Saves the vendor data terms check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for privacy counsel, the terms are not on record; for privacy counsel, required clauses missing; for privacy counsel, clauses altered; for privacy counsel, the terms hold every required clause.

## What it does not do

- Agree or accept a vendor's terms, send a markup, or write to a vendor.
- Give legal advice as final, or say what the law of any place requires.
- Count days or work out a figure of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The vendor data terms check is a draft for privacy counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal contracts desk, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the case, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_vendor_dpa_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft vendor data terms check. For privacy counsel. Not issued.", a five-column table with its rule line under the header, and a last line that starts "Proposal:".
4. The seven tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DPA-5601`: every required clause, in another order. Proposal: the terms hold every required clause.
- `DPA-5602`: the audit clause missing. Proposal: required clauses missing.
- `DPA-5603`: two clauses with other words. Proposal: clauses altered.
- `DPA-5604`: terms received without their clauses. Proposal: the terms are not on record.
- `DPA-5699`: the system holds no such set of vendor data terms. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

Privacy counsel decides whether the terms may be agreed. Privacy counsel settles every row marked not recorded or rules silent before deciding. The agent decides nothing, judges no one and changes nothing but its draft.
