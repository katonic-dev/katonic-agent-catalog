# Power of Attorney Check

For one power of attorney presented for an act, sets out whether the register of powers holds the entry it names, whether the power is in force on the date of the act (not expired, not revoked) and whether the act is of a kind the power covers, as the legal system works them out. It prepares the power of attorney check for corporate counsel, who decides. It lets no act go ahead under a power, signs nothing and grants or revokes no power. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, started by hand |
| What starts it | Corporate counsel or the paralegal, by hand, for one power of attorney presented |
| How people meet it | The Legal contracts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the power presented with its holder, entity, the act, the kind of act and the date of the act, and the register entry it names with the kinds of act it covers, its expiry and any revocation, and the system's measure of each row, in one read |
| Changes | Saves a draft power of attorney check. The draft changes nothing else |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the case, every time, in one read, with every rule (PA-1 to PA-6) measured.
- Writes one row for each measure, in the rules' order: the register entry, the power in force on the date of the act, and the scope. The mark is the system's standing: found, in force, expired, revoked, in scope, out of scope, not recorded. It judges no row again and counts no days.
- A power is in force to the end of its expiry date: an act on that very day is in force. The row gives the system's sentence that says so.
- An act after the expiry date is expired; a revocation recorded on or before the date of the act is revoked.
- A register entry the register does not hold cannot be checked: all three rows are marked not recorded. It makes up no entry.
- Saves the power of attorney check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for corporate counsel, the power is not on the register; for corporate counsel, the power is revoked; for corporate counsel, the power has expired; for corporate counsel, the act is outside the power; for corporate counsel, the power covers the act.

## What it does not do

- Let an act go ahead under a power, sign, or grant or revoke a power.
- Give legal advice as final, or say what the law of any place requires.
- Count days or work out a figure of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The power of attorney check is a draft for corporate counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal contracts desk, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the case, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_power_of_attorney_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft power of attorney check. For corporate counsel. Not issued.", a five-column table with its rule line under the header, and a last line that starts "Proposal:".
4. The eight tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `POA-5501`: an act on the expiry date itself, in force to the end of that day. Proposal: the power covers the act.
- `POA-5502`: a power that expired before the act. Proposal: the power has expired.
- `POA-5503`: a power revoked before the act. Proposal: the power is revoked.
- `POA-5504`: an act the power does not cover. Proposal: the act is outside the power.
- `POA-5505`: a register entry the register does not hold. Proposal: the power is not on the register.
- `POA-5599`: the system holds no such power of attorney. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

Corporate counsel decides whether the act may go ahead under the power. Corporate counsel settles every row marked not recorded or rules silent before deciding. The agent decides nothing, judges no one and changes nothing but its draft.
