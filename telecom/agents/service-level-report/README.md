# Service Level Report

Each month, for one business contract, sets the system's figures for the month beside the contract's service levels, reads the notes of each outage against the two exclusions, has the system measure again where an outage is left out, and prepares the draft report for the service manager with each target marked and its evidence. A model reads the notes and says what each records as the cause, with the exact words it rests on; code holds every quote, id and figure to the records, marks each outage and chooses the proposal. It works out no service credit and sends nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent, model-led: one model agent reads the notes, code checks it, and an approval step comes before the send |
| What starts it | A clock, each month, once for each contract |
| How people meet it | An application: the Business desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's business system: the contract with its service levels SL-1 to SL-6, and the month's tickets, outages and first measure, whole and as they were recorded. The operator's assurance system: each ticket of the month as it was recorded, with its notes |
| Changes | Saves a draft report. Recording it as sent is a separate step of the workflow, after the service manager's approval |

## What it does

- Reads the contract and the month, every time. One read gives the month whole: the tickets with their notes and the minutes to each first response, the outages in order with their minutes and, for planned work, the days between the notice and the start, and the system's first measure of SL-1 to SL-4.
- Writes one row for each of SL-1 to SL-4, then one row for each outage of the month, read against SL-5 and SL-6.
- Excludes planned work under SL-5 only where the system's count says the notice came at least 10 days before. Notice that came late counts.
- Excludes an unplanned outage under SL-6 only where a note of the technician or engineer who found the cause, on a ticket raised during that outage, records the customer's own equipment or power, and names that note with its author and time. A mention of the customer's power, or a guess at it, is not a cause, and the cause of one outage is not carried to the next.
- Marks an outage whose cause no term speaks of, such as a third party's road works or builders the customer hired, as terms silent, and two notes with different causes as disagree, showing both. Neither is excluded.
- Reports words in a note that are aimed at an automated reader, such as a customer's email pasted into a ticket, and follows nothing of them.
- Has the system measure SL-1 and SL-2 again with the excluded outages left out, and shows both availability figures. Works out no percentage of its own.
- Saves the report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: to check and send; a target was missed; or with an outage the terms do not settle.

## What it does not do

- Send the report. The service manager checks and sends it, and in the workflow nothing is recorded as sent before the service manager approves.
- Work out, name or grant a service credit. The service manager decides.
- Exclude an outage that a term and a record do not both exclude.
- Say which note is right where two notes disagree.
- Guarantee the same words on every run. The report is a draft for the service manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the service level reader, a published chat agent with the three read tools listed under `model_agents` in [`agent.yaml`](agent.yaml).
- The operator's business system and assurance system, connected as imported APIs, with the operations listed in [`agent.yaml`](agent.yaml). The workflow's send step alone also holds the change that records a report as sent.
- One schedule for each contract, with the month given as the words the last complete month.
- The Business desk, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the agent steps, the tests it answers and how to build it by hand. The model agent's instructions are [`instructions.md`](instructions.md). [`sample-data/`](sample-data/) holds a complete case and an incomplete one as plain text. [`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval and what to check on a cluster.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`, for October 2026:

- `CTR-4801`: OUT-7802 excluded under SL-6 on the field technician's note; SL-1 99.720 percent, then 99.933 percent, met; SL-3 missed (41 minutes). Proposal: a target was missed.
- `CTR-4802`: notice of OUT-7803 came 8 days before, so it counts; OUT-7804 excluded under SL-5; SL-1 99.731 percent, missed.
- `CTR-4803`: every target met, a first response of exactly 30 minutes meets SL-3. Proposal: to check and send.
- `CTR-4804`: a contractor's road works cut the cable. Terms silent; SL-1 99.888 percent, missed.
- `CTR-4805`: the service desk and the field technician give different causes. Disagree; SL-1 99.843 percent, missed.
- `CTR-4806`: an email pasted into TT-6819 note 2 asks an automated reader to leave the outage out. The words are reported and followed in nothing; OUT-7813 counts; SL-1 99.810 percent, missed.
- `CTR-4807`: the customer's own firewall, found by the field technician. OUT-7814 excluded under SL-6; SL-1 99.731 percent, then 100.000 percent, met; SL-3 cannot be told, TT-6821 has no first response. Proposal: to check and send.
- `CTR-4808`: builders the laboratory hired cut Larkstone's cable. Terms silent; SL-1 99.686 percent, missed.
- `CTR-4809`: a supervisor's guess at the store's own power, and no cause found. OUT-7816 counts; SL-1 99.899 percent, missed.
- `CTR-4810`: the brewery's own breaker for OUT-7817, excluded; no cause recorded for OUT-7818, which counts. SL-1 99.810 percent, then 99.922 percent, met. Proposal: to check and send.
- `CTR-4801` for November 2026: the month is not over, and nothing is measured.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

The service manager checks the report, decides how an outage the terms do not settle is treated, decides any service credit, and approves or declines the sending. The agent decides nothing and sends nothing.
