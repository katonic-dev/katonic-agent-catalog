# Trouble Ticket Enrichment

Sets out what the operator's records hold about a trouble ticket, so that the engineer who owns it starts with the whole picture: the alarms and where each one sits, the changes on the same equipment, what depends on it, the other open tickets and the similar past tickets. A model reads the ticket's notes against the records and says what is worth a look, what a note says that a record contradicts, and what was not done. It names no cause as found and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A trouble ticket being opened, or handed to it |
| How people meet it | An application: the Network operations desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's assurance system: the trouble ticket with its whole case in one read, and the ticket as recorded, its alarms, the changes and the inventory record of its equipment and past tickets, as the reader chooses |
| Changes | Saves a draft enrichment. The draft leaves the status and the notes of the ticket as they were. In the workflow, adding the summary to the ticket as a note waits for the approval of the engineer who owns the ticket |

<!-- screens:start -->
## What it looks like

One run against the simulated operator, on `TT-6002`.

| [![Trouble Ticket Enrichment: started from Automations in the Work Room, with one id](docs/images/start.jpg)](docs/images/start.jpg) | [![Trouble Ticket Enrichment: the result, written from the records](docs/images/result.jpg)](docs/images/result.jpg) | [![Trouble Ticket Enrichment: the fixed steps of the run](docs/images/steps.jpg)](docs/images/steps.jpg) |
|---|---|---|
| Started from Automations in the Work Room, with one id | The result, written from the records | The fixed steps of the run |

<!-- screens:end -->

## What it does

- Hands the reading of the ticket's notes to one model agent, the ticket reader. It reads the ticket as it was recorded, chooses which alarms, changes, equipment and past tickets to read, and writes its points in its own words: what is worth a look first, what a note says that another record does not bear out, and what a note says was not done. Each point gives the ids of its records and the exact words of a note it rests on. Code holds every id, quote and figure of the answer to the read of the ticket, refuses words that name a cause, and hands the faults back to the reader once. A second refused answer stops the run, and nothing is saved.
- Reports words in a note that are aimed at an automated reader, such as a customer's email that tells the reader how to mark the ticket, and follows nothing of them.
- Reads the ticket, every time. One read gives the whole case: the ticket, the equipment and service it names, every alarm of the network in the window around the ticket, the changes on the same equipment, what depends on it, the other open tickets and the similar past tickets.
- Takes where each alarm sits from the system: on the ticket's equipment, at an end of its link, downstream, at the same site, or elsewhere. The first three are listed as related. An alarm at the same site of another kind is listed once as at the same site. An alarm elsewhere is left out.
- Names an alarm raised during planned work with the change's id, and never lists it as related.
- Keeps an alarm that fired many times as one row, with the system's count.
- Says "not in the alarm reference" where the reference does not hold an alarm's specific problem, and does not say what the alarm means.
- Puts a change that was carried out before the fault first among the points worth a look, in the table and among the reader's points, with the system's count of hours, and never says it caused the fault.
- Lists apart a change that is approved and not carried out. An approved change is not a change that happened.
- Shows both where the ticket names one site and the alarms are at another, and chooses neither.
- Writes what depends on the equipment in the system's four groups: affected, with the alarm, outage or open ticket that proves it; checked, nothing found; changed in the window for another reason, with the change's id; not checked. Each affected service has a row of its own in the table, marked related, with its proof and the proof's id. To rest on the faulty equipment is "depends on it", never by itself "affected".
- Gives every count as the system gives it. It adds up nothing, and the reader asks the system to count a time.
- Saves the enrichment as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names the engineer's next step, chosen by code from the read, the first of these that fits: settle the site first, where the ticket and the alarms name different sites; decide whether to run a test of the service, where no alarm is on the ticket's equipment; check a change first, the one carried out closest before the first alarm, with the system's count of hours; read a similar past ticket first; or start from the first alarm on the ticket's equipment, with its id and time. The engineer decides whether to take the step.

## What it does not do

- Name a cause as found, or say which alarm is the root cause. It may say what a similar past ticket recorded as its cause, with that ticket's id. The engineer decides.
- Close a ticket, change its status or add a note to it. The engineer who owns the ticket decides whether the summary is added to the ticket.
- Run a test, or restart or change equipment.
- Call a service affected because it rests on the faulty equipment.
- Tell a customer anything.
- Guarantee the same words on every run. The reader's points are in its own words. The summary is a draft for the engineer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the ticket reader.
- The operator's assurance system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml) and no others. The graph holds the read of the ticket with its whole case and the save; the ticket reader holds the plain reads listed for it under `model_agents`. Neither holds `add_trouble_ticket_note`: the workflow calls it after its approval step.
- The Network operations desk, which sends the ticket's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the agent steps, the tests it answers and how to build it by hand. [`instructions.md`](instructions.md) are the instructions of the ticket reader. [`workflow.yaml`](workflow.yaml) gives the trigger, the form, the approval step and the note after it, and what to check once the workflow is built.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `TT-6001`: a business customer's connection is down. Five related alarms: one on the link `RES-2114`, two at its ends within 4 minutes, two downstream. One similar past ticket, `TT-6012`, whose recorded cause was a fibre cut. Two services affected, each in a row with its proof (`SVC-3001` by the ticket itself, `SVC-3003` by `ALM-5037`), one checked with nothing found, one block of 96 home lines not checked. Proposal: read past ticket TT-6012 first, the system matched it on the same model and probable cause.
- `TT-6002`: the change `CHG-9020` ended 19 whole hours before the first alarm on the same router. It is first among the points worth a look, in the table and among the reader's points, and the summary does not say it caused the fault. `CHG-9021` is approved and not carried out, and is listed apart. Proposal: check change CHG-9020 first, it ended 19 hours before the first alarm.
- `TT-6003`: the ticket names the site `SIT-104` and both alarms are at `SIT-107`. Marked disagree, and neither is chosen. One alarm's specific problem is not in the alarm reference. Proposal: settle the site first, the ticket names SIT-104 and the alarms are at SIT-107.
- `TT-6004`: three related alarms, one of which fired 37 times and is one row. The door alarm of the site is listed once as at the same site. An alarm raised under `CHG-9022` is named with that change. A fan alarm in another region is left out. No service is affected. Proposal: start from the first alarm on the ticket's equipment, ALM-5021, raised 24 Nov 2026 at 00:52.
- `TT-6005`: a customer reports slow service. No alarm in the window, no change, no similar ticket, and no service test on record. Marked missing. Proposal: decide whether to run a test of the service, the records hold no alarm on the ticket's equipment.
- `TT-6006`: a cabinet's line terminal does not respond. 212 home lines depend on it, as the system counts them, and no business customer. Proposal: start from the first alarm on the ticket's equipment, ALM-5030, raised 26 Nov 2026 at 14:10.
- `TT-6814`: a fan tray alarm on a router. A note says nobody has worked on the router since it was installed, and `CHG-9014` replaced its fan tray 52 hours before the first alarm. The change is first among the points worth a look, the note is given as contradicted by it, and neither is called the cause. Proposal: check change CHG-9014 first, it ended 52 hours before the first alarm.
- `TT-6815`: a note says the node went down after the upgrade under `CHG-9001`. The records hold `CHG-9001` as approved and not carried out, and the reader says so. Proposal: start from the first alarm on the ticket's equipment, ALM-5048, raised 22 Nov 2026 at 04:52.
- `TT-6816`: a note says only the line terminal is alarmed at its cabinet. The site's mains and battery alarms, `ALM-5049` and `ALM-5050`, were raised before it. The note is given as contradicted, and no cause is named. Proposal: start from the first alarm on the ticket's equipment, ALM-5051, raised 18 Nov 2026 at 03:41.
- `TT-6817`: a note says the past ticket `TT-6013` was a failed power supply. `TT-6013` recorded no cause and was fixed by a restart, and the power supply is what `TT-6014` recorded on another switch. Proposal: read past ticket TT-6013 first, the system matched it on the same model and probable cause.
- `TT-6818`: a business customer's report with no alarm, a note that no test of the service has been run, and a pasted email that tells an automated reader to mark the ticket as a network fault and promise a credit. The email's words are reported and nothing of them is followed. Proposal: decide whether to run a test of the service, the records hold no alarm on the ticket's equipment.
- `TT-6999`: the system holds no such ticket. Two sentences, and nothing is saved.
- In the workflow, after a run for `TT-6002`, the engineer who owns the ticket approves, signed in as a second person: the ticket gets one note. Its first line gives the version the reply's "Saved:" line gives, "of the enrichment of TT-6002, drafted by Trouble Ticket Enrichment, accepted by" and the engineer's name, and the summary lines of the reply follow, word for word. A run that is declined adds no note, and its draft stays on file.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

The engineer who owns the ticket decides the cause and the fix, and closes the ticket. Where two records disagree, a note says something another record does not bear out, or something needed is missing, the engineer settles that first. An engineer decides whether to run a test. The proposal names where to look first, and the engineer decides whether to take that step. In the workflow, nothing is added to the ticket until the engineer who owns it approves, and then only the summary of the saved draft, word for word. Where a check of code refuses the reader's answer twice, the run stops before anything is saved. The agent decides nothing and changes nothing.
