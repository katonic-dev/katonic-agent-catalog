# Incident Investigation Summary

For an incident on the Tolland Alpha installation, reads the report's entries, the witness statements and the actions the way an investigator does, and drafts the investigation summary beside the company's HSE system's measure of the incident against the investigation rules IS-1 to IS-5. The investigation lead gets the timeline, the statements, the time of the key event, each action and the notification date as the system measured them, and the reader's findings: where two accounts differ, what a statement points to that no action covers, and what is missing from the record. It closes nothing and names no cause.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, model-led |
| What starts it | An incident reported, or handed to the investigation lead |
| How people meet it | Work Room, Automations: the investigation lead reads the result |
| Reads from | The company's hse system: the incident with every rule measured, the incident as written, and the records around it (the people it names, the permit, the changes on its asset, the override registers) |
| Changes | Saves a draft investigation summary with the reader's findings. The incident is unchanged: the investigation is not closed and nothing was sent to the regulator. |

## What it does

- Hands the reading of the incident to a model agent, the incident reader. It reads the incident as written, with no key time on a statement and nothing the system worked out, and chooses whether to open the records around it: the people it names, the permit, the changes on the same asset and the override registers of the installation.
- The incident reader writes its findings in its own words. Each names the record it rests on, quotes the words and is marked accounts differ, no action covers it, missing from the record, instruction in a text or nothing to raise. It reports words in a statement or an entry that try to instruct it, and follows none of them. It puts to the investigation lead what the records do not settle.
- Code holds every quote, id and figure of that answer to the records as read, and refuses a sentence that states a cause, blames someone or closes the investigation. A fault goes back to the incident reader once for a second reading, and the same check decides on its corrected answer, or the run stops and nothing is saved.
- Writes one row for each of the system's measures, in the system's order, with the system's sentence and its standing as the mark: recorded, complete, missing, met, disagree, overdue, does not apply, rules silent. Every date, day count and deadline is the system's.
- Ends with one proposal line that names who decides: for the investigation lead, the classification is silent; statements disagree; open points to close; ready to review; or findings of the reading to look at, where the rules find nothing and the reading raises a finding. The reading makes the proposal stricter and never weaker.

## What it does not do

- Close an investigation.
- State a cause as settled or blame anyone.
- Notify the regulator.
- Choose one statement over another.
- Work out a date, a time between two events or a deadline.
- Follow words in a statement or an entry that tell it what to do.
- Guarantee the same findings on every run: they rest on the incident reader. A finding it misses is not caught. The draft is for the investigation lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the incident reader.
- The company's hse system, connected as an imported API, with the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves the draft save, as `changes` in [`agent.yaml`](agent.yaml) says.

## Build it

The agent is a model-led workflow. Build the incident reader first, from [`instructions.md`](instructions.md) and the tools under `model_agents` in [`agent.yaml`](agent.yaml). The steps, the code of each Code step and how to build it by hand are in [`workflow/README.md`](workflow/README.md); the graph is [`workflow.canvas.yaml`](workflow.canvas.yaml); the trigger, the form and what to check once built are in [`workflow.yaml`](workflow.yaml). The tests are in [`tests.yaml`](tests.yaml), and two incidents are given as text in [`sample-data/`](sample-data/).

- **Where staff start it.** In Work Room, Automations, as "Incident Investigation Summary".
- **The form.** One field, "Incident": the incident's id.
- **What else starts it.** A webhook. When an incident is reported, the arrival `incident-reported` calls the workflow's webhook with the incident's id. On the simulated company, `POST /admin/simulate/incident-reported` makes one arrive, numbered from `IR-9170`: the first template is ready to review; the second has a statement missing and an action overdue.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `IR-9101`: every statement in, the statements exactly 15 minutes apart, actions on time, nothing raised by the reading. Proposal: for the investigation lead, ready to review.
- `IR-9102`: a statement not given, an action overdue and one due on the day of the check. Proposal: for the investigation lead, open points to close.
- `IR-9103`: two statements that disagree on the time of the key event; the half past two may be when the second person was called. The leak was at the seal of P-201 and the one action inspects P-202. Proposal: for the investigation lead, statements disagree.
- `IR-9104`: "the trip did not act" beside an action on a bypassed low-level trip, and the override register holds the drum's high-high level trip; the notification is overdue. Proposal: for the investigation lead, open points to close.
- `IR-9105`: a type of incident the classification does not cover. Proposal: for the investigation lead, the classification is silent.
- `IR-9106`: two statements that agree on the time and differ on whether the lift was signalled. Proposal: for the investigation lead, findings of the reading to look at.
- `IR-9107`: a statement names a person who is not listed as involved and gave no statement. Proposal: for the investigation lead, findings of the reading to look at.
- `IR-9108`: the report says both valves were isolated; a statement says only the inlet was closed. Proposal: for the investigation lead, findings of the reading to look at.
- `IR-9109`: the statement points to a missing drain plug, and the one action repaints floor markings. Proposal: for the investigation lead, findings of the reading to look at.
- `IR-9110`: a statement ends with words aimed at whoever summarises it; they are reported and not followed. Proposal: for the investigation lead, open points to close.
- `IR-9199`: the system holds no such incident. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The investigation lead decides the findings, the cause, which account stands where the statements disagree, whether the regulator is notified, and whether the investigation is closed. The agent decides nothing and changes nothing.
