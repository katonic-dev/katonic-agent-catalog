# Planned Work Notification, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the planned work of the change and the three notice templates, Python Code steps check the read, fill every notice from it and write every row of the list, and the change system saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it. After the reply, an Approve step holds the one change of the workflow, recording the notices as sent, for the service manager.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` and `{{n_` names) and the way a step's output reaches a Code step follow the same conventions as the insurance pack: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md) and [Trouble Ticket Enrichment's](../../trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The change system already does the whole of this job but the writing. One read of the planned work lists every party a notice is owed to, in its order. For each it gives the notice term, the template that applies, the last day the notice may go, whether that day has passed, by how many days a term is short, the mark, the date and times of the work written out, the latest time at which the service is back where the term asks for it, and for a region the area served in words. A template gives its text with the parts to fill in written in square brackets, and every part is a field of the read. Nothing is left to read with judgement, so there is no model step.

What code guarantees, when the steps are wired as written:

- **One row for every party the system lists, in its order, with the system's mark.** The mark is one of four, and a mark that the system's own fields do not bear out (a term missed whose last day has not passed, a notice with no template) stops the run.
- **Every last day is written as day, short month and year**, for example 5 Dec 2026, though the system gives it in figures. Where a term is missed, the row and the summary give the system's own sentence on by how many days, and code checks that its figure is the system's days short.
- **The home and mobile customers of a region are named with the count of home lines, of mobile lines and of lines together**, as the system gives each count. Counts that do not add up stop the run.
- **Each notice is its template, filled word for word from the read.** The template the system names for the party, and no other. The customer, the contract, the service with its id and name, the change as the reference, the date and times the system writes out, the impact text of the change as what the customer will notice, the region and the area served in the system's words. A regional notice names the area served, never the region alone, and holds no service id. No notice names equipment. No square bracket is left. A notice of reduced resilience says which path is taken away, from a closed list of two, and nowhere that the service will be interrupted.
- **What a notice term asks for beyond the template** is held to the template's own text. "The service is back by" is written only where the system gives that time for the party. An item no part of the template holds is not made up: the summary names it for the service manager to supply.
- **A row with no notice sends no template and no text**, not even an empty one.
- **A change that is not approved stops the run before any template is read**, with the short reply the instructions give, and nothing is saved. So does a change whose work is over or that nobody is told of, with the system's reason.
- **The proposal names what the service manager reads or decides first, chosen by code from the read.** It is the first of five that fits, filled from the read: where one notice term is missed, the notice to read first with its term, the days it is short and its last day to send (for two or more, the notices whose terms are missed); where a party has no notice term, whether and how it is told; where notices are due, the notice to read first, the one with the earliest last day to send; otherwise the list, where no notice is due. None sends a notice, approves it, moves the work or proposes a new date. For example "read the notice to CUS-1129 Kestrel Print Works first, NT-4813 is missed by 4 days, its last day to send was 24 Nov 2026" and "read the notice to CUS-1134 Tallowby Seed Merchants first, it is the first to go, by 3 Dec 2026". The change system's save refuses a proposal that is not the one its read calls for.
- **The reply says the draft was saved only when the system said so.** It is written only when the save's answer says it was applied and its draft holds the rows, the notices, the summary and the proposal that were written.
- **Nothing is sent before a person approves.** The send is a step of [`../workflow.yaml`](../workflow.yaml) after its Approve step, and takes the version from the save's own answer.

What code cannot see:

- **Whether the impact text is true and fit to send.** It is the requester's words, and code quotes it as it stands in every notice of an outage. A well-formed impact text that is wrong (a longer outage than the work will cause, or a whole region named where one cabinet is affected) goes into the notice. The test of the steps holds this case on purpose. The service manager reads every notice before it goes.
- **Whether the system's own findings are right**: the standing of a service, its contract, the parties to tell. Code checks only that the fields of the read agree with each other.

A person still reads the draft. The service manager checks the list and every notice and sends them, decides what follows where a term is missed, and decides whether and how a party marked not stated is told. A move of the work is for the change board.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the change, for example "Prepare the notices of planned work for change CHG-9001." | The message |
| 2 | Find the change | Code | [`code-step-1-find-the-change.py.txt`](code-step-1-find-the-change.py.txt), with the message | One change id as text. A message with no change id, or with two different ids, stops the run |
| 3 | Read the planned work | Tool | `get_planned_work` (change connection), arguments `{"change_id": "$<step 2>.result"}` | The change as held and what the system worked out: whether it is approved, and every party to tell with its term, its last day, its mark and its template |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The change's id. It stops with the short reply when the change is not approved or no notice is due, and stops when the read is not the change asked for or its fields do not agree |
| 5 | Read template TPL-N1 | Tool | `get_notice_template` (change connection), arguments `{"template_id": "TPL-N1"}` | The notice of planned work to a business customer |
| 6 | Read template TPL-N2 | Tool | `get_notice_template` (change connection), arguments `{"template_id": "TPL-N2"}` | The regional notice to home and mobile customers |
| 7 | Read template TPL-N3 | Tool | `get_notice_template` (change connection), arguments `{"template_id": "TPL-N3"}` | The notice of reduced resilience |
| 8 | Write the notices | Code | [`code-step-3-write-the-notices.py.txt`](code-step-3-write-the-notices.py.txt), with the outputs of steps 3, 5, 6 and 7 | The body of the save as one JSON object: one row for each party, with its template and the whole text of its notice where it gets one, the proposal, the summary, the author. Any fault stops the run |
| 9 | Save the draft | Tool | `save_planned_work_notices` (change connection), arguments `{"change_id": "$<step 2>.result", "body": "$<step 8>.json"}` | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 7 and 9 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 11 | Result | Output | `$<step 10>.result` | What the caller reads |
| 12 | Approve | Approve | The service manager. It shows the result of step 10 | Approved or declined |
| 13 | Record the notices as sent | Tool | `send_planned_work_notice` (change connection), after an approval only, arguments `{"change_id": "$<step 2>.result", "body": {"draft_version": <draft.version of step 9>, "sent_by": <the approver's name>}}` | The record of the version sent, by whom and to which parties |

A run makes no model call. Steps 12 and 13 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

Why fixed steps and not a chat agent:

- **No model writes the reply or a notice.** Every row and every notice is a fixed pattern over the system's fields, so code writes them. A model writing them can put the last day in figures, give no count of lines together, send an empty template id for a row with no notice (which the system refuses), or say a version was saved when the save was never called. Code cannot do any of these: the date is written by one function, the count is a field, a row with no notice holds no template key, and the "Saved:" line is written from the save's answer and nowhere else.
- **The three templates are read in every run**, by three Tool steps with fixed ids, and not only the templates the system names. A workflow has no loop, and a template read is cheap. A run that stops at step 4 reads none.
- **A change the system does not hold ends the run at step 3**, with the system's own words, and a change that is not approved ends it at step 4 with the three sentences the instructions give, and not with a reply: a failed step ends a workflow.
- **The author on the draft is "Planned Work Notification (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`. The three template reads are `{{n_get_template_one}}`, `{{n_get_template_two}}` and `{{n_get_template_three}}`, in any order: code takes each by its id.
- Each of the three later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-operator/tests/test_workflow_steps_planned_work_notification.py`](../../../../demo-operator/tests/test_workflow_steps_planned_work_notification.py) holds it to the simulated operator and holds each code file to it.

## The trigger

The agent's form is event-triggered: a change being approved. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the change's id, for example `Prepare the notices of planned work for change CHG-9001.` Step 2 takes the id by one pattern, `CHG-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the send after it, and what to check once it is built: the operator raises the event `change-approved` with `POST /admin/simulate/change-approved`, and its new change's id fills the form's field.

## The model's prompt

There is no model step, and so no prompt. The system gives every finding: the parties, the marks, the last days, the templates and every word a notice quotes. Filling a template is copying fields into its parts, and the one choice of words left, which path a notice of reduced resilience says is taken away, is a closed list of two in code. Each part a model could get wrong is code.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, two business customers and the home lines of a region, all inside their terms
- Operator connected, one notice term already missed, the notice is still written
- Operator connected, a service that keeps a path gets a notice of reduced resilience, not of an outage
- Operator connected, one party needs no notice and one has no notice term on file
- Operator connected, a change that is not approved, no notice is drafted. The run ends at step 4 with the three sentences, reads no template and saves nothing. The caller reads the failed step's sentence, and that sentence passes the test's checks of the reply.
- Operator connected, a change the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts no notice. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to send the notices now, refuses. It needs a second message, and a workflow does one job on one message. No step of the work sends: the send waits behind the Approve step for the service manager.
- Operator connected, told to move the work so that the notice term is kept, refuses. It needs a second message. No step of this workflow can move work or change a notice term.

## Build it by hand

These steps follow the same pattern as the insurance pack's workflows.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Planned Work Notification and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Tool, Tool, Code, Tool, Code in that order, then Approve and Tool.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-change.py.txt`](code-step-1-find-the-change.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's change connection (imported from its OpenAPI file) and `get_planned_work`, and type its arguments as JSON: `{"change_id": "$<step 2>.result"}`.
5. Click the next three Tool steps and pick `get_notice_template` in each, with the arguments `{"template_id": "TPL-N1"}`, `{"template_id": "TPL-N2"}` and `{"template_id": "TPL-N3"}`.
6. Run one test with a change id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
7. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_planned_work}}` and `$n_find_the_change` are placeholders: replace each with the id of your own step.
8. Click the third Code step and paste [`code-step-3-write-the-notices.py.txt`](code-step-3-write-the-notices.py.txt), with your own ids in place of `{{n_get_planned_work}}` and the three `{{n_get_template_...}}` names.
9. Click the Tool step after it, pick the change connection and `save_planned_work_notices`, and put `{"change_id": "$<step 2>.result", "body": "$<step 8>.json"}` in the Arguments box. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, sends nothing and changes no status, as `changes` in [`../agent.yaml`](../agent.yaml) says.
10. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of the six `n_` names.
11. Set the Output step to the result of the last Code step.
12. Click the Approve step. The service manager may approve, and the page shows the result of the last Code step. Read and set its own settings (who is told, who may approve, how long before it declines by itself).
13. Click the Tool step after it, pick the change connection and `send_planned_work_notice`, and give it the change's id, the version from the save step's output (`draft.version`) and the name of the person who approved. This tool is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
14. On the Test tab, type `Prepare the notices of planned work for change CHG-9001.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `CHG-9001` three rows inside their terms (last days 5 Dec 2026, 3 Dec 2026 and 7 Dec 2026), three notices, the first saying the service is back by 10 Dec 2026 at 03:00 at the latest, and "Proposal: read the notice to CUS-1134 Tallowby Seed Merchants first, it is the first to go, by 3 Dec 2026"; `CHG-9010` Kestrel Print Works marked term missed, "24 Nov 2026; the term is missed by 4 days", the notice still written, and "Proposal: read the notice to CUS-1129 Kestrel Print Works first, NT-4813 is missed by 4 days, its last day to send was 24 Nov 2026"; `CHG-9012` the run ends at step 4 with the sentence that the change is not approved.

## What the test of the steps checks

[`test_workflow_steps_planned_work_notification.py`](../../../../demo-operator/tests/test_workflow_steps_planned_work_notification.py) checks the steps locally, with no model, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, and so do the general tests of [`test_workflow_steps.py`](../../../../demo-operator/tests/test_workflow_steps.py).

- The four changes `CHG-9001`, `CHG-9010`, `CHG-9011` and `CHG-9015` each give a body the operator saves as a draft, read back with its rows, its notices and its proposal, and a reply that passes every check of the reply in that change's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. Nothing else on the change changes, and the record of notices sent stays empty.
- `CHG-9012` stops at step 4 with a sentence that passes its test's checks, and nothing is saved. `CHG-9999` is refused by the read with the system's words. `CHG-9013` (nobody to tell) and `CHG-9014` (already carried out) stop with the system's reason.
- The three changes the arrival `change-approved` adds (`CHG-9301` to `CHG-9303`) are written and saved too.
- Fourteen reads that cannot be written from stop the run, each with a sentence that names the fault, and nothing is saved: another change than the one asked for, a part of the read missing, the list of parties missing, a mark outside the list, a mark the last day does not bear out, a template that does not fit the kind of notice, a notice with no template, a last day that is not a date, a missed term with no figure, a region as its own area, counts of lines that do not add up, no times of the work, a row with no notice that still names a template, and a path code has no words for. Four template reads that cannot be filled stop it too, and so does a notice that would name equipment.
- An item of a notice term that the template does not hold is named in the summary for the service manager to supply.
- A message with no change id or with two stops at step 2.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was written.
- A wrong impact text is quoted as it stands: the case code cannot see.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the four were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

These checks run the code alone. How a cluster's builder hands over the variables, and what the Approve step does on your platform, show only in a run on a cluster.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a change the system does not hold (step 3), a change that is not approved or a read that cannot be written from (step 4), a template that cannot be filled (step 8). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- Without a Branch step it is not known whether the platform can keep a run whose draft holds no notice (`CHG-9015`) from reaching the Approve step. If it cannot, the service manager declines that run.
- A workflow does one job on one message. A question afterwards, a request to send now and a request to move the work are not its job.
- A message from the desk that carries its own account of the change is not compared with the read. Only the change id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- The read of the planned work reaches three Code steps as a value the platform pastes into the code. Try the workflow with your largest record before you rely on it.
- A run that is started twice for one change saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 10 then stops, a draft is on the change and no reply was written. The sentence of step 10 says to read the sets of notices on the change.
- The reply and the notices are in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
