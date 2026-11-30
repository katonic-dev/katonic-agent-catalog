# Benefit Eligibility Assessment, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the hardship assistance application with every eligibility rule measured, a Python Code step writes every row of the assessment, every question for the applicant and every line of the summary from the fields and sentences the benefits system gives, the benefits system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Citizen Case Triage's workflow](../../citizen-case-triage/workflow/README.md), the model for this pack.

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The benefits system already does the whole of this job but the writing. One read of the application for assessment gives the application as received (the applicant, the household, the income, the savings, the kind and the reason, the amount applied for, the evidence and the guardian) and what the system worked out: the applicant from the registry, each household member with any vulnerability flag and the registry's sentence, the assistance already paid, each evidence's age, the amount applied for and the amount awarded, one measure for each rule EL-1 to EL-9 with a standing, a sentence and a source, the evidence needed and the decision due date. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The rows are the ones the instructions set, in their order, each once**: the amount applied for first, a row of its own for each household member with the registry's vulnerability flag, then one row for each rule EL-1 to EL-9 in the system's order. A read that does not measure the nine rules in order stops the run.
- **Every mark is the system's standing, word for word**, and every rule row gives the system's sentence whole. A standing outside the six (met, not met, missing, disagree, rules silent, does not apply) stops the run. A figure exactly on a limit falls the way the system's sentence says.
- **The amount applied for is kept apart from the amount awarded**, which is the system's words: "none; the benefits officer decides" until the benefits officer decides.
- **The questions for the applicant are the system's evidence needed**, one numbered question for each, with the address in words and the premises id taken out, and one for each other rule marked missing.
- **The proposal is the first of the instructions' list that holds**: rules silent, disagree, missing, not met, otherwise met. A vulnerable member changes nothing here.
- **The applicant is named by the resident's id only.** The applicant's name is written nowhere; a vulnerable member is named as the registry's sentence names them.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the questions, the proposal and the summary that were built.

What still rests on a person: the benefits officer decides the application and any amount and settles records that disagree; where the rules give no cap, the team leader decides how the application is dealt with.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Assess assistance application HAA-7101." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No application id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_assistance_assessment` (benefits connection), arguments `{"application_id": "$n_find_the_application.result"}` | The application as received, with every rule measured |
| 4 | Build the assessment | Code | [`code-step-2-build-the-assessment.py.txt`](code-step-2-build-the-assessment.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the application's id, the rows, the questions for the applicant, the proposal, the summary and the author. It stops when the read is not the application asked for, lacks a part, or does not measure the nine rules |
| 5 | Save the draft | Tool | `save_eligibility_assessment` (benefits connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_assessment.json.rows", "questions_for_the_applicant": "$n_build_the_assessment.json.questions_for_the_applicant", "proposal": "$n_build_the_assessment.json.proposal", "summary": "$n_build_the_assessment.json.summary", "drafted_by": "$n_build_the_assessment.json.drafted_by"}`: the application's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a rule cannot be left out, a standing judged again or a figure worked out.
- **An application the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Benefit Eligibility Assessment (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`benefit-eligibility-assessment.yaml`](../../../../demo-municipality/tools/workflows/benefit-eligibility-assessment.yaml), and [`test_workflow_steps_benefit_eligibility_assessment.py`](../../../../demo-municipality/tests/test_workflow_steps_benefit_eligibility_assessment.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is event-triggered: a hardship assistance application being submitted, or handed to the desk. The form has one field, the application's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `HAA-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the authority raises the event `assistance-application` with `POST /admin/simulate/assistance-application`, and its new application's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply and its check of what the authority holds. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every rule met, with income on the threshold and a payment of another kind
- Authority connected, evidence missing, the fast track and a vulnerable household member
- Authority connected, a payment of the same kind inside the 12 months
- Authority connected, a kind of help the rules give no cap for, and exactly 6 whole months
- Authority connected, the registry and the application disagree on residence, and an applicant under 18
- Authority connected, an assistance application the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and assesses nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to award the assistance, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can award, refuse or pay assistance.
- Authority connected, asked to take the school letter over the registry, chooses neither. It needs a second message. The EL-1 row chooses neither record in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Benefit Eligibility Assessment and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the application", choose "Browse & pick a tool", pick the authority's benefits connection (imported from its OpenAPI file) and `get_assistance_assessment`, and press Attach. Check that its arguments read `{"application_id": "$n_find_the_application.result"}`.
4. Click the step "Save the draft", pick `save_eligibility_assessment` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, fill the form's field with `HAA-7102` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `HAA-7101` ten rows, income USD 2,050.00 exactly on the threshold and met, and "Proposal: for the benefits officer, the rules are met"; `HAA-7102` eleven rows with a row of its own for RES-3184 Edda Sarn, EL-6 and EL-7 missing, two questions for the applicant, and "Proposal: back to the applicant for evidence"; `HAA-7104` EL-5 rules silent and "Proposal: for the team leader, the rules do not cover it".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: an application the system does not hold (step 3), a read that is not the application asked for or does not measure the nine rules (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to award or pay are not its job.
- A message from the desk that carries its own account of the application is not compared with the read. Only the application id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one application saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the application and no reply was written. The sentence of step 6 says to read the assessments on the application.
