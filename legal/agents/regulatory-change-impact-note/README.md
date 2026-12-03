# Regulatory Change Impact Note

For one rule change logged by the legal team, sets out when it comes into force (within 90 days, later, or already in force), each policy of the register it touches by a shared topic with the sections that touch it, its owner and its next review, and each section no policy covers, as the legal system works them out. It prepares the regulatory change note for the general counsel, who decides. It changes no policy and does not say whether the company complies. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, started by hand |
| What starts it | The general counsel or the legal operations lead, by hand, for one rule change logged |
| How people meet it | The Legal front door desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the rule change with its regulator, its sections and their topics and its in-force date, and the policy register with each policy's topics, owner and next review date, and the system's measure of each row, in one read |
| Changes | Saves a draft regulatory change note. The draft changes nothing else |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the case, every time, in one read, with every rule (RG-1 to RG-7) measured.
- Writes one row for each measure, in the rules' order: the in-force date first, then one row for each policy touched, in the register's order, then one row for each section no policy covers, then one row for each section whose topic is not on the list. The mark is the system's standing: within 90 days, later, in force, not recorded, touched, no policy, rules silent. It judges no row again and counts no days.
- An in-force date exactly 90 days ahead is within 90 days, and 91 days ahead is later. The row gives the system's sentence that says so.
- Each policy that shares a topic with a section takes a row marked touched, with the sections, the owner and the next review date as the system gives them.
- A section whose topic is on the list and that no policy covers takes a row of its own, marked no policy.
- An in-force date not recorded is marked not recorded. A section whose topic is not on the list is marked rules silent. Each is named in the summary to settle first.
- Saves the regulatory change note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the general counsel, the rules do not cover it; for the general counsel, a record is incomplete; for the general counsel, a topic no policy covers; for the general counsel, in force within 90 days; for the general counsel, policies to review; for the general counsel, no policy touched.

## What it does not do

- Change a policy, or say whether the company complies.
- Give legal advice as final, or say what the law of any place requires.
- Count days or work out a figure of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The regulatory change note is a draft for the general counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal front door desk, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the case, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_regulatory_change_note` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft regulatory change note. For the general counsel. Not issued.", a five-column table with its rule line under the header, and a last line that starts "Proposal:".
4. The eight tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RGC-5401`: two policies touched, in force in 213 days. Proposal: policies to review.
- `RGC-5402`: in force exactly 90 days ahead, the edge. Proposal: in force within 90 days.
- `RGC-5403`: a section no policy covers. Proposal: a topic no policy covers.
- `RGC-5404`: no in-force date recorded. Proposal: a record is incomplete.
- `RGC-5405`: a section whose topic is not on the list. Proposal: the rules do not cover it.
- `RGC-5499`: the system holds no such rule change. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The general counsel decides what changes and who changes it. The general counsel settles every row marked not recorded or rules silent before deciding. The agent decides nothing, judges no one and changes nothing but its draft.
