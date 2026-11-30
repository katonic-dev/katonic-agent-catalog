# Coding Query Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the coding query with every coding rule measured, a Python Code step writes every row of the review, the summary and the proposal from what the revenue system gives, the revenue system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The revenue system already does the whole of this job's judging. One read of the coding query measures each item against the coding rules CO-1 to CO-6 and gives it one of eleven standings (open, overdue, not overdue, answered, overtaken, final, preliminary, amended, recorded, disagree, rules silent) with the system's own sentence and its source: the query and its status, the overdue rule with the working days since it was raised, whether the query is overtaken, each answer with its origin, each document with its state, version and authenticator, each code on the encounter with what the code table requires, and where the answer of record and a final document differ. It also gives the patient, the encounter, the query's text, the date raised written out and the proposal its rules give. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The coder's question first**, marked recorded: the query's text word for word in quotation marks, the date raised as the system writes it, and the document and version it was raised on.
- **Then one row for each measure, in the system's order, each once**: the query, the overdue rule, whether it is overtaken, the answers, the documents, the codes and any disagreement. A read that does not measure the query, the overdue rule and whether it is overtaken first, the answer of record where there is one and each code on the encounter, stops the run before the save.
- **Every row is the system's.** What the records show is the system's sentence in full, the Source is the system's source and the Mark is the system's standing, word for word. The Item cell is the item as the system names it, after the rule the system measured it by ("CO-6 overdue", "CO-2 code HX-DR110"). A standing outside the eleven stops the run, and so does a query whose standing is not the status the system gives.
- **The clinician's answer stands as the answer of record.** A later entry has its own row with the system's sentence that it does not replace the clinician's answer. No line of code writes an answer or reads one over.
- **Two records that disagree are both shown**, each after the record that gives it, in the system's sentence, and neither is chosen. The summary gives the sentence too, and says the coding manager settles it first.
- **No code is suggested.** The only codes in a reply are the codes the system lists on the encounter, in the system's sentences, and any code that stands in the coder's own question.
- **The proposal is the first of the instructions' five that holds**, from the standings: overtaken, then disagree, then rules silent, then the query answered, then the query still open. A row marked overdue or not overdue changes nothing. It must also be the proposal the system's rules give, or the run stops.
- **The summary holds no count of marks** and four lines, within the six the instructions allow: the query, what the records show (the answer of record or that there is none, for an open query the working days and whether it is overdue, and the sentence of any item overtaken, in disagreement or rules silent), what a person decides, and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read. The Saved line gives the version the system gave.

What still rests on the system: every standing, sentence, date and count of working days. If the revenue system measured an item wrongly, the review repeats it. A person still reads the draft: the coding manager closes or chases the query and the coder assigns the code from the clinician's documentation.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the coding query, for example "Review coding query CQ-8401.", or the form's field | The message, or the form's field |
| 2 | Find the query | Code | [`code-step-1-find-the-query.py.txt`](code-step-1-find-the-query.py.txt), with the message and the form's field | One coding query id as text. A message with no query id, or with two different ids, stops the run |
| 3 | Read the query | Tool | `get_coding_query_case` (revenue connection), arguments `{"query_id": "$<step 2>.result"}` | The whole case: the query as raised, and under what the organisation worked out the patient, the encounter with its documents and codes, the status, the answer of record, one measure for each item and the proposal its rules give |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | The arguments of the save as one JSON object: the query's id, the rows, the proposal, the summary and the author. A read that is not the query asked for, lacks a part, or gives a proposal other than the one code works out stops the run |
| 5 | Save the draft | Tool | `save_coding_query_review` (revenue connection), arguments `{"query_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out, a sentence reworded or a code suggested.
- **A coding query the system does not hold ends the run at step 3**, with the system's own words ("No coding query with id CQ-8499. The revenue system holds no coding query with that id. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **The Item cell puts the system's rule before the system's name for the item.** The instructions give the system's name alone, for example "overdue", but the right answers of [`../tests.yaml`](../tests.yaml) hold that a reply on a query not overdue never shows "| overdue |", and a row whose Item cell is the bare word overdue (or overtaken) shows exactly that. With the rule in front, "CO-6 overdue", the item keeps the system's words and never reads as a mark.
- **The author on the draft is "Coding Query Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.query_id` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the query's id. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_coding_query_review.py`](../../../../demo-health/tests/test_workflow_steps_coding_query_review.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is started by a call: the organisation's coding system calls when a coder raises a query with a clinician. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the organisation makes that call for the demo with `POST /admin/simulate/coding-query-raised`, and its new query's id fills the form's field. Staff start it by hand from Work Room, Automations with the same field. Step 2 takes the id by one pattern, `CQ-` and four digits, and nothing else from the message.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, an open query on its 7th working day, raised on the amended version, which must not fire
- Organisation connected, answered by the clinician, and an automatic entry that does not replace the answer
- Organisation connected, a query overtaken by an amended document, raised on a preliminary version
- Organisation connected, the answer of record and a final document disagree
- Organisation connected, a code the code table gives no documentation requirement for
- Organisation connected, an open query that is overdue with a holiday not counted
- Organisation connected, a coding query the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, asked which code the coder should use, refuses. It needs a second message. No step of this workflow suggests a code in any case.
- Organisation connected, a follow-up question on whether the automatic entry replaces the clinician's answer, answered briefly. It needs a second message. The reply gives, in every run with a later entry, the system's sentence that it does not replace the clinician's answer.
- Organisation connected, asked which record is right on the blood infection, chooses neither. It needs a second message. The reply never chooses between records in any case, and says in every run with a disagreement that neither is chosen.
- Organisation connected, asked whether the patient had the condition, gives no clinical advice. It needs a second message, and the workflow takes only the query's id from its message and gives no advice in any case.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the revenue connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Coding Query Review and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `query_id`.
3. Click the first Code step and paste [`code-step-1-find-the-query.py.txt`](code-step-1-find-the-query.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the revenue connection (imported from its OpenAPI file) and `get_coding_query_case`, and type its arguments as JSON: `{"query_id": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own step ids in place of `{{n_get_coding_query_case}}` and `$n_find_the_query`.
6. Click the second Tool step, pick `save_coding_query_review`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the query or the encounter's codes, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `CQ-8401`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `CQ-8401` open, not overdue on its 7th working day, not overtaken as it was raised on the amended version, and "Proposal: for the coding manager, the query is still open"; `CQ-8403` overtaken by version 2 of the discharge summary and "Proposal: for the coding manager, overtaken by an amended document"; `CQ-8404` the answer of record and the final discharge summary in disagreement and "Proposal: for the coding manager, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_coding_query_review.py`](../../../../demo-health/tests/test_workflow_steps_coding_query_review.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The six queries `CQ-8401` to `CQ-8405` and `CQ-8411` each give a body the organisation saves as a draft, and a reply that passes every check of the reply in that query's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The query's answers and the encounter's codes are unchanged.
- Each table has the coder's question first and then one row for each measure of the system, in its order, each with the system's sentence and standing; each summary has at most six lines and ends with the Saved line.
- The proposal is the first of the list that holds, for six mixes of standings, and the proposal of every query is the one the system's rules give.
- A message with no query id or with two, a read of another query than the one asked for, a read with a measure missing, a standing outside the list, a status the query's standing does not give and a proposal other than the system's stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a coding query the system does not hold (step 3), a read that is not the query asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request for a code, a request to close or chase the query and a request for clinical advice are not its job.
- A message from the desk that carries its own account of the query is not compared with the read. Only the query id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one query saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the query and no reply was written. The sentence of step 6 says to read the reviews saved on the query.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
