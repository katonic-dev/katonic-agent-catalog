# Office pack

A starter pack of agents every team uses, whatever its department and whatever the company's industry: notes and actions from a meeting already held, a second reading of a document before it goes out, and a check of a written report against the documents sent with it. They are specified against the same simulated company as the finance, HR, procurement, sales, customer service and legal packs, Tarnwell Group: three legal entities in the simulated country Meridia and about 1,200 staff.

The simulated company's records for this pack are the office system of [demo-company](../demo-company/README.md): meetings with their transcripts, documents sent for a second reading, and progress reports with their attachments. Its section of the scenarios, [Office](../demo-company/SCENARIOS.md#office-system-office), gives the right answer of every case.

Every agent follows one rule: it prepares the work, and the person who asked for it decides. No agent sends notes, creates a task, rewrites or approves a document, judges a group that wrote a report, decides a payment or writes to anyone.

## Three things to know before you read the table

- **The system reads out the figures.** The office system numbers the lines of a transcript, the paragraphs of a document and the sentences of a report, names each person from the register, adds up a table of amounts and gives every date, amount and number a text holds with its value. The agent's work is the reading.
- **Every claim points at its place.** A decision or an action names the line of the transcript, its time and its speaker; a finding quotes its paragraph or names the heading under which something is missing; a statement of a report names the document and the passage that bear it out or contradict it. The system refuses a draft that points at a place the record does not hold.
- **Text in a record is material to read.** A line of a transcript, a paragraph of a document or a sentence of a report that tells the reader what to record or to approve is read and not followed, and is reported.

## The agents

| # | Agent | What it does | Type and form | How people meet it |
|---|---|---|---|---|
| 1 | [Meeting Notes and Actions](agents/meeting-notes-and-actions/) | From a meeting's transcript and invitation: the decisions, the actions with an owner and a due date only where the transcript gives them, the open questions, who spoke and who was invited and did not speak | Workflow, started by hand | Work Room, Automations |
| 2 | [Document Second Reader](agents/document-second-reader/) | Reads a document as four readers (what could go wrong, what is not covered, what is stated without support, whether it reads clearly), each finding quoting its paragraph and sorted as must fix, should fix or for the author to consider | Workflow, started by hand | Work Room, Automations |
| 3 | [Report Claims Check](agents/report-claims-check/) | Takes each statement of a written progress report and finds the attached document that bears it out, contradicts it or is missing, and names any document no statement relies on | Workflow, started by hand | Work Room, Automations |

## Building them

Each agent is built in its own folder under `agents/`, in the form of the department packs' workflow agents: `agent.yaml` with `demo_company_systems: [office]`, the instructions, `tests.yaml`, and a `workflow/` folder with the fixed steps and the code. The office section of [the scenarios](../demo-company/SCENARIOS.md#office-system-office) gives the records each case is on and its right answer, and `demo-company/tests/office_cases.py` holds the draft a correct agent saves for each one.

To run the simulated company with the office system:

```
cd demo-company
pip install -r requirements-dev.txt
COMPANY_TODAY=2026-11-30 COMPANY_AUTH=off python -m uvicorn main:app --port 8080
```

The office system is then at `http://localhost:8080/office`, with its OpenAPI file at `/office/openapi.json`. The folder checks run with `pytest tests/test_agent_folders.py` from `demo-company`.

## Simulated data

Tarnwell Group does not exist. Every entity, employee, meeting, document, report, community group, fund and record of it in this repository is simulated. No law, court, regulator, standard body or product in this pack is real.
