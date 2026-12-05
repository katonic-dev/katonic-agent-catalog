# Public Contract Notice Draft

For one contract the authority has awarded and signed, drafts the contract details notice: every field the authority's notice rules CN-1 to CN-9 require, from the award, the contract and the registry, with the fields still missing and the day the notice is due, so that the procurement officer publishes one checked notice. It never publishes the notice.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The procurement officer asking for the contract details notice of an award |
| How people meet it | The grants and procurement desk, or Work Room, Automations, with the form |
| Reads from | The authority's procurement system: a contract award as the fields of its notice, in one read |
| Changes | Saves a draft notice draft. Nothing is published and neither the award nor the contract changes. |

## What it does

- Reads the award as its notice, every time, in one read.
- Writes one row for each notice rule CN-1 to CN-9 with the system's sentence and standing.
- Marks a field the team did not record as missing, and fills in nothing.
- Where the value as awarded and as signed differ, shows both and chooses neither.
- Gives the day the notice is due, or how many days it is overdue.
- Saves the notice as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the procurement officer.

## What it does not do

- Publish the notice.
- Fill in a field the records do not hold.
- Change the award or the contract.

## What you set up

- No model: the workflow has no model step.
- The authority's procurement system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_contract_notice_draft`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Public Contract Notice Draft". One field, "Contract award": the award's id, such as AWD-9401.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft contract details notice. For the procurement officer. Not published.", a five-column table (the first column is # and the second is called Notice field) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A contract award the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `AWD-9401`: every field the notice rules need is recorded; the notice is due by 24 Dec 2026.
- `AWD-9402`: neither the number of bids nor whether the supplier is a small or medium business was recorded.
- `AWD-9403`: the contract was signed at USD 104,500.00 and awarded at USD 98,000.00.
- `AWD-9404`: the contract was signed on 20 Oct 2026 and the notice, due by 19 Nov 2026, is 11 days overdue.
- `AWD-9499`: the system holds no such contract award. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The procurement officer settles any value that disagrees, completes each missing field, checks the notice and publishes it. The agent decides nothing and changes nothing.
