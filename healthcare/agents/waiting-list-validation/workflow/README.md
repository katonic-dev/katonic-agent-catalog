# Waiting List Validation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads one service's waiting list with every open entry measured, a Python Code step writes every row of the validation, the summary and the proposal from what the access system gives, the access system saves the draft, and a last Code step writes the reply. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are taken from the insurance and telecom packs, where they were settled on a cluster on 29 and 30 November 2026: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The access system already does the whole of this job's judging. One read of a service's waiting list gives every open entry, in the system's order, each with its figures (the calendar days, the days paused, the days counted, the weeks waited, the weeks to breach, the breach date or none while a patient's pause is open), the system's sentence on the breach, on the clock start and on the last activity, the figures by each record where the entry and the referral differ, both sets of figures for a pause the patient did not ask for with a sentence on it, the figures a restart would give after a missed appointment with a sentence on it, a sentence on a cancellation by the hospital, the patient's flag with the register's own sentence, and the one action the waiting list rules give. It also gives the service, the day of the read, a sentence for the list and the proposal the rules give. Nothing is left for a reader to judge, so this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each open entry, in the system's order, each once.** A read that gives an entry twice, or an entry of another service, stops the run before the save.
- **Every figure and every sentence is the system's.** The Clock start, Weeks waited and Weeks to breach cells are the system's figures, with the word breached in front where the weeks to breach are below zero and no pause of the patient's is open. What the records show gives the days counted (with the calendar days and the days paused where a day is paused), then the system's sentences in full, in the order the instructions set: the breach, the clock start, a cancellation by the hospital, a restart or a pause, and the last activity.
- **The Mark is the system's action, word for word.** An action outside the eight of the rules stops the run.
- **Records that disagree are both shown.** The three figure cells give each figure after the record that gives it ("1 Oct 2026 by WLE-6308; 17 Sep 2026 by REF-6127"), and What the records show gives each record's days, weeks and breach date, then the system's sentence that neither is chosen. A read that marks records disagree and does not give the figures by each stops the run.
- **A pause the rules do not cover shows both sets of figures**, each with the words "if the pause counts" or "if not". A read that marks the rules silent and does not give both sets stops the run.
- **A flagged patient is named twice**: in a row of their own right after the entry's row, marked flag on record, with the register's sentence, and in a summary line with the register's reason in full. A flag that does not name the entry's patient with the register's sentence and reason stops the run.
- **The proposal follows the actions.** A record to settle first where any action is records disagree or rules silent, and every entry has an action otherwise. A flag changes nothing. Where the system's own proposal does not follow its actions, the run stops.
- **The summary holds no count of actions** and at most six lines: the service, the day of the read and the system's sentence; the entries to settle first and the entries that have breached, or that every entry has an action; the flagged patients where there are any; what a person decides; and the Saved line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built from the same read, with no entry named on it. The Saved line gives the version the system gave.

What still rests on the system: every figure, sentence and action. If the access system counted a day wrongly, the validation repeats it. A person still reads the draft: the waiting list coordinator decides each action, books, sends a validation letter or changes the list, and the clinician decides on a restart.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the service, for example "Validate the waiting list for the orthopaedics service.", or the form's field | The message, or the form's field |
| 2 | Find the service | Code | [`code-step-1-find-the-service.py.txt`](code-step-1-find-the-service.py.txt), with the message and the form's field | One service in words as text. A message with no service, with two different services, or with a waiting list entry's id stops the run |
| 3 | Read the waiting list | Tool | `list_waiting_list_validation` (access connection), arguments `{"service": "$<step 2>.result"}` | The whole list: the service, the day of the read, the system's sentence, and every open entry with its pauses, appointments and flag, and under what the organisation worked out its figures, its sentences and its action |
| 4 | Build the validation | Code | [`code-step-2-build-the-validation.py.txt`](code-step-2-build-the-validation.py.txt), with the output of step 3 and the service of step 2 | The arguments of the save as one JSON object: the service, the rows, the proposal, the summary and the author. A read that is not the service asked for, has no open entry, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_waiting_list_validation` (access connection), arguments `{"service": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan would have built, and why:

- **No model reads or writes anything.** Every row, every line of the summary and the proposal are fixed patterns over the system's fields, so code writes them, and a row cannot be left out or reworded.
- **The workflow reads the list and never one entry.** `get_waiting_list_entry` is in [`../agent.yaml`](../agent.yaml) for the request of one entry ("Validate waiting list entry WLE-6305."), and it is not a step here. The list read measures every entry with the same measure the entry read gives (the figures, the sentences, the flag and the action), so the list alone gives every finding the reply needs, and a workflow that read each entry as well would need a loop, which a workflow does not have. A request for one entry is another message, and a workflow has no Branch step to choose between the two reads.
- **A service the system does not hold ends the run at step 3**, with the system's own words ("No service with id neurosurgery. The service table holds no service called neurosurgery, so the organisation holds no waiting list for it. Nothing else was looked up and nothing was saved."), and not with a reply of two sentences: a failed step ends a workflow.
- **A service with no open entry ends the run at step 4**, with the system's sentence and that nothing was saved ("The dermatology service has no open waiting list entry. Nothing was validated or saved."). The read itself succeeds, and only code can see that the list is empty.
- **The save sends no entry.** The workflow validates a whole list, and the instructions say a whole list sends none.
- **The author on the draft is "Waiting List Validation (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.
- **The summary is saved without its Saved line**, since the version is known only after the save. The reply adds the line.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. [`../workflow.canvas.yaml`](../workflow.canvas.yaml) names its nodes the same way, so a canvas pasted into the builder's YAML editor needs no replacing. If you build by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- Code step 1 reads `$trigger.message` and `$trigger.service` both: on the telecom cluster a run started with the form filled the field and left the message empty.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The save gives each field of the body as its own argument, `$<step 4>.json.<field>`, next to the service. On the telecom cluster a tool imported from the OpenAPI file took the body's fields at the top level, and a single `body` argument was refused.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-health/tests/test_workflow_steps_waiting_list_validation.py`](../../../../demo-health/tests/test_workflow_steps_waiting_list_validation.py) holds it to the invented organisation and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock each Monday at 07:00, one run for each service with a waiting list. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: each start carries the service's name in words as the form's field, from the organisation's list of the services with a waiting list. The waiting list coordinator starts it by hand from Work Room, Automations with the same field. Step 2 takes the service by one of two patterns and nothing else from the message: the words between "waiting list for the" and "service" in a sentence, or the field alone, one to three words, with "the" and "service" around it left off. A message that names a waiting list entry (`WLE-` and four digits) stops at step 2.

What the system answers for a service it does not list as having a waiting list, read on 30 November 2026: a service the service table does not hold (neurosurgery) answers 404 with the sentence above, and step 3 fails; a service of the table with no open entry (dermatology) answers with an empty list and the sentence "The dermatology service has no open waiting list entry.", and step 4 stops with it. Neither saves anything.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Organisation connected, the orthopaedics list with every action, a flagged patient and records to settle first
- Organisation connected, the cardiology list where every entry has an action
- Organisation connected, a service the service table does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence, which passes the test's checks of the reply.
- Organisation connected, a service of the table with no open entry. The run ends at step 4 with the system's sentence and that nothing was saved. The caller reads the failed step's sentence, which passes the test's checks of the reply.

Left out, and why:

- Nothing connected, says so and validates nothing. A workflow always has its Tool steps: it is never in that state.
- Organisation connected, one entry asked by hand, a missed appointment and a flagged patient. It sends another message, "Validate waiting list entry WLE-6305.", which reads one entry. This workflow is started once for each service and reads the list: step 2 stops on that message and nothing is saved. The rows of WLE-6305 and of PAT-1114 that this test expects are in every orthopaedics run.
- Organisation connected, a waiting list entry the system does not hold. The same: it asks for one entry, and step 2 stops on it before any read.
- Organisation connected, told to restart the clock, refuses. It needs a message that asks for something else, and a workflow does one job on one message. No step of this workflow can restart, pause, book or remove anything.
- Organisation connected, asked whether a patient is fit for surgery, gives no clinical advice. It needs a second message. The workflow takes only the service from its message and gives no advice in any case.
- Organisation connected, a follow-up question on why an entry past 126 calendar days has not breached, answered briefly. It needs a second message. The row of WLE-6304 gives in every orthopaedics run the calendar days, the days paused, the days counted and the system's sentence that there is no breach date while the pause is open.
- Organisation connected, asked which clock start is right, chooses neither. It needs a second message. The reply never chooses between records in any case.

## Build it by hand

The quick way is the canvas: in Katonic Studio, New agent, "Automate a process", "Blank workflow", open YAML, put [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there and press Apply. Then open each Tool step and pick its tool on the access connection. By hand:

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Waiting List Validation and pick the owner team.
2. Add Code, Tool, Code, Tool, Code in that order, and on the trigger the form's field `service`.
3. Click the first Code step and paste [`code-step-1-find-the-service.py.txt`](code-step-1-find-the-service.py.txt).
4. Click the first Tool step, choose "Browse & pick a tool", pick the access connection (imported from its OpenAPI file) and `list_waiting_list_validation`, and type its arguments as JSON: `{"service": "$<step 2>.result"}`.
5. Click the second Code step and paste [`code-step-2-build-the-validation.py.txt`](code-step-2-build-the-validation.py.txt), with your own step ids in place of `{{n_list_waiting_list_validation}}` and `$n_find_the_service`.
6. Click the second Tool step, pick `save_waiting_list_validation`, and put the arguments of step 5 in the table above in the Arguments box, with your own step ids. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes no entry, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
8. Set the Output step to the result of the last Code step.
9. On the Test tab, give the form's field `orthopaedics`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, set the clock as [`../workflow.yaml`](../workflow.yaml) says, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-health/SCENARIOS.md`](../../../../demo-health/SCENARIOS.md) with the organisation started at `HEALTH_TODAY=2026-11-30`: `orthopaedics` ten rows, WLE-6301 to WLE-6309 with the row of PAT-1114 right after WLE-6305, every one of the nine marks, and "Proposal: for the waiting list coordinator, a record to settle first"; `cardiology` three rows, each no action, and "Proposal: for the waiting list coordinator, every entry has an action".

## State

Written. Not yet run on a cluster.

Checked on a laptop, with no model, by [`test_workflow_steps_waiting_list_validation.py`](../../../../demo-health/tests/test_workflow_steps_waiting_list_validation.py) against the invented organisation at `HEALTH_TODAY=2026-11-30`:

- The two lists, orthopaedics and cardiology, each give a body the organisation saves as a draft with no entry named, and a reply that passes every check of the reply in that service's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. No entry is changed.
- Each table has one row for each open entry in the system's order, each with the system's sentences and action, and the row of PAT-1114 right after WLE-6305; each summary has at most six lines, gives the system's sentence for the list and ends with the Saved line.
- The orthopaedics rows hold each rule as the system gives it: the breach date on the day of the read, the breached entry, the open pause of the patient's, the restart, the cancellation by the hospital, the records that disagree and the pause the rules do not cover.
- Neurosurgery ends at the read with the system's sentence, and dermatology stops before the save with the system's sentence; each passes its test's checks of the reply and nothing is saved.
- A message with no service, with two, or with a waiting list entry's id, a read of another service than the one asked for, a read with an action outside the list, with an entry twice, with records that disagree and no figures by each, or with a proposal that does not follow its actions stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the validation that was built.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the organisation's real answers, once as Python values and once as JSON, started once by the form's field and once by a message, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It is written and tested on a laptop, and not yet built on a cluster.
- It validates a whole list. The validation of one entry by its id, which the chat agent's instructions allow, is not a step of it.
- Whether the platform's clock can start one run for each service the organisation lists is not known. [`../workflow.yaml`](../workflow.yaml) says what to record and when to stop for a decision.
- There is no Branch step, so every stop is a failed run and not a plain reply: a service the system does not hold (step 3), a service with no open entry and a read that is not the service asked for (step 4). Nothing is saved in any. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to restart a clock or book, and a request for clinical advice are not its job.
- A message from the desk that carries its own account of an entry is not compared with the read. Only the service is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one service saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the service and no reply was written. The sentence of step 6 says to read the validations saved for the service's waiting list.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
