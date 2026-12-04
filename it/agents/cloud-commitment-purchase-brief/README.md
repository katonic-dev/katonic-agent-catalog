# Cloud Commitment Purchase Brief

Reads a commitment proposal, capacity of one size in one cloud account to buy ahead for 12 months, against the commitment rules IT-CM-1 to IT-CM-5, one row for each rule, so that the IT finance manager decides from a complete picture: which resources of the size are steady use, which the rightsizing list leaves out, what the commitments held already cover, what the units left would cost against the price list, when the commitment breaks even, and who approves it, each with the sentence of the company's cloud system. It buys nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The cloud system, when a commitment proposal is raised for a size in a cloud account |
| How people meet it | Work Room, Automations, with the form; the IT finance manager reads the result |
| Reads from | The company's cloud system: the proposal as raised, the resources of the size with their use, the commitments held and the price list, with the units to commit, the cost and the system's measure of each rule, in one read |
| Changes | Saves a draft commitment purchase brief. The proposal, the commitments held and the resources are unchanged; nothing is bought, renewed or cancelled and no one is told. |

## What it does

- Reads the commitment proposal, every time. One read gives the proposal as raised (the cloud account, the size, the term and the resources of the size the account runs) and what the system worked out: the resources counted as steady use, the units under a commitment held, the units to commit, the cost, the saving and the break-even, and one standing and one sentence for each rule.
- Writes one row for each rule, IT-CM-1 to IT-CM-5, with the system's sentence and its standing as the mark: in order, not counted, nothing to commit, for the chief financial officer or rules silent. It works out no count, no cost and no break-even of its own.
- Counts a resource that has run for exactly 90 days as steady use, and a commitment that ends in exactly 30 days as ended, each with the system's sentence that says so.
- Leaves out a resource on the rightsizing list, and names it.
- Takes off the units of a commitment the account holds for the size.
- Marks a commitment of USD 10,000 or more as for the chief financial officer.
- Marks an account that holds more units than its steady use as a case the rules hold nothing for.
- Saves the commitment purchase brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Buy, renew or cancel a commitment.
- Forecast use, or say the use will last.
- Resize or shut down a resource.
- Work out a count or a cost of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the cloud system's fields and sentences.
- The company's cloud system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft commitment purchase brief. For the IT finance manager. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Cloud Commitment Purchase Brief".
- **The form.** One field, "Commitment proposal": the commitment proposal's id.
- **What else starts it.** A webhook. When the cloud system raises a commitment proposal for a size in a cloud account, the arrival `commitment-proposal` calls the workflow's webhook with the commitment proposal's id. On the simulated company, `POST /admin/simulate/commitment-proposal` makes one arrive, numbered from `CCP-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CCP-8603`: One vm-16x64 in the data platform account, where the commitment held ends in exactly 30 days: every rule in order. Proposal: for the IT finance manager, approve the commitment proposed.
- `CCP-8601`: Two db-8x64 in the production account, one of them on the rightsizing list: one unit to commit. Proposal: for the IT finance manager, approve the commitment proposed.
- `CCP-8602`: One db-16x128 in the data platform account, at USD 11,675.33 for the 12 months: for the chief financial officer as well. Proposal: for the IT finance manager and the chief financial officer, approve the commitment proposed.
- `CCP-8604`: One db-4x32 in the data platform account, running for exactly 90 days and on the rightsizing list: nothing to commit. Proposal: for the IT finance manager, nothing to commit.
- `CCP-8605`: Two vm-4x16 in the staging account, one of them running for 13 days: one unit to commit. Proposal: for the IT finance manager, approve the commitment proposed.
- `CCP-8606`: Two vm-8x32 in the production account, both on the rightsizing list, with a commitment held for 2 units: IT-CM-3 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `CCP-8607`: One vm-16x64 in the development account, already under a commitment that ends in 31 days: nothing to commit. Proposal: for the IT finance manager, nothing to commit.
- `CCP-8699`: the system holds no such commitment proposal. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The IT finance manager decides whether the commitment is bought. The chief financial officer approves one of USD 10,000 or more as well, and the IT manager decides where the commitment rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
