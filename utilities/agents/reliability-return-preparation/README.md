# Reliability Return Preparation

Prepares the quarterly reliability return to the regulator from the outage records, line by line in the regulator's format, so that the regulatory manager has the whole return to check: every figure as the utility's outage system sums it, SAIDI, SAIFI and CAIDI included, the interruptions left out of the indices with the reason, and what the records do not hold. It files nothing and signs nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock at the start of each quarter, or the regulatory manager |
| How people meet it | An application: the Assets and compliance desk. Staff can also start it from Work Room, Automations |
| Reads from | The utility's outage system: the reliability return with every interruption of the quarter and every line of the format worked out, in one read, which carries the customers served from the network model; and the list of returns, to find the latest quarter's return awaiting preparation |
| Changes | Saves a draft of the return. The draft files nothing and leaves the status of the return and every outage as they were |
| State | Built as a workflow of fixed steps on a development cluster on 1 December 2026. Not published: the test with an empty form field fails on the cluster |

## What it does

- Given no return's id, as on a run by the clock, lists the returns awaiting preparation and prepares the one the system marks as the latest quarter's. It never takes an earlier quarter's return in its place.
- Reads the return, every time. One read gives the period and the due date, the customers served, every electricity interruption whose start falls in the quarter with its standing (counted, planned, momentary or cannot be counted) and a sentence, the water and gas outages kept apart, the sums, the three indices, the 12 lines of the regulator's format each with its figure, source, standing and sentence, and the records missing.
- Writes one row for each of the 12 lines, in order, with the system's figure digit for digit, its source and its sentence. The mark is the system's standing: from the records, excluded, missing or not stated.
- Gives each interruption left out of the indices, planned or momentary, with the system's reason.
- Lists an interruption that cannot be counted as missing, with the system's sentence, and gives the indices as the system works them out without it.
- Names an interruption that sits exactly on a limit, such as one of exactly 3 minutes, which counts.
- Keeps water and gas outages off the return.
- Works out no figure again: CAIDI is the system's, never SAIDI over SAIFI from the two rounded figures.
- Saves the return as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the regulatory manager to check and file; or records are missing.

## What it does not do

- File, submit or sign the return, or change its status.
- Put in a customer count, a device, an end time or a signatory that the records do not hold.
- Move an interruption from one standing to another, or put a left-out or missing interruption back into the indices.
- Name a cause of an interruption that the records do not show.
- Guarantee the same words on every run. The return is a draft for the regulatory manager. Run the tests on your own model before you rely on it.

## What you set up

- No model: the workflow has no model step.
- The utility's outage system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The return's read already gives every interruption, the customers served and the format, so the agent reads no outage apart and no part of the network system. The list of returns is used only when a message names no return.
- The Assets and compliance desk, which sends the return's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the utility's read gives every finding, figure and sentence the reply needs, and code writes the reply. A record the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the invented utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `REL-301`, the quarter 1 Aug 2026 to 31 Oct 2026, due 15 Dec 2026. Five interruptions counted: SAIDI 36.39, SAIFI 0.72, CAIDI 50.69 over 1,177 customers served. The planned `OUT-7016` and the momentary `OUT-7015` (2 minutes) are left out with the reason; `OUT-7014`, exactly 3 minutes, counts; the water outage `OUT-7011` is not part of the return. Line 12, the signatory, is not stated. Proposal: for the regulatory manager to check and file.
- `REL-302`, the quarter 1 May 2026 to 31 Jul 2026, 77 days past its due date. `OUT-7021` holds no customer count and names no device: listed as missing, and the indices (SAIDI 19.32, SAIFI 0.25, CAIDI 76.82) are worked out without it. Proposal: for the regulatory manager, records are missing.
- The message with no id: the agent lists the returns and prepares `REL-301`, the latest quarter's, not `REL-302`.
- `REL-309`: the system holds no such return. Two sentences, and nothing is saved.

Everyone and everything in the invented utility is invented, the regulator included.

## Where it stops for a person

The regulatory manager checks the return, signs it and files it with the regulator, and settles any record that is missing. The agent decides nothing and changes nothing.
