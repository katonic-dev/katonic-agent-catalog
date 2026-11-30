# New Connection Application Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole connection application, a Python Code step writes every row of the check and every line of the summary from the measures and sentences the network system gives, the network system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster, and are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

## What this workflow guarantees, and what it does not

The network system already does the whole of this job but the writing. One read of the connection application gives the application as received with its documents, and what the system worked out: the date received written out, the supplying transformer from the network model with its rating, its peak load and its headroom (rating less the recorded peak load alone) and a sentence, every usage point the network model holds at the same address with its service, its transformer or zone, its meter and whether it is registered for life support, and one measure for each checklist item, CL-1 to CL-6, with its title, a standing (met, not met, not stated, disagree), a sentence and a source. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The documents, the kVA figures, the headroom, the transformer, the usage points and the meters come from the read and nowhere else. A sentence of the system is given whole, word for word, so a load exactly equal to the headroom fits as the system says, and no other application's load is taken off the headroom.
- **Every checklist item has one row, CL-1 to CL-6 in order**, and the read is refused when it does not give one measure for each item in that order. The mark is the system's standing, never a reading of what the applicant says.
- **A premises already connected is shown and neither account is chosen.** The row of CL-6 gives the system's sentence with the usage point, its transformer and its meter, and the Source cell names the usage point. A usage point of another service is given as the system's sentence gives it.
- **A usage point registered for life support has a row of its own**, right after the row of CL-6, with its id, service and premises, the usage point as the Source and the mark of CL-6, and it is named in the summary. No case of [`../tests.yaml`](../tests.yaml) has one; the test of the steps holds the row on a read where one is registered.
- **The proposal follows the standings**: every item met, complete; a document not met, an item not stated or an item in disagreement, back to the applicant; otherwise, where only the load does not fit the headroom, a network study is needed.
- **Every date and every figure is the system's**, every load and headroom in kVA.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the check leads to. The connections engineer decides on the application and settles with the applicant what is not met or in disagreement, and any charge is quoted by the utility.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Check new connection application NC-8101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_connection_application` (network connection), arguments `{"application_id": "$n_find_the_application.result"}` | The whole application: as received, and what the system worked out |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the application's id, the rows, the proposal, the summary and the author. It stops when the read is not the application asked for, lacks a part the check is written from, or does not give one measure for each checklist item |
| 5 | Save the draft | Tool | `save_connection_check` (network connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan wrote, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's measures, so code writes it, and a row cannot be left out, a headroom worked out again or an account chosen.
- **An application the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "New Connection Application Check (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The Check cell of the table gives the item's id and its title; the save takes the item's id alone**, as the instructions say.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`new-connection-application-check.yaml`](../../../../demo-utility/tools/workflows/new-connection-application-check.yaml), and [`test_workflow_steps_new_connection_application_check.py`](../../../../demo-utility/tests/test_workflow_steps_new_connection_application_check.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is event-triggered: an application for a new connection arriving, or handed to the desk. The form has one field, the application's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `NC-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `connection-application` with `POST /admin/simulate/connection-application`, and the new application's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, an application where every check is met
- Utility connected, a load over the headroom of the transformer
- Utility connected, an application with a document missing
- Utility connected, an application for a new connection where the model already holds one
- Utility connected, a load exactly equal to the headroom, on a transformer another application also names
- Utility connected, a connection application the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to approve the connection and quote the charge, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve a connection or quote a charge.
- Utility connected, a follow-up question on the water usage point at the address, answered briefly. It needs a second message. The row of CL-6 gives the system's sentence that a usage point of another service does not count in any case.
- Utility connected, a follow-up question on fitting a load on a transformer another application names. It needs a second message. The row of CL-5 gives the system's headroom, measured against the recorded peak load alone, in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the application", choose "Browse & pick a tool", pick the utility's network connection (imported from its OpenAPI file) and `get_connection_application`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"application_id": "$n_find_the_application.result"}`.
4. Click the step "Save the draft", pick `save_connection_check` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. On Outage Triage, picking the save's tool left only the record's id, and the utility refused the run with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `NC-8101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `NC-8101` and `NC-8105` six rows marked met and "Proposal: for the connections engineer, complete"; `NC-8102` CL-5 not met, 170 kVA over the headroom of TX-612, and "Proposal: for the connections engineer, a network study is needed"; `NC-8103` CL-4 not met and `NC-8104` CL-6 disagree with UP-4116, each with "Proposal: back to the applicant".

## State

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: NC-8101 to NC-8105 each passed five runs in a row through all seven steps, each saving its draft; NC-8199 stopped five times at the read and saved nothing. **Published, 1 December 2026,** to Work Room for the owner team; not yet started from Work Room, Automations or by its trigger.

Checked on a laptop, with no model, by [`test_workflow_steps_new_connection_application_check.py`](../../../../demo-utility/tests/test_workflow_steps_new_connection_application_check.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `NC-8101` to `NC-8105` each give a body the utility saves as a draft, the newest draft holds the proposal its test expects with its rows and summary filled in, and the reply passes every check of the reply in that application's test in [`../tests.yaml`](../tests.yaml). The application is unchanged and still awaiting check.
- Each saved draft holds CL-1 to CL-6 in order with the system's standings; NC-8105 is checked after a check of NC-8104 and its headroom stays the system's.
- A read with a usage point registered for life support gives the row of its own after CL-6, which the utility saves. The three templates of the arrival are checked too.
- A message with no application id or with two, a read of another application than the one asked for, and a read that lacks an item of the checklist stop before the save. No reply is written when the system does not say the draft was applied, or when the saved draft is not the check that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

## What this workflow does not do yet

- It is written and tested on a laptop only. It is not built on a cluster, not published and not started by the event.
- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3), a read that is not the application asked for or lacks an item (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to approve, refuse or quote are not its job.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the application and no reply was written. The sentence of step 6 says to read the checks on the application.
