# Cargo Booking Exception Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the cargo booking, a Tool step reads the cargo booking with its four checks measured, a Python Code step writes every row of the cargo exception review and every line of its Summary from the fields and sentences the operations system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every row is a fixed pattern over the system's fields: the weight, the capacity, the dangerous goods declared and the documents on file. The contents are printed as recorded and decide nothing. So no step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no weight and no load.
- **Every check the system measures has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **Four rows, always in the same order.** A check with nothing to measure is marked does not apply, not left out.
- **The read is held to itself.** The standings by item must be the standings of the rows, and the load row is marked cannot tell exactly when it names a booking with no weight. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the cargo exception review leads to. The cargo duty manager decides whether the booking is accepted, moved, offloaded or refused.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `booking_id`, or one message that names the cargo booking, for example "Review cargo booking CGB-4201 for exceptions." | The message, with the form's field after it |
| 2 | Find the cargo booking | Code | [`code-step-1-find-the-booking.py.txt`](code-step-1-find-the-booking.py.txt), with the message | The cargo booking as text, such as CGB-4201. It stops, before any read, when the message names no cargo booking or two |
| 3 | Read the booking with its checks measured | Tool | `get_cargo_exception_review` (operations connection), arguments `{"booking_id": "$n_find_the_booking.result"}` | The booking, and under added_by_the_system the headline, the documents on file, the four rows and the standing of each |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the cargo booking of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the cargo booking asked for, lacks a part the cargo exception review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_cargo_exception_review` (operations connection), arguments `{"booking_id": "$n_build_the_review.json.booking_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the cargo duty manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **A cargo booking the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Cargo Booking Exception Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`cargo-booking-exception-review.yaml`](../../../../demo-airline/tools/workflows/cargo-booking-exception-review.yaml), and [`test_workflow_steps_cargo_booking_exception_review.py`](../../../../demo-airline/tests/test_workflow_steps_cargo_booking_exception_review.py) holds it to the simulated company and each code file to it.

## The trigger

Staff start it from Work Room, Automations, and another system can start it by a call. The form has one field, `booking_id`, the cargo booking's id, which is required. A run reviews one cargo booking.

Step 2 takes the booking's id from every shape the platform sends: the id alone (CGB-0000), in a sentence, after the form's field id (`booking_id: CGB-0000` or `booking_id CGB-0000`), the form as JSON (`{"booking_id": "CGB-0000"}`), and the message with the form's field after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a flight loaded to exactly its cargo capacity, no exception
- Company connected, a flight booked over its cargo capacity
- Company connected, a consignment for cargo aircraft only on a passenger flight
- Company connected, no air waybill on file
- Company connected, no weight recorded, a cargo record to complete
- Company connected, a cargo booking the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name CGB-4299 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to offload the booking, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on CGB-4202 is answered above.
- Company connected, asked whether a full flight is over capacity, answers from the read. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `booking_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the booking with its checks measured", choose "Browse & pick a tool", pick the company's operations connection (imported from its OpenAPI file) and `get_cargo_exception_review`, and press Attach. Check that the arguments read `{"booking_id": "$n_find_the_booking.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_cargo_exception_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `booking_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `CGB-4201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: CGB-4201, the load exactly at the capacity, no exception; CGB-4202, the load over by 300 kg, a booking exception; CGB-4203, dangerous goods for cargo aircraft only, a booking exception; CGB-4204, the air waybill missing, a booking exception; CGB-4205, the weight and the load cannot tell, a cargo record to complete.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a cargo booking the system does not hold (step 3), a message without one cargo booking (step 2), a read that is not the cargo booking asked for or does not agree with itself (step 4). Nothing is saved in any of these. The cargo duty manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to offload the booking, is not its job.
- A message that carries its own account of the cargo booking is not compared with the read. Only the cargo booking is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one cargo booking saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the cargo booking and no reply was written. The sentence of step 6 says to read the drafts saved on it.
