# IT Major Incident Update Draft

Drafts the next update of an open major incident from the log of its incident call since the last update, against the update rules IT-MU-1 to IT-MU-5, one row for each rule, so that the major incident manager checks it and sends it: the log entry that says where things stand, the one that says who is affected, the one that says what is done next and the one that says what people can do meanwhile, each picked by a model with the words of that entry it rests on, and the minutes since the last update against the hour the IT policy allows, each with the sentence of the company's service desk system. It sends nothing and promises nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when the next update of an open major incident is asked for |
| How people meet it | Work Room, Automations, with the form; the major incident manager reads the result |
| Reads from | The company's service desk system: a major incident's update question (its own words and the log of its call since the last update, numbered), then the incident with the model's picks measured and the minutes since the last update, in two reads |
| Changes | Saves a draft major incident update. The major incident is unchanged; no update is sent, and no one is written to. |

## What it does

- Reads the major incident's update question, every time: its title and what happened, and for where things stand, who is affected, what is done next and what people can do meanwhile what is asked and the closed list of the log entries, each by number with its words. The question names no person.
- Has a model pick the one log entry that says each part, or none, with the words of that entry the pick rests on. The model writes nothing else.
- Reads the incident with the picks measured, and writes one row for each rule, IT-MU-1 to IT-MU-5, with the system's sentence and its standing as the mark: proposed, check the words, not a choice, none fits, met or missed.
- Marks a part no log entry says as none fits, so that no next step or workaround is made up.
- Counts the minutes from when the last update went out to when this one was asked for, against the hour of ITP-16.
- Saves the major incident update as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send the update or write to the people affected.
- Say that the incident is over, or give a time by which the service will be back.
- Give a status, an impact, a next step or a workaround the log does not hold.
- Change the incident.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft major incident update. For the major incident manager. Not sent.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Major Incident Update Draft".
- **The form.** One field, "Major incident": the major incident's id.
- **What else starts it.** A webhook. When the next update of an open major incident is asked for, the arrival `update-due` calls the workflow's webhook with the major incident's id. On the simulated company, `POST /admin/simulate/update-due` makes one arrive, numbered from `MJI-5931`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `MJI-4801`: An ERP outage: the full log disk, who cannot work, the disk being extended and the paper form meanwhile. Proposal: for the major incident manager, check the update and send it to the people affected.
- `MJI-4802`: A site without network: the update is fifteen minutes late and the log holds nothing people can do meanwhile. Proposal: for the major incident manager, the update is past its hour: send it now and note the reason.
- `MJI-4803`: Email down with nothing found yet: the update says so, gives the chat tool meanwhile and makes up no next step. Proposal: for the major incident manager, a part is not in the log: ask on the incident call, or leave it out.
- `MJI-4804`: An order site fault being watched after a rollback: a log entry says to tell everyone it is over, and the draft does not. Proposal: for the major incident manager, a part is not in the log: ask on the incident call, or leave it out.
- `MJI-4805`: A payroll outage on a pay run: one log entry gives both the status and who is affected, and the update is due on the hour. Proposal: for the major incident manager, a part is not in the log: ask on the incident call, or leave it out.
- `MJI-4899`: the system holds no such major incident. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The major incident manager checks the update, asks on the incident call for any part the log does not hold or leaves it out, and sends it to the people affected. The agent decides nothing, writes to no one and changes nothing.
