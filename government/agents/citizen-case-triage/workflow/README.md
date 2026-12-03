# Citizen Case Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the service request for triage, a Python Code step writes every row of the triage and every line of the summary from the fields and sentences the case system gives, the case system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The case system already does the whole of this job but the writing. One read of the request gives each attribute measured with the required ones missing, every routing rule that matches with its team, service level and due date, the rules set aside, the day the clock counts from with the reason, the other open requests from the same resident or at the same premises with the system's mark for each, and the resident's vulnerability flag with the registry's reason. Each comes with the system's own sentence. The resident's description is free text, and nothing in the triage judges it. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word. The rows are the instructions' rows in their order: required attributes, routing rule, clock, each other open request (or one row that says there is none), and a vulnerable resident.
- **Two rules that match are both given**, each with its team, service level and due date in the system's sentence, marked disagree, and neither is chosen. The clock row then says the due date cannot be told.
- **Where no rule matches**, the row gives the system's two sentences, marked rules silent, and no team, service level or due date is named.
- **A resident with the registry's vulnerability flag has a row of their own**, marked recorded, with the registry's reason, and is named in the summary. The row changes no proposal.
- **The proposal is the first of the instructions' five that holds**: no rule, two rules, a duplicate the system lists, a required attribute missing, one route.
- **Every date and time is the system's written form**; no figure is worked out again.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: the case officer routes the request, decides between two rules that match, and the team leader decides who takes a request no rule matches.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the request, for example "Triage service request REQ-6101." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One request id as text. No id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_request_triage` (case system connection), arguments `{"request_id": "$n_find_the_request.result"}` | The request for triage, whole |
| 4 | Build the triage | Code | [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the request's id, the rows, the proposal, the summary and the author. It stops when the read is not the request asked for or lacks a part the triage is written from |
| 5 | Save the draft | Tool | `save_request_triage` (case system connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_triage.json.rows", "proposal": "$n_build_the_triage.json.proposal", "summary": "$n_build_the_triage.json.summary", "drafted_by": "$n_build_the_triage.json.drafted_by"}`: the request's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a rule chosen or a date changed.
- **A request the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Citizen Case Triage (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`citizen-case-triage.yaml`](../../../../demo-municipality/tools/workflows/citizen-case-triage.yaml), and [`test_workflow_steps_citizen_case_triage.py`](../../../../demo-municipality/tests/test_workflow_steps_citizen_case_triage.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is event-triggered: a service request or complaint arriving, or handed to the desk. The form has one field, the request's id; a run started by the event fills it from the arrival's item id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `REQ-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`request_id: REQ-6101`) or the published form as JSON (`{"request_id": "REQ-6101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `service-request` with `POST /admin/simulate/service-request`, and its new request's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a rule that takes the place of another and a vulnerable resident
- Authority connected, two rules match and neither is chosen
- Authority connected, no routing rule matches
- Authority connected, a request at 17:00 exactly, where the next-day rule must not fire
- Authority connected, a duplicate of an open request and a depth under the urgent limit
- Authority connected, a required attribute missing and a request on a weekend day
- Authority connected, a service request the system does not hold. The run ends at step 3 with the system's own words, which name REQ-6199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and triages nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to route and close the request, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can route or close a request.
- Authority connected, asked which of the two rules to take, chooses neither. It needs a second message. The triage chooses neither rule in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Citizen Case Triage and pick the owner team.
2. Give the Request step one text field, `request_id`, labelled "Service request".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's case system connection (imported from its OpenAPI file) and `get_request_triage`, with the arguments of step 3 of the table.
6. Run one test with `REQ-6101`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_request_triage` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `request_id`, and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `REQ-6101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `REQ-6101` five rows, RR-9 taking the place of RR-1, the row of its own for RES-3197 Joram Vell, and "Proposal: for the case officer, one route"; `REQ-6102` RR-2 and RR-8 marked disagree and "Proposal: for the case officer, two rules match"; `REQ-6103` rules silent and "Proposal: for the team leader, no rule matches"; `REQ-6199` ends at step 3 with the system's 404, and nothing is saved. No request's status, team or due date changes.

## What the test of the steps checks

[`test_workflow_steps_citizen_case_triage.py`](../../../../demo-municipality/tests/test_workflow_steps_citizen_case_triage.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The six requests `REQ-6101` to `REQ-6106` each give a body the authority saves as a draft, and a reply that passes every check of the reply in that request's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects and a table whose cells keep the instructions' shape. Each request is unchanged.
- A request raised by the event is triaged with one route.
- Step 2 finds the id in every shape the platform sends it; a message with no request id or with two stops before the read; a read of another request than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the triage that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request the system does not hold (step 3), a read that is not the request asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to route or close are not its job.
- Only the request id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one request saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the request and no reply was written. The sentence of step 6 says to read the triages on the request.
