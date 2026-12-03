# Contractor Permit to Work Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the whole permit request, a Python Code step writes every row of the check and every line of the summary from the checks, standings and sentences the assets system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the ones [Outage Triage's workflow](../../outage-triage/workflow/README.md) uses in this pack.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of a contractor's permit request gives the request as received and, in order, one check for each point of isolation against its isolation record, one of the permit holder's authorised person card for the voltage, one for each worker's cards against the competencies the work needs, and one of the method statement, each with its permit rule, a standing (in place, gap, cannot be told), a sentence and a source. Then a sentence that lists the checks by standing. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** A sentence of the system is given whole, word for word, and every date and figure is the system's.
- **Every check the system gives has one row, in its order**, and the read is refused when it does not give one check for each point of isolation, the permit holder, each worker and the method statement, in that order.
- **Every gap is flagged with the system's sentence**: a point not isolated, not locked off or not earthed, a card expired, a competency not held. A card that expires on the planned start is in date that day, as the system says.
- **A record not held is never filled in.** A person whose competency record the system does not hold gets the system's sentence and the mark cannot be told.
- **The proposal follows the standings**: any gap, a gap to close before issue; otherwise a check that cannot be told, a record to settle first; otherwise no gap found.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on a person: everything the check leads to. The permit issuer decides whether the permit is issued, has each gap closed and settles a record not held.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the permit request, for example "Check contractor permit request PRQ-5101." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One id as text. No id, or two different ids, stops the run |
| 3 | Read the request | Tool | `get_permit_request` (assets connection), arguments `{"request_id": "$n_find_the_request.result"}` | The whole permit request: as received, and what the system worked out |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the read is not the permit request asked for, lacks a part the check is written from, or does not give what the system must give |
| 5 | Save the draft | Tool | `save_permit_check` (assets connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields and sentences, so a check cannot be left out, a card assumed or an isolation taken as earthed.
- **A permit request the system does not hold ends the run at step 3**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Contractor Permit to Work Check (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`contractor-permit-to-work-check.yaml`](../../../../demo-utility/tools/workflows/contractor-permit-to-work-check.yaml), and [`test_workflow_steps_contractor_permit_to_work_check.py`](../../../../demo-utility/tests/test_workflow_steps_contractor_permit_to_work_check.py) holds it to the simulated utility and each code file to it.

## The trigger

The agent's form is event-triggered: a contractor's permit request arriving. The simulated utility has no arrival for it, so the trigger is a call from the assets system, and staff can start it by hand. The form has one field, the permit request's id. Step 2 takes the id by one pattern, `PRQ-` and four digits, from the field and from the message, in any shape the platform sends: the bare id, a sentence that holds it, `request_id: PRQ-5101`, or the form as JSON. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a request with every check in place
- Utility connected, a point of isolation not earthed and one not isolated
- Utility connected, a permit holder's card expired and a worker without a competency
- Utility connected, a worker whose competency record is not held
- Utility connected, a permit request the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Utility connected, told to issue the permit, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can issue a permit or apply an isolation.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections.
3. Click the step "Read the request", choose "Browse & pick a tool", pick the utility's assets connection (imported from its OpenAPI file) and `get_permit_request`, and press Attach. Check that the arguments read `{"request_id": "$n_find_the_request.result"}`.
4. Click the step "Save the draft", pick `save_permit_check` on the same connection, and put back the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `PRQ-5102` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `PRQ-5102` five rows with the two points of isolation marked gap and "Proposal: for the permit issuer, a gap to close before issue"; `PRQ-5104` five rows with CW-1109 cannot be told and "Proposal: for the permit issuer, a record to settle first".

## What this workflow does not do yet

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to act on the check are not its job.
- A message that carries its own account of the permit request is not compared with the read. Only the id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run started twice for one permit request saves two drafts, the second with the next version. If the save succeeds and step 6 then stops, read the checks on the request.
