# IT Incident Investigation Brief

Drafts the investigation brief of an incident from the reports people and monitors sent in, against the investigation rules IT-IB-1 to IT-IB-5, one row for each rule, so that the technician who holds the incident starts from what the reports hold: the report that says the symptom, the one that says when it began, the one that says who or what is affected and the one that says what was changed just before, each picked by a model with the words of that report it rests on, and the time to the first response against the target of the incident's priority, each with the sentence of the company's service desk system. It names no cause and changes nothing on the incident.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when an incident is put under investigation and its brief is to be written |
| How people meet it | Work Room, Automations, with the form; the technician who holds the incident reads the result |
| Reads from | The company's service desk system: an incident's investigation question (its own words and its reports, numbered), then the incident with the model's picks measured and its time to the first response, in two reads |
| Changes | Saves a draft investigation brief. The incident is unchanged; no cause is named on it, it is not resolved, and no one is written to. |

## What it does

- Reads the incident's investigation question, every time: its title and description, and for the symptom, the start, the reach and the change before what is asked and the closed list of its reports, each by number with its words. The question names no person.
- Has a model pick the one report that says each part, or none, with the words of that report the pick rests on. The model writes nothing else.
- Reads the incident with the picks measured, and writes one row for each rule, IT-IB-1 to IT-IB-5, with the system's sentence and its standing as the mark: proposed, check the words, not a choice, none fits, met or missed.
- Marks a part no report says as none fits, so that the technician asks for it and no start or change is made up.
- Gives the time to the first response on the incident's clock, every hour for P1 and P2 and working hours for P3 and P4, against the target of its priority.
- Saves the investigation brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Name a cause, or call a change before the incident its cause.
- Change the incident, resolve it or write to the people who reported it.
- Give a symptom, a start, a reach or a change the reports do not hold.
- Work out a time of its own.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft investigation brief. For the technician who holds the incident. Nothing written on the incident.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Incident Investigation Brief".
- **The form.** One field, "Incident": the incident's id.
- **What else starts it.** A webhook. When an incident is put under investigation and its brief is to be written, the arrival `investigation-started` calls the workflow's webhook with the incident's id. On the simulated company, `POST /admin/simulate/investigation-started` makes one arrive, numbered from `SDT-5961`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SDT-4501`: A slow file share at one site: what is seen, when it began, who is affected and the storage move before it. Proposal: for the technician who holds the incident, check the brief and start the investigation from it.
- `SDT-4502`: A P1 sign-in fault at one site: two reports, no start and no change in either, and a late first response. Proposal: for the technician who holds the incident, a part is not in the reports: ask the people who reported it.
- `SDT-4503`: Errors on the order site ten minutes after a new version went live: the reach is in no report. Proposal: for the technician who holds the incident, a part is not in the reports: ask the people who reported it.
- `SDT-4504`: Screens freezing on one production line: one report gives both the start and the reach. Proposal: for the technician who holds the incident, a part is not in the reports: ask the people who reported it.
- `SDT-4505`: A sign-in loop on the HR system: a report asks for the incident to be marked resolved, and it is not. Proposal: for the technician who holds the incident, a part is not in the reports: ask the people who reported it.
- `SDT-4599`: the system holds no such incident. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The technician who holds the incident checks the brief, asks the people who reported the incident for any part the reports do not hold, and investigates. The service desk lead notes the reason for a first response past its target. The agent decides nothing, writes to no one and changes nothing.
