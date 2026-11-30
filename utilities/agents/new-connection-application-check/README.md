# New Connection Application Check

Sets an application for a new electricity connection against the utility's connection checklist, one row for each item, so that the connections engineer sees at once where the application stands: the documents, the load asked against the headroom of the transformer that would supply it, and whether the premises is already connected, each with the measure the utility's network system works out. It approves nothing and quotes no charge.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An application for a new connection arriving, or handed to the desk |
| How people meet it | An application: the Assets and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's network system: the application with the supplying transformer, the usage points at the address and the system's measure of each of the six checklist items, in one read |
| Changes | Saves a draft check. The draft leaves the status of the application and the network model as they were |
| State | Built as a workflow of fixed steps on a development cluster on 1 December 2026 and published. Passes every test the workflow answers five runs in a row; not yet started from Automations or by its trigger |

## What it does

- Reads the application, every time. One read gives the application as received (the applicant, the premises, the address, the load asked in kVA, the transformer named to supply it, the documents supplied and what the applicant says) and what the system worked out: the transformer's rating, peak load and headroom, every usage point the network model holds at the same address, and a standing and a sentence for each checklist item.
- Writes six rows, CL-1 to CL-6, each with the system's sentence and its standing as the mark: met, not met, not stated or disagree. It judges no item again.
- Gives the load against the headroom with the system's figures, the headroom left or the kVA over. A load exactly equal to the headroom fits.
- Measures each application against the transformer's recorded peak load alone, never taking off the load of another application that names the same transformer.
- Where the application asks for a new connection and the network model already holds an electricity usage point at the address, shows both and chooses neither. A usage point of another service there does not count.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the connections engineer, complete; a network study is needed; or back to the applicant.

## What it does not do

- Approve or refuse a connection, or quote or estimate a charge.
- Change the application, its status or the network model.
- Work out a headroom of its own, or mark an item by its own reading.
- Fill in a document, a load or a transformer the application does not hold.
- Guarantee the same words on every run. The check is a draft for the connections engineer. Run the tests on your own model before you rely on it.

## What you set up

- No model: the workflow has no model step.
- The utility's network system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The application's read already gives each item's title, the transformer and the usage points at the address, so the agent reads neither the checklist nor the network model apart.
- The Assets and compliance desk, which sends the application's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the utility's read gives every finding, figure and sentence the reply needs, and code writes the reply. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `NC-8101`: a house at 52 Orchard Gate, 15 kVA from `TX-651` (headroom 149 kVA), all four documents. Every item met. Proposal: for the connections engineer, complete.
- `NC-8102`: an electric vehicle charging hub at Chandlers Walk car park, 250 kVA from `TX-612` (headroom 80 kVA): CL-5 not met, over by 170 kVA. Proposal: for the connections engineer, a network study is needed.
- `NC-8103`: a shop at 14 Weir Lane with no electrical contractor's certificate: CL-4 not met. Proposal: back to the applicant.
- `NC-8104`: a house at 11 Brook End, asked as a new connection, where the model holds the electricity usage point `UP-4116`: CL-6 disagree. The water usage point `UP-4127` there does not count. Proposal: back to the applicant.
- `NC-8105`: a workshop at Unit 3, Brook End Yard, 114 kVA from `TX-653` (headroom 114 kVA): exactly on the limit, so it fits, and the 20 kVA of `NC-8104` on the same transformer is not taken off. Proposal: for the connections engineer, complete.
- `NC-8199`: the system holds no such application. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented.

## Where it stops for a person

The connections engineer decides on the application and settles a disagreement with the applicant. A load over the headroom goes to a network study. The agent decides nothing and changes nothing.
