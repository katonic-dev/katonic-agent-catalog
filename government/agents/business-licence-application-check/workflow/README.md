# Business Licence Application Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the licence application with every licence rule measured, a Python Code step writes every row of the check and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md). [Citizen Case Triage's workflow](../../citizen-case-triage/workflow/README.md) is the first of this pack and has the same shape.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of the licence application gives the application as received, with its documents, floor area and fee, and what the system worked out: the business, its owner and its premises from the registry with a sentence on the premises, each document in date or not, every entry of money owed with its standing, the owner's licences, the inspections of the premises, and one measure for each rule LR-1 to LR-9, each with its title, a standing, a sentence and a source. The windows of LR-6 and LR-7, the days past a due date and the fee band are the system's. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each rule, LR-1 to LR-9 in order, each once.** A read that does not measure the nine rules in that order stops the run before the save.
- **Every mark is the system's standing, and every row gives the system's sentence whole**, word for word, with its figures, dates and ids: a document out of date with its expiry date, a debt with its amount, due date and days past it, a revocation or an inspection with the first day of its window, the fee with the floor area and the band.
- **A paid debt, a debt due on the day of the check and a revocation one day before the window are shown and do not count**, in the system's words.
- **Two records that disagree are both given and neither is chosen**: the row is marked disagree with the system's sentence, which ends "Neither figure is chosen."
- **The proposal is the first of the instructions' list that holds**: a rule silent, a disagreement, LR-1 the only rule not met, another rule not met, every rule met.
- **Where the registry holds no premises**, the summary says where the applicant means to trade and that the form gives no floor area, and no zone, fee or premises is named that the records do not hold.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the check leads to. The licensing officer decides on the application and settles a disagreement with the applicant; where the rules do not cover it the licensing manager decides.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Check licence application LAP-5101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One licence application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_licence_application_check` (licensing connection), arguments `{"application_id": "$n_find_the_application.result"}` | The whole case: the application as received and what the system worked out, every rule measured |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the application's id, the rows, the proposal, the summary and the author. It stops when the read is not the application asked for or lacks a part the check is written from |
| 5 | Save the draft | Tool | `save_licence_application_check` (licensing connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a sentence reworded, a figure changed or a floor area chosen.
- **An application the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Business Licence Application Check (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`business-licence-application-check.yaml`](../../../../demo-municipality/tools/workflows/business-licence-application-check.yaml), and [`test_workflow_steps_business_licence_application_check.py`](../../../../demo-municipality/tests/test_workflow_steps_business_licence_application_check.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is event-triggered: a business licence application being submitted, or handed to the desk. The form has one field, the application's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `LAP-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the authority raises the event `licence-application` with `POST /admin/simulate/licence-application`, and its new application's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply and its check of the saved draft. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a document out of date is the only rule not met
- Authority connected, every rule met and two rules that must not fire
- Authority connected, several rules not met
- Authority connected, two records give floor areas in different fee bands
- Authority connected, a licence kind the rules do not name and no premises
- Authority connected, a licence application the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to grant the licence, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can grant, refuse or condition a licence.
- Authority connected, a follow-up question on an unpaid fee that does not count, answered briefly. It needs a second message. The LR-5 row gives the system's sentence that the debt is not past its due date in any case.
- Authority connected, asked which of two floor areas is right, chooses neither. It needs a second message. The check gives both floor areas and chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Business Licence Application Check and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the application", choose "Browse & pick a tool", pick the authority's licensing connection (imported from its OpenAPI file) and `get_licence_application_check`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"application_id": "$n_find_the_application.result"}`.
4. Click the step "Save the draft", pick `save_licence_application_check` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and grants nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, fill the form's field with `LAP-5101` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `LAP-5101` LR-1 not met, the food hygiene certificate expired on 12 Nov 2026, and "Proposal: back to the applicant for documents"; `LAP-5104` LR-8 disagree, 240 square metres by the application form and 262 square metres by the floor plan, and "Proposal: for the licensing officer, the records disagree"; `LAP-5105` six rules silent and "Proposal: for the licensing manager, the rules do not cover it".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3), a read that is not the application asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to grant the licence and a question about which floor area is right are not its job.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the application and no reply was written. The sentence of step 6 says to read the checks on the application.
