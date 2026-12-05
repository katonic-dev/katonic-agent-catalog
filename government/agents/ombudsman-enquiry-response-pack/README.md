# Ombudsman Enquiry Response Pack

For one enquiry from the ombudsman about a complaint that has been through both stages, prepares the response pack from the complaint's file: the chronology of every dated event, each stage against the complaint rules' time, and the index of the documents the enquiry asks for, each held or not held, so that the complaints manager sends one checked response. It never sends the pack and offers no remedy.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The complaints manager asking for the response pack of an ombudsman enquiry |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's case system: an ombudsman enquiry with the complaint's file as the parts of the pack, in one read |
| Changes | Saves a draft pack draft. Nothing is sent to the ombudsman and no complaint is changed. |

## What it does

- Reads the enquiry as its pack, every time, in one read.
- Writes one row for each part of the pack with the system's sentence and standing: the enquiry, stage 1 and stage 2 against the complaint rules' time, one chronology row for each dated event, and one row for each document asked for.
- Marks a document the file does not hold as not held.
- Where a reply is dated before the request it answers, shows both dates and chooses neither.
- Saves the pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the complaints manager.

## What it does not do

- Send the pack or answer the ombudsman.
- Offer or agree a remedy, or say whether the complaint should have been upheld.
- Change a complaint or its file.

## What you set up

- No model: the workflow has no model step.
- The authority's case system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_ombudsman_pack_draft`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Ombudsman Enquiry Response Pack". One field, "Ombudsman enquiry": the enquiry's id, such as OEQ-8101.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft response pack. For the complaints manager. Not sent to the ombudsman.", a five-column table (the first column is # and the second is called Part of the pack) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A ombudsman enquiry the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `OEQ-8101`: a whole file: both stages answered in time and every document the ombudsman asks for is held.
- `OEQ-8102`: the inspector's notes of the site visit are asked for and the file holds none.
- `OEQ-8103`: the stage 2 reply is dated five days before the resident asked for stage 2: the records disagree.
- `OEQ-8104`: the stage 1 reply took 14 working days, over the 10 of CH-1.
- `OEQ-8199`: the system holds no such ombudsman enquiry. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The complaints manager settles any dates that disagree, finds each document not held or says why, checks the pack and sends the response. The agent decides nothing and changes nothing.
