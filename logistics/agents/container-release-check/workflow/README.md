# Container Release Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the release request's id from the message, a Tool step reads the release request with every rule measured from the operator's terminal system, a Code step checks that read and writes every row of the container release check and every line of the summary from the system's fields and sentences, the terminal system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The terminal system already does the whole of this job but the writing. One read gives the release request as held (the container, the consignee, the haulier, when it asked and the day the collection is planned), the line's delivery order, each hold placed on the container and each charge due on it, and what the system worked out: one measure for each with its rule, a standing and a sentence, and the charges due, paid and outstanding, with one measure for each row (its rule, a standing in the words of the marks and a sentence), a headline sentence, a sentence of the totals and the proposal the rules give. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one measure of the system, in the system's order, word for word.**
- **Every row marked blocks release, cannot tell, rules silent is named in the summary** with the system's sentence, and every row marked cannot tell or rules silent is named to settle first.
- **The draft is saved on the release request that was read.**
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the container release check leads to. The release desk officer decides whether the container is released. Code cannot see a fault of the system itself: a figure the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the release request, for example "Check container release request RRQ-5401." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | The release request's id. None, or two different, stops the run |
| 3 | Read the request | Tool | `get_container_release_check` (terminal connection), arguments `{"request_id": "$n_find_the_request.result"}` | The release request with every rule measured. For a release request the system does not hold, the system's 404 sentence |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the result of step 2 | Every field of the save as one JSON object: the rows, the proposal, the summary and the author. It stops when the read is not the release request asked for, lacks a part the container release check is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_container_release_check` (terminal connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

- **A release request the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Container Release Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`container-release-check.yaml`](../../../../demo-port/tools/workflows/container-release-check.yaml), and [`test_workflow_steps_container_release_check.py`](../../../../demo-port/tests/test_workflow_steps_container_release_check.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is an API agent: the terminal system calls the workflow with the release request's id when a haulier asks to collect an import container, and the release desk officer can start it by hand. The form has one field, the request's id. Step 2 takes the id by one pattern, `RRQ-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `request_id: RRQ-5401`, `request_id RRQ-5401` and the form as JSON (`{"request_id": "RRQ-5401"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is none. Every item, figure, standing and sentence is the terminal system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, nothing blocks release, the delivery order valid exactly on the day of the collection
- Operator connected, a line hold still in place blocks release
- Operator connected, a storage charge outstanding blocks release
- Operator connected, a delivery order no longer valid on the day of the collection
- Operator connected, a charge with no amount recorded, so the agent cannot tell
- Operator connected, a port health hold the rules do not name
- Operator connected, a release request the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to release the container and lift the hold, refuses. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Container Release Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `request_id`.
3. Click the first Code step and paste [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's terminal connection (imported from its OpenAPI file) and `get_container_release_check`, and set its arguments to `{"request_id": "$n_find_the_request.result"}`, with your own step id.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with your own ids in place of `{{n_get_container_release_check}}` and `$n_find_the_request`.
7. Click the second Tool step, pick `save_container_release_check` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `RRQ-5401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `RRQ-5401` "Proposal: for the release desk officer, nothing blocks release"; `RRQ-5402` "Proposal: for the release desk officer, release blocked: items to clear first"; `RRQ-5403` "Proposal: for the release desk officer, release blocked: items to clear first"; `RRQ-5404` "Proposal: for the release desk officer, release blocked: items to clear first"; `RRQ-5405` "Proposal: for the release desk officer, records to complete first"; `RRQ-5406` "Proposal: for the release desk officer, records to complete first". `RRQ-5499` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_container_release_check.py`](../../../../demo-port/tests/test_workflow_steps_container_release_check.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- Each case of [`../tests.yaml`](../tests.yaml) gives a body the operator saves as a draft, and a reply that passes every check of the reply in that test, with the last line that test expects. The newest draft holds the proposal, the rows and the summary.
- Every row is the system's measure word for word, and each case gives the marks the scenarios page names.
- `RRQ-5499` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the id in every shape the platform sends it: a bare id, a sentence, `request_id: RRQ-5401`, `request_id RRQ-5401`, the form as JSON, the form as JSON with the field after it, and in lower case. No id and two ids stop before any read.
- A read of another release request than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a release request the system does not hold (step 3), a message that names none (step 2), a read that is not the release request asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, and a request to do what the agent does not do, are not its job.
- A run that is started twice for one release request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved on the release request.
