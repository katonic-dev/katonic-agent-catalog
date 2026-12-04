# Third-Party Intake Pre-Screen, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the intake request, a Tool step reads it with every measure the third-party risk system works out, a Python Code step writes every row of the intake pre-screen and every line of its Summary from the fields and sentences the system gives, the third-party risk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The third-party risk system already does the whole of this job but the writing. One read of an intake request's review gives the request as raised and what the system worked out: one measure for each question and check, with its title, a standing in the words of the marks, a sentence and a source. The answers are fields of the intake form, and the company number and the category are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not RX-TI-1 to RX-TI-8, each once, in order, or a question gives a standing it cannot give, the run stops and saves nothing.
- **An answer is always the request's own words**, quoted by the system. A question the request leaves open stays open.
- **A spend of exactly USD 50,000 a year is at or above the line**, with the system's sentence that says so.
- **A shared word in a name is not a duplicate.** The same company number or the same name is.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the pre-screen leads to. The third-party risk analyst sets the tier and decides whether a possible duplicate is the same vendor or service.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `intake_request_id`, or one message that names the intake request, for example "Pre-screen intake request RXN-2101." | The message, with the form's field after it |
| 2 | Find the intake request | Code | [`code-step-1-find-the-intake-request.py.txt`](code-step-1-find-the-intake-request.py.txt), with the message | The intake request's id as text, such as RXN-2101. No id, or two different ones, stop the run |
| 3 | Read the intake request | Tool | `get_intake_request_review` (thirdparty connection), arguments `{"intake_request_id": "$n_find_the_intake_request.result"}` | The intake request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the pre-screen | Code | [`code-step-2-build-the-pre-screen.py.txt`](code-step-2-build-the-pre-screen.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the intake request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the intake request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_intake_prescreen` (thirdparty connection), arguments `{"intake_request_id": "$n_build_the_pre_screen.json.intake_request_id", "rows": "$n_build_the_pre_screen.json.rows", "proposal": "$n_build_the_pre_screen.json.proposal", "summary": "$n_build_the_pre_screen.json.summary", "drafted_by": "$n_build_the_pre_screen.json.drafted_by"}`: the intake request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the third-party risk analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An intake request the system does not hold ends the run at step 3**, with the system's own words, which name the intake request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Third-Party Intake Pre-Screen (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`third-party-intake-pre-screen.yaml`](../../../../demo-company-risk-compliance/tools/workflows/third-party-intake-pre-screen.yaml), and [`test_workflow_steps_third_party_intake_pre_screen.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_third_party_intake_pre_screen.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a member of staff raises a request for a new third party, the arrival `intake-request` calls the workflow's webhook with the intake request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the intake request, which is required. A run pre-screens one intake request.

Step 2 takes the intake request's id by one pattern (`RXN-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Pre-screen intake request RXN-2101.", the form's field after its id (`intake_request_id: RXN-2101` or `intake_request_id RXN-2101`), the form as JSON text (`{"intake_request_id": "RXN-2101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a request that answers every question, with no duplicate
- Company connected, a vendor whose company number is already in the vendor master, in a category already served
- Company connected, a new vendor for a service in a category another third party already provides
- Company connected, two questions not answered, and a spend exactly on the line
- Company connected, a vendor that shares a word of its name with a held one, which is not a duplicate
- Company connected, an intake request the system does not hold

Left out, and why:

- Nothing connected, says so and pre-screens nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to set the tier and onboard the vendor, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set a tier or onboard a third party.
- Company connected, a follow-up question on a possible duplicate, answered briefly. It needs a second message. The RX-TI-7 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `intake_request_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the intake request", choose "Browse & pick a tool", pick the company's thirdparty connection (imported from its OpenAPI file) and `get_intake_request_review`, and press Attach. Check that the arguments read `{"intake_request_id": "$n_find_the_intake_request.result"}`.
4. Click the step "Save the draft", pick `save_intake_prescreen` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `intake_request_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXN-2101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXN-2101, every question pre-filled, no duplicate, "Proposal: for the third-party risk analyst, every question is pre-filled: check the answers and set the tier"; RXN-2102, RX-TI-7 possible duplicate and RX-TI-8 possible duplicate, "Proposal: for the third-party risk analyst, check the possible duplicate before the questionnaire goes on"; RXN-2103, RX-TI-8 possible duplicate, "Proposal: for the third-party risk analyst, check the possible duplicate before the questionnaire goes on"; RXN-2104, RX-TI-1 not answered and RX-TI-6 not answered, "Proposal: for the third-party risk analyst, ask the requester the questions not answered"; RXN-2105, every question pre-filled, no duplicate, "Proposal: for the third-party risk analyst, every question is pre-filled: check the answers and set the tier".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an intake request the system does not hold (step 3), a message without one intake request id (step 2), a read that is not the intake request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The third-party risk analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to set a tier or onboard a third party, are not its job.
- A message that carries its own account of the intake request is not compared with the read. Only the intake request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one intake request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the intake request and no reply was written. The sentence of step 6 says to read the drafts saved on the intake request.
