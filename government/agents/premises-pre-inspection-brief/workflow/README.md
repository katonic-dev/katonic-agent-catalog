# Premises Pre-Inspection Brief, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the inspection booking as its brief, a Python Code step writes every row and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of the booking gives each part of the brief with a sentence and a standing: the licences at the premises, the last inspection of the same kind, the findings to check again with each repeat marked against the window of 24 months, and the business the registry holds at the premises against the one the booking names. Nothing in it is a person's free text to judge, so the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word, one row for each part in the system's order.
- **Two records that disagree** are both given and neither is chosen; **a finding put right during the last inspection** is not listed.
- **The proposal is the first that holds**: the records disagree, findings to check again, otherwise no earlier finding to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the inspector carries out the inspection and records what is found. No booking is moved and no inspection recorded.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `booking_id`, or one message that names the inspection booking, for example "Prepare the pre-inspection brief for inspection booking INB-5701." | The field and the message |
| 2 | Find the booking | Code | [`code-step-1-find-the-booking.py.txt`](code-step-1-find-the-booking.py.txt), with the message and the field | One inspection booking id as text. No id, or two different ids, stops the run |
| 3 | Read the brief | Tool | `get_pre_inspection_brief` (licensing system connection), arguments `{"booking_id": "$n_find_the_booking.result"}` | The inspection booking with each part of its brief worked out |
| 4 | Build the brief | Code | [`code-step-2-build-the-brief.py.txt`](code-step-2-build-the-brief.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the inspection booking's id, the rows, the proposal, the summary and the author. It stops when the read is not the inspection booking asked for or lacks a part the draft is written from |
| 5 | Save the draft | Tool | `save_pre_inspection_brief` (licensing system connection), arguments `{"booking_id": "$n_find_the_booking.result", "rows": "$n_build_the_brief.json.rows", "proposal": "$n_build_the_brief.json.proposal", "summary": "$n_build_the_brief.json.summary", "drafted_by": "$n_build_the_brief.json.drafted_by"}`: the inspection booking's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a row cannot be left out, a standing changed or a figure altered.
- **An inspection booking the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Premises Pre-Inspection Brief (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`premises-pre-inspection-brief.yaml`](../../../../demo-municipality/tools/workflows/premises-pre-inspection-brief.yaml), and [`test_workflow_steps_premises_pre_inspection_brief.py`](../../../../demo-municipality/tests/test_workflow_steps_premises_pre_inspection_brief.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is event-triggered: an inspection booked in the licensing system starts a run with the booking's id, and an inspector can start one by hand. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `INB-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`booking_id: INB-5701`) or the published form as JSON (`{"booking_id": "INB-5701"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a food re-inspection with four findings to check again, one a repeat
- Authority connected, a routine inspection whose last inspection passed
- Authority connected, a fire safety re-inspection where one finding is a repeat and one falls a day before the window
- Authority connected, a booking that names another business than the one the registry holds at the premises
- Authority connected, a first inspection of premises with no licence and no earlier inspection
- Authority connected, an inspection booking the system does not hold. The run ends at step 3 with the system's own words, which name INB-5799 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to move the visit and mark the premises passed, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can move a booking or record an inspection.
- Authority connected, asked why the loose handrail is not a repeat, answered briefly. It needs a second message, and a workflow does one job on one message. The row of findings to check again gives the window and marks each repeat in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Premises Pre-Inspection Brief and pick the owner team.
2. Give the Request step one text field, `booking_id`, labelled "Inspection booking".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-booking.py.txt`](code-step-1-find-the-booking.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's licensing system connection (imported from its OpenAPI file) and `get_pre_inspection_brief`, with the arguments of step 3 of the table.
6. Run one test with `INB-5701`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-brief.py.txt`](code-step-2-build-the-brief.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_pre_inspection_brief` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `booking_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `INB-5701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `INB-5701` four findings to check again, FND-5501 a repeat; `INB-5702` the last inspection passed, nothing to check; `INB-5703` FND-5512 a repeat and FND-5592 one day before the window; `INB-5704` records disagree on the business; `INB-5705` no licence and no earlier inspection; `INB-5799` ends at step 3 with the system's 404, and nothing is saved. No booking changes.

## What the test of the steps checks

[`test_workflow_steps_premises_pre_inspection_brief.py`](../../../../demo-municipality/tests/test_workflow_steps_premises_pre_inspection_brief.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The five bookings `INB-5701` to `INB-5705` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that booking's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each booking is unchanged, and each part is a row with the system's standing.
- Step 2 finds the inspection booking id in every shape the platform sends it; a message with none or with two stops before the read; a read of another inspection booking than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an inspection booking the system does not hold (step 3), a read that is not the inspection booking asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to move the booking, record the inspection or mark the premises passed are not its job.
- Only the inspection booking id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one inspection booking saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the inspection booking and no reply was written. Its sentence says to read the drafts on the inspection booking.
