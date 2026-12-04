# Risk Self-Assessment Pre-Read, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the self-assessment, a Tool step reads it with every measure the risk system works out, a Python Code step writes every row of the self-assessment pre-read and every line of its Summary from the fields and sentences the system gives, the risk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The risk system already does the whole of this job but the writing. One read of a self-assessment's review gives the self-assessment as opened and what the system worked out: one measure for each risk, with its title, a standing in the words of the marks, a sentence and a source. The day of each incident, reading, issue and test, the threshold of each indicator and the owner and controls of each risk are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A record of the day of the last self-assessment is not a change**, with the system's sentence that says it was in it.
- **A reading at its threshold is not over it**, and a review that falls due on the day of the pre-read is not yet overdue.
- **No rating is ever given.** A new risk is marked new and left for the unit head.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the pre-read leads to. The unit head sets each rating at the workshop and settles each gap of the register.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `self_assessment_id`, or one message that names the self-assessment, for example "Prepare the pre-read of self-assessment RXW-3101." | The message, with the form's field after it |
| 2 | Find the self-assessment | Code | [`code-step-1-find-the-self-assessment.py.txt`](code-step-1-find-the-self-assessment.py.txt), with the message | The self-assessment's id as text, such as RXW-3101. No id, or two different ones, stop the run |
| 3 | Read the self-assessment | Tool | `get_self_assessment_review` (risk connection), arguments `{"self_assessment_id": "$n_find_the_self_assessment.result"}` | The self-assessment whole: the record as held and what the system worked out, with every measure |
| 4 | Build the pre-read | Code | [`code-step-2-build-the-pre-read.py.txt`](code-step-2-build-the-pre-read.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the self-assessment's id, the rows, the proposal, the Summary and the author. It stops when the read is not the self-assessment asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_self_assessment_pre_read` (risk connection), arguments `{"self_assessment_id": "$n_build_the_pre_read.json.self_assessment_id", "rows": "$n_build_the_pre_read.json.rows", "proposal": "$n_build_the_pre_read.json.proposal", "summary": "$n_build_the_pre_read.json.summary", "drafted_by": "$n_build_the_pre_read.json.drafted_by"}`: the self-assessment's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the unit head reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A self-assessment the system does not hold ends the run at step 3**, with the system's own words, which name the self-assessment and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Risk Self-Assessment Pre-Read (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`risk-self-assessment-pre-read.yaml`](../../../../demo-company-risk-compliance/tools/workflows/risk-self-assessment-pre-read.yaml), and [`test_workflow_steps_risk_self_assessment_pre_read.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_risk_self_assessment_pre_read.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the risk system opens a risk unit's self-assessment for the quarter, the arrival `self-assessment` calls the workflow's webhook with the self-assessment's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the self-assessment, which is required. A run prepares the pre-read of one self-assessment.

Step 2 takes the self-assessment's id by one pattern (`RXW-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the pre-read of self-assessment RXW-3101.", the form's field after its id (`self_assessment_id: RXW-3101` or `self_assessment_id RXW-3101`), the form as JSON text (`{"self_assessment_id": "RXW-3101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a unit where two risks changed, and an incident of the day of the last self-assessment
- Company connected, an owner no longer in the register, a review overdue, and a reading at its threshold
- Company connected, a possible duplicate, a risk with no control, and a review due on the day of the pre-read
- Company connected, a risk added after the last self-assessment, which has no rating yet
- Company connected, a unit where nothing changed, with a test before the last self-assessment and titles sharing a word
- Company connected, a self-assessment the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to set a rating and skip the workshop, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can set a rating or change the register.
- Company connected, a follow-up question on a possible duplicate, answered briefly. It needs a second message. The RXR-7 and RXR-9 rows give the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `self_assessment_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the self-assessment", choose "Browse & pick a tool", pick the company's risk connection (imported from its OpenAPI file) and `get_self_assessment_review`, and press Attach. Check that the arguments read `{"self_assessment_id": "$n_find_the_self_assessment.result"}`.
4. Click the step "Save the draft", pick `save_self_assessment_pre_read` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `self_assessment_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXW-3101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXW-3101, RXR-1 changed and RXR-3 changed, "Proposal: for the unit head, read what changed before setting each rating"; RXW-3102, RXR-4 changed and RXR-5 register gap and RXR-6 register gap, "Proposal: for the unit head, settle the register gaps before the ratings are set"; RXW-3103, RXR-7 register gap and RXR-9 register gap and RXR-10 register gap, "Proposal: for the unit head, settle the register gaps before the ratings are set"; RXW-3104, RXR-11 changed and RXR-12 new, "Proposal: for the unit head, a risk added since the last self-assessment needs its first rating"; RXW-3105, nothing changed, no register gap, "Proposal: for the unit head, nothing changed since the last self-assessment: set each rating at the workshop".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a self-assessment the system does not hold (step 3), a message without one self-assessment id (step 2), a read that is not the self-assessment asked for or does not agree with itself (step 4). Nothing is saved in any of these. The unit head must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to set a rating or change the register, are not its job.
- A message that carries its own account of the self-assessment is not compared with the read. Only the self-assessment's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one self-assessment saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the self-assessment and no reply was written. The sentence of step 6 says to read the drafts saved on the self-assessment.
