# Regulatory Monitoring

Each week reads what the operator's two regulators have published since the last run, sets each publication beside the obligations register, and drafts an impact note for the compliance officer. It decides nothing, changes no obligation and tells no owner.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A weekly clock, with the date of the last run. Staff can also start it from Work Room, Automations |
| How people meet it | The run's result, for the compliance officer. It has no desk: staff can also start it from Work Room, Automations. Its publications can be passed to the catalog's regulatory change desk: see "The regulatory change desk" below |
| Reads from | The operator's compliance system: the publications of the Meridia Communications Authority and the Meridia Data Protection Office (both simulated) of the last 30 days, and the obligations register |
| Changes | Saves a draft impact note. It notes no publication and changes no obligation |

## What it does

- Reads the publications of the last 30 days and the obligations register, every run. One read gives every publication whole, marked by the system as published after the last run or on or before it, with every date of its text and the days from the operator date, and whether each regulator's feed was read.
- Writes one row for each publication the list holds, and one for each regulator whose feed could not be read, with one mark: bears on an obligation, consultation only, no matching obligation, noted earlier, cannot be told, feed not read.
- For a change, names the obligation it bears on with its owner, quotes the publication's own words with the new figure, and gives the date it applies from with the system's count of days.
- Reads a consultation as a consultation: it names the obligation the proposal would bear on, gives the date comments close, and never writes it up as a change in force.
- Says so where a publication asks something no obligation of the register covers. The compliance officer decides whether a new obligation is needed.
- Says what cannot be told where a publication points to something it did not come with, and guesses no figure.
- Lists a publication the compliance officer has already noted once, as noted earlier, and does not report it as new.
- Says so where a regulator's feed could not be read, reports the other regulator as usual, and never says the regulator published nothing.
- Saves the note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line, the next step for the compliance officer, chosen by code from the marks, the first that holds: check the regulator's own site, since a feed could not be read, where a row is marked feed not read; review the obligations the new publications bear on, where a row is marked bears on an obligation; look at the publications whose effect cannot be told, where a row is marked cannot be told; decide whether the register needs a new obligation, where a row is marked no matching obligation; decide whether to comment on the consultation, where a row is marked consultation only; otherwise nothing new to act on since the last run.

## What it does not do

- Decide what a publication means for the operator or what the operator must do. The compliance officer decides.
- Change an obligation, a figure of the register, a procedure or an owner, or record a publication as noted.
- Write to an owner, a regulator or anybody else.
- Count days. Every count of days is the system's.
- Guarantee that it names the right obligation every time. The workflow holds every id to the register and every quote to the text, but which obligation a text bears on is the model's reading. The note is a draft for the compliance officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the workflow's one model step.
- The operator's compliance system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has operations that read returns, data subject requests and policies, and four changes for named people. Do not attach them to this workflow.
- A tool approval policy that auto-approves `save_regulatory_impact_note`, which saves a draft only.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `Prepare the regulatory impact note for the publications since 21 Nov 2026.`: five rows. PUB-5701 bears on OBL-01 (the final response to a complaint within 20 days in place of 30, from 1 Feb 2027, 65 days after the operator date). PUB-5702 is a consultation only (it would bear on OBL-03; comments until 15 Jan 2027). PUB-5703 asks for a coverage map, which no obligation covers. PUB-5704 was noted earlier, on 21 Nov 2026 against OBL-06. What PUB-5706 changes cannot be told: it points to an annex it did not come with. Proposal: review the obligations the new publications bear on.
- The same run after `POST /compliance/feeds/default/mdpo/unreadable?on=true` on the operator: the MCA's three publications as above, and one row for the MDPO, feed not read. Proposal: check the regulator's own site, since a feed could not be read. `POST /admin/reset/compliance` puts it back.
- `Prepare the regulatory impact note for publication PUB-5702.`: one row, consultation only.
- `Prepare the regulatory impact note for publication PUB-5799.`: the system holds no such publication. Nothing is saved.

The two regulators, their publications and the operator are simulated.

## Also tried with a feed

The operator serves the same publications as two RSS feeds a tester controls, `/compliance/feeds/<series>/mca.xml` and `/compliance/feeds/<series>/mdpo.xml`, one item for each publication with its whole text. You can run the tests once more as a draft with the publications read from the two feeds through a feed reader in place of the read of the records. A feed made unreadable answers 503, and the same route sets the system's record of that feed, so the unreadable case can be tried both ways.

## The regulatory change desk

The catalog already has a regulatory change desk: the case desk engine, [katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk), run with no settings folder of its own, as the banking pack runs it. This agent does not need it. The two can be joined, and this is how they fit:

- **What the desk is.** That desk takes one publication at a time as a case (dropped in by an officer, sent to `POST /api/intake` with the intake token, or found by a sweep), and asks its own agent for a gap analysis of that one publication against a policy library: seven columns and the marks covered, partly covered, not covered and not found. Its decisions and register are the compliance officer's.
- **What can reach it from this agent.** The publications. Each row of a note that the compliance officer should sign off (every mark but noted earlier and feed not read) is a publication the desk can take in by intake, with the fields it asks for: the title, the regulator, the date published, and the text, all of which the compliance system's read gives. A small adapter that posts them after a run joins the two. The pack holds none.
- **What does not reach it.** This agent's note. The desk reads its own agent's reply, in its own seven columns, so the desk does not read this workflow's reply, and the note stays the run's result for the compliance officer.
- **What the desk needs for this operator.** A settings folder that points the engine at the operator's regulators, and the obligations register as documents, because the desk's own agent reads a policy library.

## Where it stops for a person

The compliance officer decides what each publication means, whether an obligation or a procedure changes, and whether a requirement no obligation covers needs a new one, and records each publication as noted. Where a feed could not be read, a person reads that regulator's publications another way. The agent decides nothing and changes nothing.
