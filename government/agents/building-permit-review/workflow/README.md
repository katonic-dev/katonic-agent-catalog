# Building Permit Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the building permit application with every building rule measured, a Python Code step writes every row of the review and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md). [Citizen Case Triage's workflow](../../citizen-case-triage/workflow/README.md) is the first of this pack and has the same shape.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of the building permit application gives the application as received, with the drawings' figures, any figure the application form gives differently, the documents held, the neighbour notice and each objection, and what the system worked out: the premises from the registry with its sentence, the zone limits, the plot coverage, the materials outside the heritage palette, the last day of the comment period, each objector with the registry's vulnerability flag and its sentence, and one measure for each rule (two for BR-8 in the heritage area, materials and height), each with its title, a standing, a sentence with the margin against the limit, and a source. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for every row the system measures, in its order, each once**, and right after BR-9 a row of its own for each objector with the registry's vulnerability flag, marked vulnerable resident, with the objection as received and the registry's sentence.
- **Every mark is the system's standing**, and every Worked out cell is the system's sentence whole, word for word, with its figures, margins, dates and ids. A figure exactly on its limit is marked met because the system says so.
- **What the drawings show holds the figures of the application as received** that the rule turns on, each with its unit, and nothing worked out. Where the application form gives a height that differs from the drawings, both are given, each after the record that gives it. Where the registry holds no premises, each cell starts with the site as the application describes it, and no zone, plot or limit is named.
- **Two records that disagree are both given and neither is chosen**: the row is marked disagree with the system's sentence, which ends "Neither figure is chosen."
- **The proposal is the first of the instructions' list that holds**: a rule silent, a disagreement, a rule not met, every rule met. A row marked does not apply or vulnerable resident changes nothing here.
- **Every date is written as day, short month and year.** No working day is counted and no date is worked out: the comment period's last day is the system's.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the review leads to. The building control officer decides on the application and weighs each objection; where the records disagree the officer settles it with the applicant, and where the rules are silent the officer decides how the application is dealt with. No step judges an objector or an objection.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Review building permit application BPA-5301." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One building permit application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_building_permit_review` (licensing connection), arguments `{"application_id": "$n_find_the_application.result"}` | The whole case: the application as received and what the system worked out, every rule measured |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the application's id, the rows, the proposal, the summary and the author. It stops when the read is not the application asked for or lacks a part the review is written from |
| 5 | Save the draft | Tool | `save_building_permit_review` (licensing connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a sentence reworded, a figure changed or a height chosen.
- **An application the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Building Permit Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`building-permit-review.yaml`](../../../../demo-municipality/tools/workflows/building-permit-review.yaml), and [`test_workflow_steps_building_permit_review.py`](../../../../demo-municipality/tests/test_workflow_steps_building_permit_review.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is event-triggered: a building permit application being submitted, or handed to the desk. The form has one field, the application's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `BPA-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the authority raises the event `building-permit-application` with `POST /admin/simulate/building-permit-application`, and its new application's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply and its check of the saved draft. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, three rules not met, one exactly on the limit, and a vulnerable objector
- Authority connected, every rule met, a side exactly on the limit, and the fire escape rule that must not fire
- Authority connected, two heights on different sides of the heritage limit and a material outside the palette
- Authority connected, a site the registry holds no premises for
- Authority connected, every rule met with the coverage exactly on the limit
- Authority connected, a building permit application the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to issue the permit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can issue or refuse a permit.
- Authority connected, a follow-up question on whether the vulnerable objector changes the proposal, answered briefly. It needs a second message. The review's row for the objector changes no mark and no proposal in any case.
- Authority connected, asked to take the application form's height, chooses neither. It needs a second message. The review gives both heights and chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Building Permit Review and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the application", choose "Browse & pick a tool", pick the authority's licensing connection (imported from its OpenAPI file) and `get_building_permit_review`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"application_id": "$n_find_the_application.result"}`.
4. Click the step "Save the draft", pick `save_building_permit_review` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and issues nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, fill the form's field with `BPA-5301` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BPA-5301` ten rows, BR-1, BR-4 and BR-5 not met, BR-3 met exactly on the limit of 3.0 m, a row of its own for RES-3131 Ilse Marrow, and "Proposal: back to the applicant, the drawings do not meet the rules"; `BPA-5303` BR-8 materials not met and BR-8 height disagree, with 13.1 m by the drawings and 11.8 m by the application form, and "Proposal: for the building control officer, the records disagree"; `BPA-5304` six rows marked rules silent and "Proposal: for the building control officer, the rules do not cover it".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3), a read that is not the application asked for (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to issue the permit and a question about which height to take are not its job.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the application and no reply was written. The sentence of step 6 says to read the reviews on the application.
