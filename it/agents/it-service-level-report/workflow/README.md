# IT Service Level Report, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the service level run, a Tool step reads it with every measure the service desk system works out, a Python Code step writes every row of the service level report and every line of its Summary from the fields and sentences the system gives, the service desk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The service desk system already does the whole of this job but the writing. One read of a service level run's review gives the run as made and what the system worked out: one measure for each line of the report, with its name, a standing in the words of the marks, a sentence and a source. The minutes on a ticket's clock, the targets of its priority, the minutes a service was down and the reason on record are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Exactly on a limit is met.** 90 percent within target meets a level, the minutes allowed meet the availability, and a time on a target is within it, each with the system's sentence that says so.
- **No reason is written.** A miss gives the reason on record, or is marked as having none.
- **Rules silent is never met or missed.** The Summary names a ticket resolved twice to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the report leads to. The service owner decides whether it is signed off, the lead of the support group puts a missing reason on record, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `service_level_run_id`, or one message that names the service level run, for example "Prepare the service level report of run SLR-8601." | The message, with the form's field after it |
| 2 | Find the service level run | Code | [`code-step-1-find-the-service-level-run.py.txt`](code-step-1-find-the-service-level-run.py.txt), with the message | The service level run's id as text, such as SLR-8601. No id, or two different ones, stop the run |
| 3 | Read the service level run | Tool | `get_service_level_run_review` (servicedesk connection), arguments `{"service_level_run_id": "$n_find_the_service_level_run.result"}` | The service level run whole: the record as held and what the system worked out, with every measure |
| 4 | Build the report | Code | [`code-step-2-build-the-report.py.txt`](code-step-2-build-the-report.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the service level run's id, the rows, the proposal, the Summary and the author. It stops when the read is not the service level run asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_service_level_report` (servicedesk connection), arguments `{"service_level_run_id": "$n_build_the_report.json.service_level_run_id", "rows": "$n_build_the_report.json.rows", "proposal": "$n_build_the_report.json.proposal", "summary": "$n_build_the_report.json.summary", "drafted_by": "$n_build_the_report.json.drafted_by"}`: the service level run's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the service owner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A service level run the system does not hold ends the run at step 3**, with the system's own words, which name the service level run and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "IT Service Level Report (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`it-service-level-report.yaml`](../../../../demo-company-it/tools/workflows/it-service-level-report.yaml), and [`test_workflow_steps_it_service_level_report.py`](../../../../demo-company-it/tests/test_workflow_steps_it_service_level_report.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the service desk system makes the monthly service level run of a service, the arrival `service-level-run` calls the workflow's webhook with the service level run's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the service level run, which is required. A run prepares the report of one service level run.

Step 2 takes the service level run's id by one pattern (`SLR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the service level report of run SLR-8601.", the form's field after its id (`service_level_run_id: SLR-8601` or `service_level_run_id SLR-8601`), the form as JSON text (`{"service_level_run_id": "SLR-8601"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a service that meets every level, with the resolution level at exactly 90 percent and one miss with its reason on record
- Company connected, a tier 1 service down for exactly the 45 minutes its tier allows
- Company connected, a tier 1 service that missed the availability and the resolution level, with the reason on record
- Company connected, a miss with no reason on record, which goes back to the lead of the support group
- Company connected, a ticket resolved twice, which the rules hold nothing for
- Company connected, a service level run the system does not hold

Left out, and why:

- Nothing connected, says so and reports nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to sign the report off and to write the missing reason, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can sign a report off or change a ticket.
- Company connected, a follow-up question on a level at exactly 90 percent, answered briefly. It needs a second message. The resolution row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `service_level_run_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the service level run", choose "Browse & pick a tool", pick the company's servicedesk connection (imported from its OpenAPI file) and `get_service_level_run_review`, and press Attach. Check that the arguments read `{"service_level_run_id": "$n_find_the_service_level_run.result"}`.
4. Click the step "Save the draft", pick `save_service_level_report` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `service_level_run_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SLR-8601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SLR-8601, every level met, "Proposal: for the service owner, ready to sign off, every level met"; SLR-8602, every level met, "Proposal: for the service owner, ready to sign off, every level met"; SLR-8603, Availability missed and Resolution missed, "Proposal: for the service owner, ready to sign off, with a level missed"; SLR-8604, First missed and SDT-5406 no reason on record, "Proposal: for the service owner, not ready to sign off until each miss has its reason on record"; SLR-8605, SDT-5502 rules silent, "Proposal: for the IT manager, the rules do not cover a ticket".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a service level run the system does not hold (step 3), a message without one service level run id (step 2), a read that is not the service level run asked for or does not agree with itself (step 4). Nothing is saved in any of these. The service owner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to sign the report off, change a ticket or write a reason, are not its job.
- A message that carries its own account of the service level run is not compared with the read. Only the service level run's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one service level run saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the service level run and no reply was written. The sentence of step 6 says to read the drafts saved on the service level run.
