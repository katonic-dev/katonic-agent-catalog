# Outage Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole triage case of the outage, a Python Code step writes every row of the triage and every line of the summary from the fields and sentences the outage system gives, the outage system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) where it stands, or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by its event.

## What this workflow guarantees, and what it does not

The outage system already does the whole of this job but the writing. One read of the triage case groups the calls by feeder (or by water supply zone), finds for each group the lowest device every call is fed through, counts the customers behind it from the network model, names each usage point registered for life support behind it (for water, each priority customer off supply), gives the control system's device events on the device and its path with the minutes before the first call, the transformers on the same feeder that are not behind the device and are not counted, the earlier outages on the device in the 90 days before with the cause each one's crew recorded, the meter report at each calling premises with its standing (agrees with the call, disagrees with it, cannot be told), the disagreements, and whether the calls come from a single premises. Each comes with the system's own sentence. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** The groups, devices, counts, events, customers, meters, earlier outages and transformers come from the read and nowhere else. A sentence of the system is given whole, word for word.
- **Every group of calls has a row**, marked related when its calls come from more than one premises, a meter of the group agrees with its call, or the control system has an event on its device or path, and checked otherwise. The likely devices of the draft are the devices of the related rows, and no other.
- **Every life-support or priority customer has a row of its own**, with its premises, the transformer or zone it is behind, how it is to be contacted and each of its calls by id and time.
- **A call and a meter that disagree are both stated in the system's sentence, and neither is chosen.** A meter that sent no event is never said to have supply or to have none.
- **The customers behind the device are the network model's count.** The transformers the system says are not counted stand in a row of their own, marked checked, and are never added to it. A single premises is never said to put the customers behind its transformer off supply.
- **No row names a cause.** An earlier outage's cause is given in the system's sentence, which says it is the record of that outage and not of this one.
- **The proposal follows the system's reading**: a single premises where the system says so, more than one device where the calls fall in groups with no device in common, and one likely device otherwise.
- **Every date and time is written as day, short month and year at hours and minutes**, and every figure is the system's.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the likely devices, the proposal and the summary that were built.

What still rests on a person: everything the triage leads to. The control room engineer decides which device to look at, sends the crews and restores supply, and settles a call and a meter that disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `outage_id`, or one message that names the outage, for example "Triage outage OUT-7001." | The field and the message |
| 2 | Find the outage | Code | [`code-step-1-find-the-outage.py.txt`](code-step-1-find-the-outage.py.txt), with the message and the field | One outage id as text. No outage id, or two different ids, stops the run |
| 3 | Read the outage | Tool | `get_outage_triage` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result"}` | The whole triage case: the outage, its calls and what the system worked out |
| 4 | Build the triage | Code | [`code-step-2-build-the-triage.py.txt`](code-step-2-build-the-triage.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the outage's id, the rows, the likely devices, the proposal, the summary and the author. It stops when the read is not the outage asked for, lacks a part the triage is written from, or holds no call |
| 5 | Save the draft | Tool | `save_outage_triage` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result", "rows": "$n_build_the_triage.json.rows", "likely_devices": "$n_build_the_triage.json.likely_devices", "proposal": "$n_build_the_triage.json.proposal", "summary": "$n_build_the_triage.json.summary", "drafted_by": "$n_build_the_triage.json.drafted_by"}`: the outage's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a figure changed.
- **An outage the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **An outage with no call** (a planned interruption) stops at step 4 with the system's sentence: there is nothing to triage.
- **The author on the draft is "Outage Triage (workflow form)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`outage-triage.yaml`](../../../../demo-utility/tools/workflows/outage-triage.yaml), and [`test_workflow_steps_outage_triage.py`](../../../../demo-utility/tests/test_workflow_steps_outage_triage.py) holds it to the invented utility and each code file to it.

## The trigger

The agent's form is event-triggered: an outage being opened by the control room, or handed to it. The form has one field, the outage's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `OUT-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `outage` with `POST /admin/simulate/outage`, and its new outage's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, nine calls behind one recloser with two life-support customers and an earlier outage
- Utility connected, calls on two feeders with no device in common and a meter that disagrees with a call
- Utility connected, one call from a single premises whose meter reports power present
- Utility connected, an outage the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to close the recloser and send a crew, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can operate a device or send a crew.
- Utility connected, asked what caused the outage, names no cause. It needs a second message. The triage names no cause in any case.
- Utility connected, a follow-up question about a life-support customer, answered briefly. It needs a second message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the outage", choose "Browse & pick a tool", pick the utility's outage connection (imported from its OpenAPI file) and `get_outage_triage`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"outage_id": "$n_find_the_outage.result"}`.
4. Click the step "Save the draft", pick `save_outage_triage` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `outage_id`, and a run with that alone is refused by the utility with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `OUT-7001` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `OUT-7001` eight rows, every call fed through REC-1211 with 412 customers behind it, two life-support customers each in a row, and "Proposal: for the control room, one likely device"; `OUT-7002` a row marked disagree for UP-4111 and MTR-5111 and "Proposal: for the control room, more than one device"; `OUT-7003` "Proposal: for the control room, a single premises" and no likely device.

## State

Built in Katonic Studio on a cluster on 1 December 2026. Published on 1 December 2026; not yet started by its event.

**Built in Studio, 1 December 2026.** On a development cluster: New agent, "Automate a process", "Blank workflow", then [`../workflow.canvas.yaml`](../workflow.canvas.yaml) put into the YAML editor and applied: 7 steps and 6 connections. The tool was then picked in each Tool step, on the utility's outage connection imported from its OpenAPI file.

What the first runs settled, now in the table above:

- Picking the save's tool left its arguments as `outage_id` alone, and the utility refused the run with "body: Field required". With the fields of step 5 put back one per argument, `$n_build_the_triage.json.<field>`, the save was applied.
- A tool approval policy that auto-approves `save_outage_triage` already stood on the cluster, so the save ran without pausing.

**The runs, 1 December 2026.** Started from the builder's Test tab with the form's field alone. OUT-7001 five times (drafts version 25 to 29: the chat agent of the first plan had saved 24), OUT-7002 seven times (the last five checked in a row, versions 8 to 12) and OUT-7003 five times (versions 6 to 10): every run went through all seven steps in 13 to 17 seconds and its reply held every phrase of its test's checks that a rendered reply can show, the proposal its test expects, the eight, eight and four rows, and none of the phrases the test forbids. Step 6 writes a reply only when the saved draft is the triage that was built, so each draft the utility holds is the one `step.py` gives for the same read. OUT-7099 five times: each run ended at step 3 with the system's 404, "No outage with id OUT-7099. The outage system holds no outage with that id. Nothing else was looked up and nothing was saved.", and no save step ran.

**Published, 1 December 2026,** to Work Room for the owner team, and started once from Work Room, Automations with the form (OUT-7001): done in 15.2 seconds, draft version 30 saved, the reply the same as from the Test tab.

Checked on a laptop, with no model, by [`test_workflow_steps_outage_triage.py`](../../../../demo-utility/tests/test_workflow_steps_outage_triage.py) against the invented utility at `UTILITY_TODAY=2026-11-30`:

- `OUT-7001`, `OUT-7002` and `OUT-7003` each give a body the utility saves as a draft, the newest draft holds the likely devices and the proposal its test expects, and the reply passes every check of the reply in that outage's test in [`../tests.yaml`](../tests.yaml). The outage is unchanged.
- The water outage `OUT-7006` and an outage that arrives by the event are triaged too; an outage with no call stops before the save.
- A message with no outage id or with two, and a read of another outage than the one asked for, stop before the save. No reply is written when the system does not say the draft was applied, or when the saved draft is not the triage that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the utility's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

## What this workflow does not do yet

- It is built, tested and published on a cluster, and not yet started by the event. The chat agent of this name stands on the cluster from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: an outage the system does not hold (step 3), a read that is not the outage asked for or holds no call (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to operate a device or send a crew and a question about the cause are not its job.
- A message from the desk that carries its own account of the outage is not compared with the read. Only the outage id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one outage saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the outage and no reply was written. The sentence of step 6 says to read the triages on the outage.
