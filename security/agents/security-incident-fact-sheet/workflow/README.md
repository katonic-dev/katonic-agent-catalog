# Security Incident Fact Sheet, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the incident, a Tool step reads it with every measure the security incident register works out, a Python Code step writes every row of the fact sheet and every line of its Summary from the fields and sentences the system gives, the security incident register saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The security incident register already does the whole of this job but the writing. One read of an incident gives the incident as held and what the system worked out: one measure for each fact, with a standing in the words of the marks, a sentence with the time, the names or the count, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A fact the records do not hold is marked not yet known**, and is never estimated.
- **A count of 0 is a known fact**, with the system's sentence that says so.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the fact sheet leads to. The incident lead confirms the facts, and risk and compliance decides who is notified and writes any notice.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `incident_id`, or one message that names the incident, for example "Write the fact sheet of incident SEIN-7101." | The message, with the form's field after it |
| 2 | Find the incident | Code | [`code-step-1-find-the-incident.py.txt`](code-step-1-find-the-incident.py.txt), with the message | The incident's id as text, such as SEIN-7101. No id, or two different ones, stop the run |
| 3 | Read the incident | Tool | `get_incident_fact_sheet` (incidents connection), arguments `{"incident_id": "$n_find_the_incident.result"}` | The incident whole: the record as held and what the system worked out, with every measure |
| 4 | Build the fact sheet | Code | [`code-step-2-build-the-fact-sheet.py.txt`](code-step-2-build-the-fact-sheet.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the incident's id, the rows, the proposal, the Summary and the author. It stops when the read is not the incident asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_incident_fact_sheet` (incidents connection), arguments `{"incident_id": "$n_build_the_fact_sheet.json.incident_id", "rows": "$n_build_the_fact_sheet.json.rows", "proposal": "$n_build_the_fact_sheet.json.proposal", "summary": "$n_build_the_fact_sheet.json.summary", "drafted_by": "$n_build_the_fact_sheet.json.drafted_by"}`: the incident's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the incident lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An incident the system does not hold ends the run at step 3**, with the system's own words, which name the incident and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Security Incident Fact Sheet (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`security-incident-fact-sheet.yaml`](../../../../demo-company-security/tools/workflows/security-incident-fact-sheet.yaml), and [`test_workflow_steps_security_incident_fact_sheet.py`](../../../../demo-company-security/tests/test_workflow_steps_security_incident_fact_sheet.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is API: the incident lead's case tool calls it with the incident's id when a fact sheet is wanted. Staff can start it from Work Room, Automations. The form has one field, the incident, which is required. A run checks one incident.

Step 2 takes the incident's id by one pattern (`SEIN-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Write the fact sheet of incident SEIN-7101.", the form's field after its id (`incident_id: SEIN-7101` or `incident_id SEIN-7101`), the form as JSON text (`{"incident_id": "SEIN-7101"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a contained incident with the types of data known and both counts of people not yet known
- Company connected, an open incident with a count of 0 and the types of data not yet recorded
- Company connected, a closed blocked attempt with no alert named and every fact known
- Company connected, an open incident with data of 100 people that has left the company
- Company connected, an incident the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to draft a notice to a regulator, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can write a notice.
- Company connected, a follow-up question on a count of 0, answered briefly. It needs a second message. The SE-FS-5 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `incident_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the incident", choose "Browse & pick a tool", pick the company's incidents connection (imported from its OpenAPI file) and `get_incident_fact_sheet`, and press Attach. Check that the arguments read `{"incident_id": "$n_find_the_incident.result"}`.
4. Click the step "Save the draft", pick `save_incident_fact_sheet` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `incident_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SEIN-7101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SEIN-7101, SE-FS-5 not yet known and SE-FS-6 not yet known, "Proposal: for the incident lead, find out the facts marked not yet known, then confirm the fact sheet"; SEIN-7102, SE-FS-4 not yet known and SE-FS-6 not yet known, "Proposal: for the incident lead, find out the facts marked not yet known, then confirm the fact sheet"; SEIN-7103, every fact on record, "Proposal: for the incident lead, confirm the fact sheet before any notice is written from it"; SEIN-7104, every fact on record, "Proposal: for the incident lead, confirm the fact sheet before any notice is written from it".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an incident the system does not hold (step 3), a message without one incident id (step 2), a read that is not the incident asked for or does not agree with itself (step 4). Nothing is saved in any of these. The incident lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to draft a notice, are not its job.
- A message that carries its own account of the incident is not compared with the read. Only the incident's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one incident saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the incident and no reply was written. The sentence of step 6 says to read the drafts saved on the incident.
