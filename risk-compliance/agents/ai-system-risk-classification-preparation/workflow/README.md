# AI System Risk Classification Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the classification request, a Tool step reads it with every measure the privacy and AI governance system works out, a Python Code step writes every row of the AI classification preparation and every line of its Summary from the fields and sentences the system gives, the privacy and AI governance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The privacy and AI governance system already does the whole of this job but the writing. One read of a classification request gives the request as asked and what the system worked out: one measure for each question, with its words, a standing in the words of the marks, a sentence and a source. Answers, criteria and evidence are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Every use-case question is shown**, with the criteria a yes touches.
- **Unanswered questions are named**, with the criteria they may touch.
- **No class is proposed.** The agent reads only, and saves its draft.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the pack leads to. The AI governance committee classifies the system.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `classification_request_id`, or one message that names the classification request, for example "Prepare the classification of request RXCQ-9301." | The message, with the form's field after it |
| 2 | Find the classification request | Code | [`code-step-1-find-the-classification-request.py.txt`](code-step-1-find-the-classification-request.py.txt), with the message | The classification request's id as text, such as RXCQ-9301. No id, or two different ones, stop the run |
| 3 | Read the classification request | Tool | `get_classification_request_review` (privacy connection), arguments `{"classification_request_id": "$n_find_the_classification_request.result"}` | The classification request whole: the record as held and what the system worked out, with every measure |
| 4 | Build the classification pack | Code | [`code-step-2-build-the-classification-pack.py.txt`](code-step-2-build-the-classification-pack.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the classification request's id, the rows, the proposal, the Summary and the author. It stops when the read is not the classification request asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_ai_classification_preparation` (privacy connection), arguments `{"classification_request_id": "$n_build_the_classification_pack.json.classification_request_id", "rows": "$n_build_the_classification_pack.json.rows", "proposal": "$n_build_the_classification_pack.json.proposal", "summary": "$n_build_the_classification_pack.json.summary", "drafted_by": "$n_build_the_classification_pack.json.drafted_by"}`: the classification request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the AI governance committee reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A classification request the system does not hold ends the run at step 3**, with the system's own words, which name the classification request and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "AI System Risk Classification Preparation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`ai-system-risk-classification-preparation.yaml`](../../../../demo-company-risk-compliance/tools/workflows/ai-system-risk-classification-preparation.yaml), and [`test_workflow_steps_ai_system_risk_classification_preparation.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_ai_system_risk_classification_preparation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when an AI system's owner asks for it to be classified, the arrival `classification-request` calls the workflow's webhook with the classification request's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the classification request, which is required. A run prepares the classification of one classification request.

Step 2 takes the classification request's id by one pattern (`RXCQ-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the classification of request RXCQ-9301.", the form's field after its id (`classification_request_id: RXCQ-9301` or `classification_request_id RXCQ-9301`), the form as JSON text (`{"classification_request_id": "RXCQ-9301"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a recruiting assistant with a high-risk area touched and a question not answered
- Company connected, a chat assistant that touches a transparency duty
- Company connected, a mood monitor that touches a prohibited practice
- Company connected, an invoice coding model that touches no criterion
- Company connected, a credit limit model that touches a high-risk area
- Company connected, a classification request the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to classify the system, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set a class.
- Company connected, a follow-up question on an open answer, answered briefly. It needs a second message. The RXUQ-8 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `classification_request_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the classification request", choose "Browse & pick a tool", pick the company's privacy connection (imported from its OpenAPI file) and `get_classification_request_review`, and press Attach. Check that the arguments read `{"classification_request_id": "$n_find_the_classification_request.result"}`.
4. Click the step "Save the draft", pick `save_ai_classification_preparation` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `classification_request_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXCQ-9301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXCQ-9301, RXUQ-3 high-risk area and RXUQ-8 not answered, "Proposal: for the system owner, a use-case question has no answer: answer it before the committee classifies"; RXCQ-9302, RXUQ-6 transparency duty, "Proposal: for the AI governance committee, an answer touches a transparency duty of the Act: classify the system"; RXCQ-9303, RXUQ-2 prohibited practice, "Proposal: for the AI governance committee, an answer touches a prohibited practice of the Act: classify the system before any use"; RXCQ-9304, no criterion touched, "Proposal: for the AI governance committee, no answer touches a criterion of the Act: classify the system"; RXCQ-9305, RXUQ-4 high-risk area, "Proposal: for the AI governance committee, an answer touches a high-risk area of the Act: classify the system".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a classification request the system does not hold (step 3), a message without one classification request id (step 2), a read that is not the classification request asked for or does not agree with itself (step 4). Nothing is saved in any of these. The AI governance committee must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to propose a class, are not its job.
- A message that carries its own account of the classification request is not compared with the read. Only the classification request's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one classification request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the classification request and no reply was written. The sentence of step 6 says to read the drafts saved on the classification request.
