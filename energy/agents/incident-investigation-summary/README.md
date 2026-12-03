# Incident Investigation Summary

For an incident on the Tolland Alpha installation, drafts the investigation summary from its report, statements and actions as the company's HSE system measures them against the investigation rules IS-1 to IS-5, so that the investigation lead has the timeline, each statement in its own words and who has given none, whether the statements agree on the time of the key event, each action's owner and due date, and the regulator's notification date for an incident of high potential. It closes nothing and names no cause.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An incident reported, or handed to the investigation lead |
| How people meet it | Work Room, Automations: the investigation lead reads the result |
| Reads from | The company's hse system: the incident with its report entries, statements, actions and any notification, and the system's measure of each, in one read |
| Changes | Saves a draft investigation summary. The incident is unchanged: the investigation is not closed and nothing was sent to the regulator. |

## What it does

- Reads the incident, every time, in one read: the incident as held and what the system worked out.
- Gives one row for the timeline, the statements, the time of the key event, each action and the notification.
- Quotes each statement whole and chooses none where two disagree.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: recorded, complete, missing, met, disagree, overdue, does not apply, rules silent. It judges no rule again and works out no date or figure.
- Saves the investigation summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the investigation lead, the classification is silent; for the investigation lead, statements disagree; for the investigation lead, open points to close; for the investigation lead, ready to review.

## What it does not do

- Close an investigation.
- Name a cause or blame anyone.
- Notify the regulator.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the hse system's fields and sentences.
- The company's hse system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft investigation summary. For the investigation lead. Not closed.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Incident Investigation Summary".
- **The form.** One field, "Incident": the incident's id.
- **What else starts it.** A webhook. When an incident is reported, the arrival `incident-reported` calls the workflow's webhook with the incident's id. On the simulated company, `POST /admin/simulate/incident-reported` makes one arrive, numbered from `IR-9170`: the first template is ready to review; the second has a statement missing and an action overdue.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `IR-9101`: every statement in, the statements exactly 15 minutes apart, actions on time. Proposal: for the investigation lead, ready to review.
- `IR-9102`: a statement not given, an action overdue and one due on the day of the check. Proposal: for the investigation lead, open points to close.
- `IR-9103`: two statements that disagree on the time of the key event. Proposal: for the investigation lead, statements disagree.
- `IR-9104`: a high potential release not notified to the regulator in time. Proposal: for the investigation lead, open points to close.
- `IR-9105`: a type of incident the classification does not cover. Proposal: for the investigation lead, the classification is silent.
- `IR-9199`: the system holds no such incident. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The investigation lead decides the findings, the cause, which time stands where the statements disagree, whether the regulator is notified, and whether the investigation is closed. The agent decides nothing and changes nothing.
