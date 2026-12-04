# Advising Appointment Brief, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the advising appointment, a Tool step reads it with every measure the records system works out, a Python Code step writes every row of the advising appointment brief and every line of its Summary from the fields and sentences the system gives, the records system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The records system already does the whole of this job but the writing. One read of an advising appointment gives the appointment as held and one measure for each section ADB-1 to ADB-4, with its title, a standing in the words of the marks, a sentence with every credit, day and request, and a source. The open requests are read by the system from the requests it holds. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every section has one row, ADB-1 to ADB-4 in order.** The mark is the system's standing, word for word. If the measures are not ADB-1 to ADB-4, each once, in order, or a section gives a standing it cannot give, the run stops and saves nothing.
- **Facts only.** No sentence rates the student or gives a view of them; every credit, day and request is the system's.
- **Progress without the credits earned is never guessed.** The mark is cannot tell and the Summary names it to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the advising appointment brief leads to. The advisor decides what to discuss with the student; the registry confirms the credits earned where none are recorded.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `appointment_id`, or one message that names the advising appointment, for example "Prepare the brief for advising appointment ADA-7901." | The message, with the form's field after it |
| 2 | Find the appointment | Code | [`code-step-1-find-the-appointment.py.txt`](code-step-1-find-the-appointment.py.txt), with the message | The advising appointment's id as text, such as ADA-7901. No id, or two different ones, stop the run |
| 3 | Read the appointment | Tool | `get_advising_review` (records connection), arguments `{"appointment_id": "$n_find_the_appointment.result"}` | The advising appointment whole: the record as held and what the system worked out, with every measure |
| 4 | Build the brief | Code | [`code-step-2-build-the-brief.py.txt`](code-step-2-build-the-brief.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the advising appointment's id, the rows, the proposal, the Summary and the author. It stops when the read is not the advising appointment asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_advising_brief` (records connection), arguments `{"appointment_id": "$n_build_the_brief.json.appointment_id", "rows": "$n_build_the_brief.json.rows", "proposal": "$n_build_the_brief.json.proposal", "summary": "$n_build_the_brief.json.summary", "drafted_by": "$n_build_the_brief.json.drafted_by"}`: the advising appointment's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the advisor reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A advising appointment the system does not hold ends the run at step 3**, with the system's own words, which name the advising appointment and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Advising Appointment Brief (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`advising-appointment-brief.yaml`](../../../../demo-university/tools/workflows/advising-appointment-brief.yaml), and [`test_workflow_steps_advising_appointment_brief.py`](../../../../demo-university/tests/test_workflow_steps_advising_appointment_brief.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the records system calls the workflow with the appointment's id when an advising appointment is booked. Staff can start it from Work Room, Automations. The form has one field, the advising appointment, which is required. A run checks one advising appointment.

Step 2 takes the advising appointment's id by one pattern (`ADA-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the brief for advising appointment ADA-7901.", the form's field after its id (`appointment_id: ADA-7901` or `appointment_id ADA-7901`), the form as JSON text (`{"appointment_id": "ADA-7901"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, on track with an interruption request open
- University connected, credits short, a hold and two deadlines
- University connected, nothing due, no hold, no request
- University connected, credits not recorded, a registry hold
- University connected, a deadline on the 14th day
- University connected, a advising appointment the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, asked for a risk rating, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can rate a student or contact anyone.
- University connected, a follow-up question on the hold, answered briefly. It needs a second message. The row of ADB-3 gives it in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `appointment_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the appointment", choose "Browse & pick a tool", pick the university's records connection (imported from its OpenAPI file) and `get_advising_review`, and press Attach. Check that the arguments read `{"appointment_id": "$n_find_the_appointment.result"}`.
4. Click the step "Save the draft", pick `save_advising_brief` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `appointment_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `ADA-7901` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: ADA-7901, on track, a request open, "Proposal: for the advisor, the brief ready"; ADA-7902, credits short and a hold, "Proposal: for the advisor, the brief ready"; ADA-7903, nothing to note, "Proposal: for the advisor, the brief ready"; ADA-7904, credits not recorded, "Proposal: for the advisor, a record to confirm"; ADA-7905, a deadline on the 14th day, "Proposal: for the advisor, the brief ready".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a advising appointment the system does not hold (step 3), a message without one advising appointment id (step 2), a read that is not the advising appointment asked for or does not agree with itself (step 4). Nothing is saved in any of these. The advisor must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to rate a student, are not its job.
- A message that carries its own account of the advising appointment is not compared with the read. Only the advising appointment's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one advising appointment saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the advising appointment and no reply was written. The sentence of step 6 says to read the drafts saved on the advising appointment.
