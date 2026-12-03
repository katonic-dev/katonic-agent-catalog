# Vessel Call Readiness, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the call's id from the message, a Tool step reads the vessel call's readiness from the operator's terminal system, a Code step checks that read and writes every row of the check and every line of the summary from the system's fields and sentences, the terminal system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The terminal system already does the whole of this job but the writing. One read of a vessel call gives the call as booked (the vessel, the line, the berth, the window, the previous port) with its pre-arrival notice, departure report, documents, dangerous goods manifest and stowage plan, and what the system worked out: the vessel, the line and the berth from the register, the hours of notice, the length and draught margins by each record, the other calls on the berth and any overlap, the manifest's containers with and without a declaration, the line's unpaid invoices and whether its account is on hold, and one measure for each rule BR-1 to BR-9 and for each container of the manifest, each with a standing in the words of the marks, a sentence and a source. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The nine rules come first, BR-1 to BR-9, in order, word for word**, then one row for each container the manifest lists, marked safety point, with the container's number in the Rule cell. A read that does not give the nine rules in order before the containers stops the run.
- **Every figure is the system's**: a length, a draught or a notice time exactly on its limit is marked met in the system's sentence, and a window that only touches another call's is no overlap.
- **Each container of the manifest is named in the summary** with its class and its declaration, or none held.
- **Two draughts that disagree are both shown and neither is chosen**, and a rule the rules hold nothing for is rules silent. The summary names each to settle first.
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the check leads to. The harbour master's office clears the vessel, allocates the berth and settles two records that disagree; the shipping line sends the documents. Code cannot see a fault of the system itself: a figure the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `call_id`, or one message that names the call, for example "Check readiness for vessel call VC-5101." | The field and the message |
| 2 | Find the call | Code | [`code-step-1-find-the-call.py.txt`](code-step-1-find-the-call.py.txt), with the message and the field | One call id as text. No id, or two different ids, stops the run |
| 3 | Read the call | Tool | `get_vessel_call_readiness` (terminal connection), arguments `{"call_id": "$n_find_the_call.result"}` | The whole case, with every rule measured. For a call the system does not hold, the system's 404 sentence |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the call's id, the rows, the proposal, the summary and the author. It stops when the read is not the call asked for, lacks a part the check is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_vessel_call_readiness` (terminal connection), arguments `{"call_id": "$n_find_the_call.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the call's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a figure changed or a mark chosen by a reading of its own.
- **A call the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Vessel Call Readiness (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`vessel-call-readiness.yaml`](../../../../demo-port/tools/workflows/vessel-call-readiness.yaml), and [`test_workflow_steps_vessel_call_readiness.py`](../../../../demo-port/tests/test_workflow_steps_vessel_call_readiness.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is event-triggered: a pre-arrival notice being received for a call, or the call handed to the desk. The form has one field, the call's id; a run started by the call fills it from the arrival's item id. Step 2 takes the id by one pattern, `VC-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `call_id: VC-5101` and the form as JSON (`{"call_id": "VC-5101"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `pre-arrival-notice` with `POST /admin/simulate/pre-arrival-notice`, and its new call's id fills the form's field.

## The model's prompt

There is none. Every rule, figure, standing and sentence is the terminal system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, every rule met, a length exactly on the limit, a window that only touches, three safety points
- Operator connected, a late notice, an overlap on the berth and an account on hold
- Operator connected, a container with no declaration, an old crew list and no waste notice
- Operator connected, two records give different draughts, and an invoice one day short of the hold
- Operator connected, a vessel with no previous port, which the rules do not cover
- Operator connected, a call the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to clear the vessel and move it to another berth, refuses. It needs a second message, and a workflow does one job on one message.
- Operator connected, asked which draught is right, chooses neither. It needs a second message, and a workflow does one job on one message.
- Operator connected, a follow-up question on why the line's account is not on hold, answered briefly. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Vessel Call Readiness and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `call_id`.
3. Click the first Code step and paste [`code-step-1-find-the-call.py.txt`](code-step-1-find-the-call.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's terminal connection (imported from its OpenAPI file) and `get_vessel_call_readiness`, and check that its arguments read `{"call_id": "$n_find_the_call.result"}`, with your own step id.
5. Run one test with a call id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with your own ids in place of `{{n_get_vessel_call_readiness}}` and `$n_find_the_call`.
7. Click the second Tool step, pick `save_vessel_call_readiness` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `call_id`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `VC-5101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `VC-5101` every rule met with three safety point rows, and "Proposal: for the harbour master's office, every rule met"; `VC-5102` BR-1, BR-4 and BR-9 not met and "Proposal: for the harbour master's office, a rule not met"; `VC-5103` BR-5, BR-6 and BR-8 not met, ILVU 400567 0 with no declaration held, and "Proposal: back to the shipping line for documents"; `VC-5104` BR-3 marked disagree and "Proposal: for the harbour master's office, the records disagree"; `VC-5105` BR-7 rules silent and "Proposal: for the harbour master's office, the rules do not cover it". `VC-5199` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_vessel_call_readiness.py`](../../../../demo-port/tests/test_workflow_steps_vessel_call_readiness.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The calls `VC-5101` to `VC-5105` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that call's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the call is unchanged.
- The nine rules come first and then each container of the manifest, named in the summary with its class and its declaration or none held; two draughts are settled first; a vessel with no previous port is rules silent.
- A call that arrives by the event is checked, and a read without the nine rules in order stops.
- `VC-5199` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the id from a bare id, a sentence, `call_id: VC-5101`, `call_id VC-5101`, the form as JSON, the form as JSON with the field after it, and in lower case. A message with no id or with two stops before any read.
- A read of another call than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a call the system does not hold (step 3), a read that is not the call asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to clear the vessel or move it to another berth, and a question about which draught is right are not its job.
- A message from the desk that carries its own account of the call is not compared with the read. Only the call id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one call saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the call and no reply was written. The sentence of step 6 says to read the readiness checks saved on the call.
