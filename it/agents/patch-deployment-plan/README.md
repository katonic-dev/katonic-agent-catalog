# Patch Deployment Plan

Reads a security update on device management's list against the patch rules IT-PD-1 to IT-PD-5 and prepares the ring-by-ring plan, one row for each rule, so that the end-user computing engineer decides the roll-out from a complete picture: the devices of the pilot, early and broad rings and the day each ring is set for in the daily end-user devices window, whether a critical update reaches every ring within 7 days, the devices of a ring that have not taken the update once its last day has passed, by who holds them, and the exception of each device held back, each with the sentence of the company's assets system. It sends out no update and ranks none.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The assets system, when device management lists a new security update |
| How people meet it | Work Room, Automations, with the form; the end-user computing engineer reads the result |
| Reads from | The company's assets system: the update as listed, the deployment rings and their devices, the window, and the exceptions of the devices held back, with the system's measure of each rule, in one read |
| Changes | Saves a draft patch deployment plan. The update, the rings and the devices are unchanged; no update is sent out, no ring or day is changed and no exception is approved. |

## What it does

- Reads the security update, every time. One read gives the update as listed (the kinds of device that take it, whether it is critical, the day it was released, the day each ring is set for, the devices that have not taken it and the devices held back) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, IT-PD-1 to IT-PD-5, with the system's sentence and its standing as the mark: met, not met, does not apply or rules silent. It works out no day and no count of devices of its own.
- Marks a ring set for exactly the last day its rule gives as in time, with the system's sentence that says so.
- Marks a ring as not met where its last day has passed and a device of it has not taken the update, and names each such device with who holds it.
- Marks a critical update as not met where a ring is set for later than 7 days after the release, even where the ring's own rule is met.
- Marks a device held back with no exception that stands as not met, and names the exception of each device that holds one.
- Marks an update no device of the pilot ring takes as a case the rules hold nothing for.
- Saves the patch deployment plan as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send out an update, or change a ring or the day it is set for.
- Approve an exception for a device held back.
- Rank an update, or say how severe it is.
- Tell a device's holder anything.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the assets system's fields and sentences.
- The company's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft patch deployment plan. For the end-user computing engineer. Not issued.", a five-column table (#, Rule, What the plan shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Patch Deployment Plan".
- **The form.** One field, "Security update": the security update's id.
- **What else starts it.** A webhook. When device management lists a new security update in the assets system, the arrival `update-released` calls the workflow's webhook with the security update's id. On the simulated company, `POST /admin/simulate/update-released` makes one arrive, numbered from `UPD-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `UPD-8401`: The desktop OS security update, with the pilot ring set for exactly 3 days after the release: every rule that applies met. Proposal: for the end-user computing engineer, roll the update out as planned.
- `UPD-8402`: The critical phone OS update, with the broad ring set 12 days after the release: IT-PD-3 met and IT-PD-4 not met. Proposal: for the end-user computing engineer, put the plan right before the update goes further.
- `UPD-8403`: The web browser security update, six days after its release, with two laptops of the pilot ring that have not taken it: IT-PD-1 not met. Proposal: for the end-user computing engineer, put the plan right before the update goes further.
- `UPD-8404`: The tablet OS security update, which no device of the pilot ring takes: IT-PD-1 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `UPD-8405`: The office and email suite security update, with two laptops held back and an exception for only one: IT-PD-5 not met. Proposal: for the end-user computing engineer, put the plan right before the update goes further.
- `UPD-8406`: The critical device management agent update, with the broad ring set for exactly 7 days after the release and one tablet held back with an exception: every rule met. Proposal: for the end-user computing engineer, roll the update out as planned.
- `UPD-8499`: the system holds no such security update. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The end-user computing engineer decides the roll-out. The IT compliance lead decides each exception. The IT manager decides where the patch rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
