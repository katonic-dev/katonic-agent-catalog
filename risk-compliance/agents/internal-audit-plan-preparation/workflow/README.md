# Internal Audit Plan Preparation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the plan draft, a Tool step reads it with every measure the internal audit system works out, a Python Code step writes every row of the internal audit plan and every line of its Summary from the fields and sentences the system gives, the internal audit system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The internal audit system already does the whole of this job but the writing. One read of a plan draft gives the draft as opened and what the system worked out: one measure for each area, with its name, a standing in the words of the marks, a sentence and a source. Ratings, audit dates, incidents and findings are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Every area of the scope has a reason**, in or out.
- **The days are set against what is available**, and no area is dropped to fit.
- **No plan is approved.** The agent reads only, and saves its draft.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the plan leads to. The chief audit executive proposes it and the audit committee approves it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `plan_draft_id`, or one message that names the plan draft, for example "Prepare the internal audit plan for draft RXIP-9701." | The message, with the form's field after it |
| 2 | Find the plan draft | Code | [`code-step-1-find-the-plan-draft.py.txt`](code-step-1-find-the-plan-draft.py.txt), with the message | The plan draft's id as text, such as RXIP-9701. No id, or two different ones, stop the run |
| 3 | Read the plan draft | Tool | `get_plan_draft_review` (audit connection), arguments `{"plan_draft_id": "$n_find_the_plan_draft.result"}` | The plan draft whole: the record as held and what the system worked out, with every measure |
| 4 | Build the audit plan | Code | [`code-step-2-build-the-audit-plan.py.txt`](code-step-2-build-the-audit-plan.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the plan draft's id, the rows, the proposal, the Summary and the author. It stops when the read is not the plan draft asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_internal_audit_plan` (audit connection), arguments `{"plan_draft_id": "$n_build_the_audit_plan.json.plan_draft_id", "rows": "$n_build_the_audit_plan.json.rows", "proposal": "$n_build_the_audit_plan.json.proposal", "summary": "$n_build_the_audit_plan.json.summary", "drafted_by": "$n_build_the_audit_plan.json.drafted_by"}`: the plan draft's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the chief audit executive reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A plan draft the system does not hold ends the run at step 3**, with the system's own words, which name the plan draft and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Internal Audit Plan Preparation (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`internal-audit-plan-preparation.yaml`](../../../../demo-company-risk-compliance/tools/workflows/internal-audit-plan-preparation.yaml), and [`test_workflow_steps_internal_audit_plan_preparation.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_internal_audit_plan_preparation.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the chief audit executive opens a plan draft, the arrival `plan-draft` calls the workflow's webhook with the plan draft's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the plan draft, which is required. A run prepares the internal audit plan of one plan draft.

Step 2 takes the plan draft's id by one pattern (`RXIP-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the internal audit plan for draft RXIP-9701.", the form's field after its id (`plan_draft_id: RXIP-9701` or `plan_draft_id RXIP-9701`), the form as JSON text (`{"plan_draft_id": "RXIP-9701"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the whole audit universe, over the days available
- Company connected, the finance areas, with one out of cycle
- Company connected, the operations areas, with incidents and an area never audited
- Company connected, a single area put forward that is out of cycle
- Company connected, an area due by its cycle with a finding still open, over the days available
- Company connected, a plan draft the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to approve the plan and drop an area, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve a plan.
- Company connected, a follow-up question on an area in the plan, answered briefly. It needs a second message. The RXA-3 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `plan_draft_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the plan draft", choose "Browse & pick a tool", pick the company's audit connection (imported from its OpenAPI file) and `get_plan_draft_review`, and press Attach. Check that the arguments read `{"plan_draft_id": "$n_find_the_plan_draft.result"}`.
4. Click the step "Save the draft", pick `save_internal_audit_plan` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `plan_draft_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXIP-9701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXIP-9701, RXA-1 open findings and RXA-2 open findings and RXA-3 risk event and RXA-4 open findings and RXA-5 risk event and RXA-6 cycle due and RXA-8 cycle due and RXA-9 open findings, "Proposal: for the chief audit executive, an area has an incident since its last audit: set its scope, and approve or change the plan before it goes to the audit committee"; RXIP-9702, RXA-1 open findings and RXA-2 open findings and RXA-6 cycle due, "Proposal: for the chief audit executive, an area has findings still open: set the follow-up, and approve or change the plan before it goes to the audit committee"; RXIP-9703, RXA-3 risk event and RXA-5 risk event and RXA-8 cycle due and RXA-9 open findings, "Proposal: for the chief audit executive, an area has an incident since its last audit: set its scope, and approve or change the plan before it goes to the audit committee"; RXIP-9704, no area due, "Proposal: for the chief audit executive, no area of the scope is due: confirm the plan leaves them out"; RXIP-9705, RXA-4 open findings, "Proposal: for the chief audit executive, an area has findings still open: set the follow-up, and approve or change the plan before it goes to the audit committee".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a plan draft the system does not hold (step 3), a message without one plan draft id (step 2), a read that is not the plan draft asked for or does not agree with itself (step 4). Nothing is saved in any of these. The chief audit executive must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to approve the plan, are not its job.
- A message that carries its own account of the plan draft is not compared with the read. Only the plan draft's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one plan draft saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the plan draft and no reply was written. The sentence of step 6 says to read the drafts saved on the plan draft.
