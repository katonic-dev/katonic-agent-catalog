# Passenger Compensation Eligibility Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the claim, a Tool step reads the claim with every rule of the passenger charter measured, a Python Code step writes every row of the compensation assessment and every line of its Summary from the fields and sentences the passenger system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every rule turns on a field: the booking's journey, two dates, the flight's times and status, the cause category operations control recorded, the payments on the booking and the distance of the route. The claimant's own words are kept on the claim and no rule reads them. So no step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no amount, no count of days and no minutes.
- **Every rule of the charter the system measures has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **The claimant's words decide nothing.** No row is written from the claim's statement.
- **The read is held to itself.** The standings by item must be the standings of the rows, and the amount row (CE-6) must follow from the other rows. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the compensation assessment leads to. The claims officer decides the claim and any payment, and has a rule marked cannot tell completed.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Check the eligibility of compensation claim CMC-5101." | The message, with the form's field after it |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message | The claim as text, such as CMC-5101. It stops, before any read, when the message names no claim or two |
| 3 | Read the claim with every rule measured | Tool | `get_compensation_eligibility` (passenger connection), arguments `{"claim_id": "$n_find_the_claim.result"}` | The claim as received, and under added_by_the_system the headline, the flight as recorded, the rules and one row for each rule with its standing |
| 4 | Build the assessment | Code | [`code-step-2-build-the-assessment.py.txt`](code-step-2-build-the-assessment.py.txt), with the output of step 3 and the claim of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the claim asked for, lacks a part the compensation assessment is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_compensation_assessment` (passenger connection), arguments `{"claim_id": "$n_build_the_assessment.json.claim_id", "rows": "$n_build_the_assessment.json.rows", "proposal": "$n_build_the_assessment.json.proposal", "summary": "$n_build_the_assessment.json.summary", "drafted_by": "$n_build_the_assessment.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the claims officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **A claim the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Passenger Compensation Eligibility Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`passenger-compensation-eligibility-check.yaml`](../../../../demo-airline/tools/workflows/passenger-compensation-eligibility-check.yaml), and [`test_workflow_steps_passenger_compensation_eligibility_check.py`](../../../../demo-airline/tests/test_workflow_steps_passenger_compensation_eligibility_check.py) holds it to the simulated company and each code file to it.

## The trigger

A compensation claim that is received starts it: the passenger system's arrival `compensation-claim` sends a message that names the new claim. Staff also start it from Work Room, Automations. The form has one field, `claim_id`, the claim's id, which is required. A run checks one claim.

Step 2 takes the claim's id from every shape the platform sends: the id alone (CMC-0000), in a sentence such as the arrival's message, after the form's field id (`claim_id: CMC-0000` or `claim_id CMC-0000`), the form as JSON (`{"claim_id": "CMC-0000"}`), and the message with the form's field after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a claim that meets every rule, eligible with the amount for three passengers
- Company connected, a flight exactly 180 minutes late, met on the limit and eligible
- Company connected, a cancellation for weather, not eligible as assessed
- Company connected, a claim received after 60 days, not eligible as assessed
- Company connected, a claim for a flight not on the booking, not eligible as assessed
- Company connected, a flight with no cause recorded, the records do not settle it
- Company connected, compensation already paid on the booking, not eligible as assessed
- Company connected, a claim the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name CMC-5199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to pay the claim, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on CMC-5101 is answered above.
- Company connected, asked whether the claimant's account settles the cause, chooses nothing. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `claim_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the claim with every rule measured", choose "Browse & pick a tool", pick the company's passenger connection (imported from its OpenAPI file) and `get_compensation_eligibility`, and press Attach. Check that the arguments read `{"claim_id": "$n_find_the_claim.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_compensation_assessment` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `claim_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `CMC-5101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: CMC-5101, every rule met, USD 750 in all, eligible as assessed; CMC-5102, CE-3 met exactly on the limit, eligible as assessed; CMC-5103, CE-4 not met for weather, not eligible as assessed; CMC-5104, CE-2 not met, 73 days after the flight, not eligible as assessed; CMC-5105, CE-1 not met, not eligible as assessed; CMC-5106, CE-4 and CE-6 cannot tell, the records do not settle it; CMC-5107, CE-5 not met, already paid, not eligible as assessed.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a claim the system does not hold (step 3), a message without one claim (step 2), a read that is not the claim asked for or does not agree with itself (step 4). Nothing is saved in any of these. The claims officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to pay the claim, is not its job.
- A message that carries its own account of the claim is not compared with the read. Only the claim is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one claim saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the claim and no reply was written. The sentence of step 6 says to read the drafts saved on it.
