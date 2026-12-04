# Phishing Simulation Results Summary

Reads one closed phishing simulation and summarises its results by department, so that the awareness officer sees where staff clicked, where a password was entered and where few reported, with the training proposed for each department, every rate worked out by the company's mail security system. Departments with fewer than 5 recipients are merged into one line. It lists no individual.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Mail security, when a phishing simulation is closed |
| How people meet it | Work Room, Automations, with the form; the awareness officer reads the result |
| Reads from | The company's mail security system: the simulation as held, and its results by department with the rates and the training proposed, in one read |
| Changes | Saves a draft simulation summary. The simulation and its results are unchanged; no training is booked and no person is named. |

## What it does

- Reads the simulation, every time. One read gives the simulation as held and what the system worked out: one standing and one sentence for each department, and one for the small departments merged.
- Writes one row for each department, with the system's sentence and its standing as the mark: credential session, short course, report reminder or no training.
- Gives the mails delivered, the click rate, the passwords entered and the report rate of each department.
- Holds a click rate of exactly 20% as counting for the short course, and a report rate of exactly 30% as enough.
- Keeps the departments with fewer than 5 recipients in one merged line.
- Saves the simulation summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Name an individual or say who clicked.
- Give a figure for one small department alone.
- Book training or send anything to a department.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the mail security system's fields and sentences.
- The company's mail security system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft simulation summary. For the awareness officer. No person named.", a five-column table (#, Department, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Phishing Simulation Results Summary".
- **The form.** One field, "Simulation": the simulation's id.
- **What else starts it.** A webhook. When the awareness officer closes a phishing simulation, the arrival `simulation-closed` calls the workflow's webhook with the simulation's id. On the simulated company, `POST /admin/simulate/simulation-closed` makes one arrive, numbered from `SEPZ-91`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEPZ-21`: An invoice query exercise: passwords entered in Sales, exactly 20% clicking in Finance, two small departments. Proposal: for the awareness officer, book the credential session for each department marked credential session, then the rest of the plan.
- `SEPZ-22`: A parcel notice exercise: few clicks, and one department reporting exactly 30%. Proposal: for the awareness officer, record the results: no training is proposed.
- `SEPZ-23`: A password expiry exercise: Installation clicks a lot and reports little. Proposal: for the awareness officer, book the short course for each department marked short course, then the rest of the plan.
- `SEPZ-19`: the system holds no such simulation. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The awareness officer decides the training plan and books it with each department. The agent decides nothing, writes to no one and changes nothing.
