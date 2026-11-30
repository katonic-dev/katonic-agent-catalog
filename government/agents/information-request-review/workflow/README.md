# Information Request Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the information request for review, a Python Code step writes every row of the review and every line of the summary from the fields and sentences the case system gives, the case system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Citizen Case Triage's workflow](../../citizen-case-triage/workflow/README.md), the model for this pack.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The case system already does the whole of this job but the writing. One read of the request for review gives the request as received and the records the search found, and what the system worked out: the day the request counts as received, the due date and the working days left with a deadline sentence, an extended due date with its sentence where a qualified exemption may apply, the hours per record and in total against the limit of 18 with a sentence and the standing of the cost limit, for each record its title and date written out, each exemption the records point to with its standing and the fact it turns on and the record's mark, the sentence that the request is not held, and each resident named with the registry's vulnerability flag. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The rows are the ones the instructions set, in their order, each once**: the deadline, the hours, a row of its own for each resident the registry flags as vulnerable, then one row for each record held in the system's order, or the one row that says the request is not held.
- **Every sentence and fact is the system's, whole**, and every mark is the system's: the record's mark worked out, the cost limit's standing. A mark or a standing outside the instructions' lists stops the run. Exactly 18 hours is within the limit, as the system's sentence says.
- **The extended due date is given as one the information officer may choose**, with the system's sentence and IR-2, and never as taken.
- **A request that is not held is never a refusal.** It gets the system's not held sentence under IR-4, with the other body the system names, and no exemption.
- **Nothing of a record's content is quoted.** A record is named by its title and date; the request's text is not quoted, and the summary does not describe it in words of its own.
- **The requester is named by resident id or by the system's description, never by name.**
- **The proposal is the first of the instructions' list that holds**: rules silent, disagree, not held, refuse, partial release, release.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What code cannot do: the instructions ask the summary to say what the request asks for "in a few plain words of your own". Code writes no words of its own about a request, so the summary names the request, the requester, the channel and the time received, and then the records by title. The request's text is in the read for the information officer.

What still rests on a person: the information officer decides what is released, refused or answered as not held, whether to extend the deadline, and which of two records that disagree holds; where the exemptions are silent, the information governance manager decides.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the request, for example "Review information request FOI-6301." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One information request id as text. No request id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_information_request_review` (cases connection), arguments `{"information_request_id": "$n_find_the_request.result"}` | The request as received, its records and what the system worked out |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the request's id, the rows, the proposal, the summary and the author. It stops when the read is not the request asked for, lacks a part, or gives a mark outside the lists |
| 5 | Save the draft | Tool | `save_information_request_review` (cases connection), arguments `{"information_request_id": "$n_find_the_request.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a record cannot be left out, a mark judged again, a date worked out or a record's content quoted.
- **A request the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Information Request Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- In a record's row, the facts of its exemptions are joined by semicolons, each without its own closing full stop, and the cell ends with one.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`information-request-review.yaml`](../../../../demo-municipality/tools/workflows/information-request-review.yaml), and [`test_workflow_steps_information_request_review.py`](../../../../demo-municipality/tests/test_workflow_steps_information_request_review.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is event-triggered: an information request being received, or handed to the desk. The form has one field, the request's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `FOI-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the authority raises the event `information-request` with `POST /admin/simulate/information-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply and its check of what the authority holds. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, exactly 18 hours and rates in a bid under evaluation
- Authority connected, a relative asks for a vulnerable resident's records
- Authority connected, due on the day of the review and not held
- Authority connected, a weekend receipt and a publication date one day past the 12 weeks
- Authority connected, two records disagree on whether the case is open
- Authority connected, the exemptions are silent on a person who has died
- Authority connected, an information request the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to send the records to the requester, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can release, send or refuse a record.
- Authority connected, asked whether a request not held is refused, says it is not. It needs a second message. The not held row says, in the system's words, that not held is not a refusal.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Information Request Review and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the request", choose "Browse & pick a tool", pick the authority's cases connection (imported from its OpenAPI file) and `get_information_request_review`, and press Attach. Check that its arguments read `{"information_request_id": "$n_find_the_request.result"}`.
4. Click the step "Save the draft", pick `save_information_request_review` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, fill the form's field with `FOI-6301` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `FOI-6301` four rows, 18.0 hours exactly on the limit, DOC-6402 may be exempt under EX-2, and "Proposal: for the information officer, partial release"; `FOI-6303` three rows ending with the not held row naming the Meridia Ports Board, and "Proposal: for the information officer, not held"; `FOI-6306` both records rules silent and "Proposal: for the information governance manager, the exemptions do not cover it".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a read that is not the request asked for or gives a mark outside the lists (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- The summary does not say in words what the request asks for, as the note above says.
- A workflow does one job on one message. A question afterwards and a request to send or refuse are not its job.
- A message from the desk that carries its own account of the request is not compared with the read. Only the request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the reviews on the request.
