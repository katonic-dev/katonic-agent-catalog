# Information Request Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the information request with its records, deadline and exemptions worked out, a Python Code step writes every row and every line of the summary from the fields and sentences the case system gives, the case system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The case system already does the whole of this job but the writing. One read of the request gives the day the clock counts from and the statutory due date with the working days left, the extension the information officer may choose, the hours by record against the cost limit, each record held with every exemption the records point to (its standing and the system's fact) and the mark worked out, the sentence where no record is held with any other body that holds the information, and each resident named in the records with the registry's vulnerability flag. The request's own words are free text; the review neither judges nor restates them, and names what was found by the records' titles. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: the deadline (with the extension where the system gives one, never as decided), the hours, a row of its own for each vulnerable resident, then each record held in the system's order with every exemption it points to as its id, standing and fact.
- **Each record's mark is the system's mark worked out, word for word.** Exactly 18 hours, a weekend receipt, two records that disagree and records the exemptions are silent on stand as the system gives them; neither record is chosen.
- **Not held is one row, never a refusal**, with the system's sentence naming any other body that holds the information.
- **The requester is named by resident id or the system's description**, and the request's own words are not restated.
- **The proposal is the first of the instructions' six that holds**: rules silent, disagree, not held, every record may be exempt or the hours may be, some records may be exempt, otherwise release.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the information officer decides what is released, whether an exemption applies, whether to extend the deadline and settles two records that disagree, and the information governance manager decides records the exemptions do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the information request, for example "Review information request FOI-6301." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One information request id as text. No id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_information_request_review` (case system connection), arguments `{"request_id": "$n_find_the_request.result"}` | The information request with its records, deadline and exemptions worked out |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the information request's id, the rows, the proposal, the summary and the author. It stops when the read is not the information request asked for or lacks a part the review is written from |
| 5 | Save the draft | Tool | `save_information_request_review` (case system connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the information request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **A information request the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Information Request Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`information-request-review.yaml`](../../../../demo-municipality/tools/workflows/information-request-review.yaml), and [`test_workflow_steps_information_request_review.py`](../../../../demo-municipality/tests/test_workflow_steps_information_request_review.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is event-triggered: an information request being received, or handed to the desk; a run started by the event fills the form's field from the arrival's item id. The form has one field, the information request's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `FOI-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`request_id: FOI-6301`) or the published form as JSON (`{"request_id": "FOI-6301"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The authority raises the event `information-request` with `POST /admin/simulate/information-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, exactly 18 hours and rates in a bid under evaluation
- Authority connected, a relative asks for a vulnerable resident's records
- Authority connected, due on the day of the review and not held
- Authority connected, a weekend receipt and a publication date one day past the 12 weeks
- Authority connected, two records disagree on whether the case is open
- Authority connected, the exemptions are silent on a person who has died
- Authority connected, an information request the system does not hold. The run ends at step 3 with the system's own words, which name FOI-6399 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to send the records to the requester, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can release or send a record.
- Authority connected, asked whether a request not held is refused, says it is not. It needs a second message, and a workflow does one job on one message. The not held row says so in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Information Request Review and pick the owner team.
2. Give the Request step one text field, `request_id`, labelled "Information request".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's case system connection (imported from its OpenAPI file) and `get_information_request_review`, with the arguments of step 3 of the table.
6. Run one test with `FOI-6301`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_information_request_review` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `request_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `FOI-6301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `FOI-6301` exactly 18 hours within the limit, DOC-6402 may be exempt under EX-2 and "Proposal: for the information officer, partial release"; `FOI-6302` the row of its own for RES-3172 Hester Quayle and "Proposal: for the information officer, refuse"; `FOI-6303` one row not held naming Meridia Ports Board and "Proposal: for the information officer, not held"; `FOI-6306` rules silent and "Proposal: for the information governance manager, the exemptions do not cover it"; `FOI-6399` ends at step 3 with the system's 404, and nothing is saved. No request changes.

## What the test of the steps checks

[`test_workflow_steps_information_request_review.py`](../../../../demo-municipality/tests/test_workflow_steps_information_request_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The six requests `FOI-6301` to `FOI-6306` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that request's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each request is unchanged.
- The rows keep the instructions' order; not held is one row and never a refusal; the request's own words are not restated; the extension is the officer's choice.
- A request raised by the event is reviewed and saved.
- Step 2 finds the id in every shape the platform sends it; a message with no information request id or with two stops before the read; a read of another information request than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a information request the system does not hold (step 3), a read that is not the information request asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to release, send or refuse records are not its job.
- Only the information request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one information request saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the information request and no reply was written. The sentence of step 6 says to read the reviews on the information request.
