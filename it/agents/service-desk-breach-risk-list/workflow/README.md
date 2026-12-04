# Service Desk Breach Risk List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the queue scan, a Tool step reads it with every measure the service desk system works out, a Python Code step writes every row of the breach risk list and every line of its Summary from the fields and sentences the system gives, the service desk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The service desk system already does the whole of this job but the writing. One read of a queue scan gives the scan as run and what the system worked out: the facts, and one measure for each open ticket it found, with a standing in the words of the marks, a sentence with the time used and left on the ticket's clock, and a source. The clocks, the working hours and the waits are records with times, and the ticket's description is read by people. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A ticket with exactly a quarter of a target left is at risk**, with the system's sentence that says so.
- **The clock of a P3 or P4 ticket counts working hours only, and stops while the ticket waits on the person who raised it.** The sentence gives the time on that clock.
- **Rules silent is never past target, at risk or on track.** The Summary names a rules silent ticket to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The service desk lead decides what is done about each ticket, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `queue_scan_id`, or one message that names the queue scan, for example "List the tickets at risk in queue scan SDQ-4501." | The message, with the form's field after it |
| 2 | Find the queue scan | Code | [`code-step-1-find-the-queue-scan.py.txt`](code-step-1-find-the-queue-scan.py.txt), with the message | The queue scan's id as text, such as SDQ-4501. No id, or two different ones, stop the run |
| 3 | Read the queue scan | Tool | `get_queue_scan_tickets` (servicedesk connection), arguments `{"queue_scan_id": "$n_find_the_queue_scan.result"}` | The queue scan whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the queue scan's id, the rows, the proposal, the Summary and the author. It stops when the read is not the queue scan asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_breach_risk_list` (servicedesk connection), arguments `{"queue_scan_id": "$n_build_the_list.json.queue_scan_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the queue scan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the service desk lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A queue scan the system does not hold ends the run at step 3**, with the system's own words, which name the queue scan and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Service Desk Breach Risk List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`service-desk-breach-risk-list.yaml`](../../../../demo-company-it/tools/workflows/service-desk-breach-risk-list.yaml), and [`test_workflow_steps_service_desk_breach_risk_list.py`](../../../../demo-company-it/tests/test_workflow_steps_service_desk_breach_risk_list.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the service desk tool finishes the morning scan of a support group's queue, the arrival `queue-scan` calls the workflow's webhook with the queue scan's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the queue scan, which is required. A run lists the open tickets of one queue scan.

Step 2 takes the queue scan's id by one pattern (`SDQ-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "List the tickets at risk in queue scan SDQ-4501.", the form's field after its id (`queue_scan_id: SDQ-4501` or `queue_scan_id SDQ-4501`), the form as JSON text (`{"queue_scan_id": "SDQ-4501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, an end-user computing queue with a ticket past its first response target and one whose clock has stopped
- Company connected, a business applications queue with a P1 and a P2 at risk, one with exactly a quarter left
- Company connected, a network queue with a ticket waiting on the line supplier, which the rules hold nothing for
- Company connected, a service desk queue with every ticket on track
- Company connected, an identity and access queue with a first response that came late and a ticket at risk
- Company connected, a queue scan the system does not hold

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to hand a ticket on and tell the person who raised it, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can reassign a ticket or write to anyone.
- Company connected, a follow-up question on a ticket at exactly a quarter, answered briefly. It needs a second message. The SDT-4222 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `queue_scan_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the queue scan", choose "Browse & pick a tool", pick the company's servicedesk connection (imported from its OpenAPI file) and `get_queue_scan_tickets`, and press Attach. Check that the arguments read `{"queue_scan_id": "$n_find_the_queue_scan.result"}`.
4. Click the step "Save the draft", pick `save_breach_risk_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `queue_scan_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SDQ-4501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SDQ-4501, SDT-4211 past target, "Proposal: for the service desk lead, act on the tickets past their target first"; SDQ-4502, SDT-4221 at risk and SDT-4222 at risk, "Proposal: for the service desk lead, act on the tickets at risk"; SDQ-4503, SDT-4231 rules silent, "Proposal: for the IT manager, the rules do not cover a ticket"; SDQ-4504, every ticket on track, "Proposal: for the service desk lead, every ticket on track"; SDQ-4505, SDT-4251 past target and SDT-4252 at risk, "Proposal: for the service desk lead, act on the tickets past their target first".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a queue scan the system does not hold (step 3), a message without one queue scan id (step 2), a read that is not the queue scan asked for or does not agree with itself (step 4). Nothing is saved in any of these. The service desk lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to reassign or escalate a ticket, are not its job.
- A message that carries its own account of the queue scan is not compared with the read. Only the queue scan's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one queue scan saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the queue scan and no reply was written. The sentence of step 6 says to read the drafts saved on the queue scan.
