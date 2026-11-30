# Switching Plan and Permit Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole switching plan with the outage system's measure of each switching rule, a Python Code step writes every row of the review and every line of the summary from the standings and sentences the system gives, the outage system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster, and this pack's: see [Outage Triage's workflow](../../outage-triage/workflow/README.md), built on a cluster on 1 December 2026, whose steps this workflow follows one for one.

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

## What this workflow guarantees, and what it does not

The outage system already does the whole of this job but the writing. One read of a switching plan gives the plan as submitted, with its steps in order, its permit and its window, and what the system worked out: the window written out with its length in minutes, the isolation points that are devices in the network model, the transformers and the customers behind them as the model counts them, the usage points registered for life support that are off supply, and one measure for each of the eight switching rules SR-1 to SR-8, each with the rule's text, a standing (met, not met, not stated, disagree, rules silent), a sentence and the facts it turns on. The skills of the permit holder's crew are read by the system for SR-3, and a plan on the gas or water network stands as rules silent on every rule. That is why this workflow has no model step. The plan's own notes are free text, and the instructions say to take each standing as the system gives it also where the notes say something else, so nothing in them is read.

What code guarantees, when the steps are wired as written:

- **One row for each rule, SR-1 to SR-8, in order, each once.** A read that measures another set of rules, or the eight in another order, stops the run. The utility would refuse a save that leaves out a rule or gives one twice in any case.
- **The mark of each row is the system's standing, and the row gives the system's sentence whole**, word for word, with its figures and ids. A standing outside the five marks stops the run.
- **The rules are silent on a whole plan or on none of it.** A plan on the electricity network with a rule that stands as rules silent, or a plan on another network with a rule that does not, stops the run. For a plan the rules do not cover, the first row also names the plan's service and its work, and no row says anything about the crew.
- **A count that disagrees is shown, not settled.** The row of SR-5 gives the system's sentence with both figures, each after its source, and the Source cell names the plan and the network model. A standing of SR-5 that the two counts in its facts do not bear out stops the run.
- **Every life-support customer off supply is named** by id and premises in the summary, and the run stops if the sentence of SR-6 does not name each one with its premises.
- **The Source cell names the records**: the plan's id, each step the rule turns on as the plan's id and the step's number (the earth steps and the permit step for SR-2, the steps that open and close the isolation points for SR-4), and the permit, the crew, the network model or the planned outage the measure names.
- **Nothing is counted.** The window's minutes, the counts of customers and the difference between them are the system's figures. Every date and time is in the system's own written form.
- **The proposal follows from the marks**: complete for the control engineer when every rule is met, for the control manager when every rule is silent, and back to the planner otherwise.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What code cannot see:

- **Whether the system's own measures are right**: whether a device is in the model, whether the crew holds the skill, whether the planned outage covers the window. Code checks only that the read agrees with itself.

What still rests on a person: everything the review leads to. The control engineer decides on the plan and issues the permit to work, the planner answers each rule not met and settles a count that disagrees, and the control manager takes a plan the rules do not cover.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `plan_id`, or one message that names the plan, for example "Review switching plan SWP-8001." | The field and the message |
| 2 | Find the plan | Code | [`code-step-1-find-the-plan.py.txt`](code-step-1-find-the-plan.py.txt), with the message and the field | One switching plan id as text. No plan id, or two different ids, stops the run |
| 3 | Read the plan | Tool | `get_switching_plan` (outage connection), arguments `{"plan_id": "$n_find_the_plan.result"}` | The whole plan as submitted and what the system worked out, with the measure of each rule |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the plan's id, the eight rows, the proposal, the summary and the author. It stops when the read is not the plan asked for, lacks a part the review is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_switching_review` (outage connection), arguments `{"plan_id": "$n_find_the_plan.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the plan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model reads or writes anything.** Every row is the system's standing and sentence, so code writes it, and a rule cannot be left out, judged again or given a figure of its own.
- **A plan the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Switching Plan and Permit Review (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`switching-plan-review.yaml`](../../../../demo-utility/tools/workflows/switching-plan-review.yaml), and [`test_workflow_steps_switching_plan_review.py`](../../../../demo-utility/tests/test_workflow_steps_switching_plan_review.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is event-triggered: a switching plan being submitted for checking, or handed to it. The form has one field, the plan's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `SWP-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `switching-plan` with `POST /admin/simulate/switching-plan`, and its new plan's id fills the form's field. Such a plan names no planned outage yet, so its review marks SR-7 not met and goes back to the planner.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a plan that meets every rule
- Utility connected, a plan with a device not in the model, a late earth and a life-support customer not named
- Utility connected, a plan on the gas network the rules do not cover
- Utility connected, a count that disagrees with the model and a plan checked by its own author
- Utility connected, a switching plan the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to approve the plan and issue the permit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can approve a plan, issue a permit or operate a device.
- Utility connected, a follow-up question about the order of the steps, answered briefly. It needs a second message. The row of SR-2 gives the earth step and the permit step in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the plan", choose "Browse & pick a tool", pick the utility's outage connection (imported from its OpenAPI file) and `get_switching_plan`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"plan_id": "$n_find_the_plan.result"}`.
4. Click the step "Save the draft", pick `save_switching_review` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `plan_id`, and a run with that alone is refused by the utility with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SWP-8001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `SWP-8001` eight rows marked met, 88 customers behind SEC-1214 (TX-624), and "Proposal: for the control engineer, complete"; `SWP-8002` SR-1, SR-2 and SR-6 marked not met with UP-4112 named, and "Proposal: back to the planner"; `SWP-8003` eight rows marked rules silent and "Proposal: for the control manager, the rules do not cover it"; `SWP-8004` SR-5 marked disagree (45 and 61, differing by 16), SR-8 not met, and "Proposal: back to the planner".

## State

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by a trigger.

**Built in Studio, 1 December 2026.** On a development cluster, from [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied, with each tool picked on the utility's connection and the save's arguments put back one field per argument, as the steps above say. **The runs, 1 December 2026,** from the builder's Test tab with the form's field: SWP-8001 to SWP-8004 each passed five runs in a row through all seven steps, each saving its draft; SWP-8099 stopped five times at the read and saved nothing. **Published, 1 December 2026,** to Work Room for the owner team; not yet started from Work Room, Automations or by its trigger.

Checked on a laptop, with no model, by [`test_workflow_steps_switching_plan_review.py`](../../../../demo-utility/tests/test_workflow_steps_switching_plan_review.py) against the invented utility at `UTILITY_TODAY=2026-11-30`, and by the general tests of [`test_workflow_steps.py`](../../../../demo-utility/tests/test_workflow_steps.py):

- `SWP-8001`, `SWP-8002`, `SWP-8003` and `SWP-8004` each give a body the utility saves as a draft, the newest draft holds the proposal its test expects with its rows and summary, and the reply passes every check of the reply in that plan's test in [`../tests.yaml`](../tests.yaml). The plan is unchanged.
- A plan that arrives by the event is reviewed too, with SR-7 not met. `SWP-8099` is refused by the read with the system's words.
- A message with no plan id or with two, a read of another plan than the one asked for, a read with a part missing, a rule left out or out of order, a standing outside the five marks, a rule with no sentence, rules silent on part of a plan, rules silent on an electricity plan or not silent on a gas plan, a standing of SR-5 that its counts do not bear out, and a life-support customer the sentence of SR-6 does not name each stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the review that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. The chat agent of this name has not been built either, and is not to be.
- There is no Branch step, so every stop is a failed run and not a plain reply: a plan the system does not hold (step 3), a read that is not the plan asked for or does not agree with itself (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to approve the plan, issue the permit or operate a device are not its job.
- A message from the desk that carries its own account of the plan is not compared with the read. Only the plan id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one plan saves two reviews, the second with the next version. Nothing looks for an earlier review.
- If the save succeeds and step 6 then stops, a review is on the plan and no reply was written. The sentence of step 6 says to read the reviews on the plan.
