# IT Root Cause Analysis Draft

Drafts the root cause analysis of a problem record from the timeline its engineers kept, against the root cause rules IT-RC-1 to IT-RC-5, one row for each rule, so that the problem manager checks it and decides what is done about the cause: the timeline entry that says what set the incident off, the one that says why it went wrong, the one that says how it was noticed and the one that says what restored the service, each picked by a model with the words of that entry it rests on, and the time to restore against the target of the incident's priority, each with the sentence of the company's service desk system. It writes nothing on the problem record and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when a problem record is ready for its root cause analysis |
| How people meet it | Work Room, Automations, with the form; the problem manager reads the result |
| Reads from | The company's service desk system: a problem record's root cause question (its own words and its timeline, numbered), then the record with the model's picks measured and its time to restore, in two reads |
| Changes | Saves a draft root cause analysis. The problem record is unchanged; no analysis is written on it, it is not closed, and no one is written to. |

## What it does

- Reads the problem record's root cause question, every time: its title and description, and for the trigger, the cause, the detection and the recovery what is asked and the closed list of its timeline entries, each by number with its words. The question names no person.
- Has a model pick the one timeline entry that says each part, or none, with the words of that entry the pick rests on. The model writes nothing else.
- Reads the record with the picks measured, and writes one row for each rule, IT-RC-1 to IT-RC-5, with the system's sentence and its standing as the mark: proposed, check the words, not a choice, none fits, met or missed.
- Marks a part no entry says as none fits, so that no cause is made up for a service that was restored without one being found.
- Gives the time to restore, every hour counted from when the incident began, against the resolution target of the incident's priority.
- Saves the root cause analysis as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write on the problem record or close it.
- Give a trigger, a cause, a detection or a recovery the timeline does not hold.
- Name a person at fault.
- Say what is to be changed so that it does not happen again.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft root cause analysis. For the problem manager. Not written on the problem record.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Root Cause Analysis Draft".
- **The form.** One field, "Problem record": the problem record's id.
- **What else starts it.** A webhook. When a problem record is ready for its root cause analysis, the arrival `analysis-due` calls the workflow's webhook with the problem record's id. On the simulated company, `POST /admin/simulate/analysis-due` makes one arrive, numbered from `PBR-5971`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PBR-4391`: Handheld scans rejected after new software went live: every part of the analysis is in the timeline. Proposal: for the problem manager, check the analysis and decide what is done about the cause.
- `PBR-4392`: Email delivered hours late: the cause is in the timeline, nothing says what set it off, and it ran past its target. Proposal: for the problem manager, a part is not in the timeline: ask the engineer, or record it as not known.
- `PBR-4393`: Order site errors after a release, fixed by going back a version: the timeline gives no cause. Proposal: for the problem manager, a part is not in the timeline: ask the engineer, or record it as not known.
- `PBR-4394`: Sign-ins refused at one site: a timeline entry asks for the record to be closed, and it is not. Proposal: for the problem manager, a part is not in the timeline: ask the engineer, or record it as not known.
- `PBR-4395`: Slow file shares after a firmware update: one timeline entry gives both the cause and the recovery. Proposal: for the problem manager, check the analysis and decide what is done about the cause.
- `PBR-4399`: the system holds no such problem record. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The problem manager checks the analysis, asks the engineer for any part the timeline does not hold or records it as not known, and decides what is done about the cause. The agent decides nothing, writes to no one and changes nothing.
