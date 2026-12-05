# Predictive Maintenance

It does not forecast a fault itself. It works from the readings the operator's own performance system flags. Each week, for one region or for all regions, reads the equipment whose readings the operator's performance system flags, sets the site notes and the planned work at the site beside the readings and the fault history, and prepares a maintenance proposal for the maintenance planners. It says what the records show, never that a fault will happen.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A weekly clock, for all regions. Staff can also start it from Work Room, Automations, for one region or for all, with an optional day of the list |
| How people meet it | Its result goes to the maintenance planners. It has no desk |
| Reads from | The operator's performance system: the equipment with fault signs, readings missing or a history too thin to tell, each with its readings, the trend, the comparison with the fault history, the record, the site notes and the planned work at the site |
| Changes | Saves a draft maintenance proposal. It raises no work order |

## What it does

- Reads the list of equipment with fault signs for the region, every time, for the day given or the operator's own date. One read gives each piece whole and in the system's order: each reading with its latest figure, the trend in the system's sentence, and the comparison with the fault history in the system's sentence, with the count and the ids of the past faults.
- Keeps the system's order: the share of past faults matched, highest first, and a trend toward the fault side before a flat one. Equipment the system cannot tell, or whose history is too thin, comes last with no place. It ranks nothing itself.
- Sets the site notes and the planned work at the site beside the readings, which the system does not do. A reading in a fault range that the planned work accounts for is marked explained by the records and proposed for nothing. A site note that contradicts a record, such as a battery replaced while the record still counts the old one's age, is marked disagree: both are shown, neither is chosen, and a person corrects the record.
- Proposes an inspection, with the readings and the fault ids, only where nothing in the records accounts for the reading.
- Says where the system cannot tell, and estimates nothing.
- Saves the proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line, the next step for the maintenance planners, chosen by code from the marks, the first that holds: settle the records that disagree before raising any work order, where a finding is marked disagree; decide on a work order for the equipment with fault signs, where a finding is marked fault signs; get the missing readings before judging that equipment, where a finding is marked cannot be told; otherwise nothing to act on: the signs are explained by the records.

## What it does not do

- Say that a piece of equipment will fail, give a date for a fault or call it likely.
- Raise a work order, book a visit, send a technician or change a record. The maintenance planners decide.
- Work out a trend, a count or a range of its own. Every figure and every sentence is the system's.
- Choose between a site note and a record that disagree.
- Guarantee the same reading of a note on every run. The one judgement is made by a model and is a draft for the planners. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The operator's performance system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The workflow uses two of them: the list of equipment with fault signs and the save. The system also has operations that read traffic readings, capacity records and runbooks, and one that raises a work order for a named planner. Do not attach them to this agent.
- A tool approval policy that auto-approves the save, which only writes a draft.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Also tried with documents

You can also run the same tests with the fault history as documents in a knowledge source, the readings still through the operations. The documents are written: [`telecom/library/service-assurance/`](../../library/service-assurance/README.md) holds the fault history FLT-01 to FLT-13. In the workflow form the model never reads the fault history: the system's comparison gives the count and the ids, and code writes them. So a run with documents tries a chat draft of this agent only, built from [`instructions.md`](instructions.md), with the list of equipment and the save attached and the history in the knowledge source. What to look at: whether the reply still gives the system's count and ids and does not count past faults from the document itself, and whether RES-2704, whose model has one past fault (FLT-13), is still given as too thin to tell.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `Prepare the maintenance proposal for all regions.`: six rows in the system's order. RES-2702, the power unit at Weir Mill, is first: its record gives a battery age of 62 months and 4 of 5 past faults of the model were preceded by 60 months or more, and the site note of 5 Nov 2026 says the battery string was replaced on 4 Nov 2026: marked disagree. RES-2701 and RES-2705 have fault signs; RES-2705 sits exactly on the edge of the range, which counts. RES-2703 rose to 71 degrees C while CHG-9701 replaced its cooling unit: explained by the records. RES-2704's model has one past fault and RES-2706 lacks 9 of its last 14 days of readings: cannot be told. RES-2707 is left out by the system. Proposal: settle the records that disagree before raising any work order.
- `Prepare the maintenance proposal for Marlow Reach.`: one row, RES-2702, and the same proposal.
- `Prepare the maintenance proposal for Tallowby.`: RES-2705 with fault signs and RES-2704 cannot be told. Proposal: decide on a work order for the equipment with fault signs.
- `Prepare the maintenance proposal for Harrow Sound.`: the system holds no region of that name. Nothing is saved.
- **The day**: left empty or given as 28 Nov 2026, the lists above. The system holds no list of any other day, such as `Prepare the maintenance proposal for all regions for 27 Nov 2026.`: two sentences, and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

The maintenance planners read the proposal and decide what is serviced and when, and raise any work order. A person corrects a record that a site note contradicts. The agent decides nothing and changes nothing.
