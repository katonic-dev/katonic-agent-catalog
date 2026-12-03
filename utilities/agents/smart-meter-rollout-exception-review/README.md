# Smart Meter Rollout Exception Review

For a weekly batch of the smart meter rollout, reads the installations that failed, groups them by the cause the installer recorded and lists the revisits needed with what each needs, so that the rollout manager sees at once what to book: an appointment, safety work first, or an aerial kit. The cause, the rule and the revisit come from the utility's meter data system. It books no revisit and contacts no customer.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A rollout batch being closed at the end of its week, or a member of the rollout team |
| How people meet it | Work Room, Automations, or a call from the meter data system |
| Reads from | The utility's meter data system: the batch with each failed installation measured and grouped by cause, in one read |
| Changes | Saves a draft exception review. The draft books no revisit and leaves the batch as it was |

## What it does

- Reads the batch, every time. One read gives the batch as closed (the area, the installer, the week, the installations planned and completed, and each failed installation with its premises, its existing meter, the cause the installer recorded and the installer's note) and, for each failed installation, the rollout rule its cause falls under, whether a revisit is needed and what it needs.
- Writes one row for each failed installation, grouped by cause in the order of the rules SM-1 to SM-5. The mark is the system's standing: revisit, no revisit or cannot be told. Where no installation failed, writes one row for the batch.
- Lists the revisits with what each needs, and says that a customer who refused stays on the existing meter and is referred to the customer team.
- Where the installer recorded no cause, says whether a revisit is needed cannot be told and names the installation as the record to settle first.
- Saves the review as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Book or cancel a revisit, change a meter or a premises record, or contact a customer.
- Guess a cause the installer did not record, or argue with a customer's refusal.

## What you set up

- No model: the workflow has no model step.
- The utility's meter data system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `SMB-7101`, Orchard Gate and Tallowby Down: all 36 installations completed. Proposal: no revisit needed.
- `SMB-7102`, Mill Cross: SMJ-71021 and SMJ-71022 no access (an appointment), SMJ-71023 no signal (an external aerial kit). Proposal: revisits to book.
- `SMB-7103`, Quay Terrace and Saltings Road: SMJ-71031 unsafe meter position (made safe first), SMJ-71032 customer refused (no revisit). Proposal: revisits to book.
- `SMB-7104`, Tanner Row: SMJ-71042 has no cause recorded. Proposal: a record to settle first.
- `SMB-7199`: the system holds no such batch. The run ends at its read, and nothing is saved.

Everyone and everything in the simulated utility is simulated.

## Where it stops for a person

The rollout manager decides which revisits are booked and when, and has the installer record a missing cause. The agent decides nothing and changes nothing.
