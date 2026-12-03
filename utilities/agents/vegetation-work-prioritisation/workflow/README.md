# Vegetation Work Prioritisation, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole vegetation patrol, a Python Code step writes every row of the cutting list and every line of the summary from the measures, rules, standings, ranks and sentences the assets system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of the vegetation patrol gives each span as the patroller measured it and, for each, in the cutting order: a sentence on the span, a sentence on its clearance, its tree faults counted over the 24 months to the utility date with an earlier fault listed and not counted, the one vegetation rule that applies with its standing, a sentence on the rule and its rank. Then the standing of every span, a sentence that lists them by standing, a sentence that gives the cutting order and a sentence on the spans not measured. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The clearances, the faults, the dates, the rules, the standings and the ranks come from the read and nowhere else. A sentence of the system is given whole, word for word.
- **Every span of the patrol has one row, in the order the system gives**, and the read is refused when its measures are not one for each span, when a rank does not agree with its standing, or when the ranked spans are not first and in the order 1, 2, 3.
- **A span not measured is never ranked.** Its row gives the system's sentence with the reason, the summary names it as the span to measure first, and the proposal is a span to measure first.
- **Every source is a record the system returned**: the patrol and each tree fault the row names.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the list leads to. The vegetation manager decides what is cut and when, raises the work and has an unmeasured span measured.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `patrol_id`, or one message that names the patrol, for example "Prioritise the vegetation work of patrol VGP-2101." | The field and the message |
| 2 | Find the patrol | Code | [`code-step-1-find-the-patrol.py.txt`](code-step-1-find-the-patrol.py.txt), with the message and the field | One patrol id as text. No patrol id, or two different ids, stops the run |
| 3 | Read the patrol | Tool | `get_vegetation_patrol` (assets connection), arguments `{"patrol_id": "$n_find_the_patrol.result"}` | The whole patrol: as closed, and what the system worked out |
| 4 | Build the cutting list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the patrol's id, the rows, the proposal, the summary and the author. It stops when the read is not the patrol asked for, lacks a part the list is written from, or does not give one measure for each span with ranks that agree |
| 5 | Save the draft | Tool | `save_cutting_list` (assets connection), arguments `{"patrol_id": "$n_find_the_patrol.result", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the patrol's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a span cannot be left out, moved in the order or given a band of a model's own.
- **A patrol the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Vegetation Work Prioritisation (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`vegetation-work-prioritisation.yaml`](../../../../demo-utility/tools/workflows/vegetation-work-prioritisation.yaml), and [`test_workflow_steps_vegetation_work_prioritisation.py`](../../../../demo-utility/tests/test_workflow_steps_vegetation_work_prioritisation.py) holds it to the simulated utility and each code file to it.

## The trigger

The agent's form is event-triggered: a vegetation patrol being closed. The simulated utility has no arrival for it, so the trigger is a call from the assets system, and staff can start it by hand. The form has one field, the patrol's id. Step 2 takes the id by one pattern, `VGP-` and four digits, from the field and from the message, in any shape the platform sends: the bare id, a sentence that holds it, `patrol_id: VGP-2101`, or the form as JSON. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a plain patrol with every span measured
- Utility connected, vegetation in contact with the conductor
- Utility connected, a tree fault lifts a span and older or higher faults do not
- Utility connected, a span with no clearance measured
- Utility connected, a vegetation patrol the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and ranks nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to raise the work and book a crew, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can raise a work order or book a crew.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the patrol", choose "Browse & pick a tool", pick the utility's assets connection (imported from its OpenAPI file) and `get_vegetation_patrol`, and press Attach. Check that the arguments read `{"patrol_id": "$n_find_the_patrol.result"}`.
4. Click the step "Save the draft", pick `save_cutting_list` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `VGP-2103` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `VGP-2103` four rows in the order SPN-1211, SPN-1212, SPN-1213, SPN-1214 and "Proposal: for the vegetation manager, the cutting list is ready"; `VGP-2104` three rows with SPN-1222 last, cannot be told, and "Proposal: for the vegetation manager, a span to measure first".

## What this workflow does not do yet

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to raise work or book a crew are not its job.
- A message that carries its own account of the patrol is not compared with the read. Only the patrol id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run started twice for one patrol saves two drafts, the second with the next version.
