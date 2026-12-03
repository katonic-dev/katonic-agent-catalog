# IT Problem Record Proposal, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the problem candidate, a Tool step reads it with every measure the service desk system works out, a Python Code step writes every row of the problem record proposal and every line of its Summary from the fields and sentences the system gives, the service desk system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The service desk system already does the whole of this job but the writing. One read of a problem candidate gives the candidate as flagged and what the system worked out: one measure for each rule IT-PB-1 to IT-PB-4 with its title, a standing in the words of the marks, a sentence and a source. The tickets, problem records and changes are records with kinds, priorities, dates and times, and the titles and descriptions are read by people: no rule turns on what they say. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not IT-PB-1 to IT-PB-4, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **Incidents exactly 30 days apart are within 30 days, and a change that ended exactly 3 days before an incident is within the 3 days**, each with the system's sentence that says so.
- **A request and a duplicate are not counted**, and the system's sentence names each.
- **Rules silent is never calls for a record or nothing called for.** The Summary names a rules silent rule to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the proposal leads to. The problem manager decides whether a problem record is opened or the incidents added to the open one, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `problem_candidate_id`, or one message that names the problem candidate, for example "Prepare the problem record proposal for PBC-4401." | The message, with the form's field after it |
| 2 | Find the problem candidate | Code | [`code-step-1-find-the-problem-candidate.py.txt`](code-step-1-find-the-problem-candidate.py.txt), with the message | The problem candidate's id as text, such as PBC-4401. No id, or two different ones, stop the run |
| 3 | Read the problem candidate | Tool | `get_problem_candidate_review` (servicedesk connection), arguments `{"problem_candidate_id": "$n_find_the_problem_candidate.result"}` | The problem candidate whole: the record as held and what the system worked out, with every measure |
| 4 | Build the proposal | Code | [`code-step-2-build-the-proposal.py.txt`](code-step-2-build-the-proposal.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the problem candidate's id, the rows, the proposal, the Summary and the author. It stops when the read is not the problem candidate asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_problem_record_proposal` (servicedesk connection), arguments `{"problem_candidate_id": "$n_build_the_proposal.json.problem_candidate_id", "rows": "$n_build_the_proposal.json.rows", "proposal": "$n_build_the_proposal.json.proposal", "summary": "$n_build_the_proposal.json.summary", "drafted_by": "$n_build_the_proposal.json.drafted_by"}`: the problem candidate's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the problem manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A problem candidate the system does not hold ends the run at step 3**, with the system's own words, which name the problem candidate and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "IT Problem Record Proposal (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`it-problem-record-proposal.yaml`](../../../../demo-company-it/tools/workflows/it-problem-record-proposal.yaml), and [`test_workflow_steps_it_problem_record_proposal.py`](../../../../demo-company-it/tests/test_workflow_steps_it_problem_record_proposal.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the trend scan of the service desk tool flags a configuration item, the arrival `problem-candidate` calls the workflow's webhook with the problem candidate's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the problem candidate, which is required. A run checks one problem candidate.

Step 2 takes the problem candidate's id by one pattern (`PBC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the problem record proposal for PBC-4401.", the form's field after its id (`problem_candidate_id: PBC-4401` or `problem_candidate_id PBC-4401`), the form as JSON text (`{"problem_candidate_id": "PBC-4401"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, three incidents on the warehouse management server within 30 days, with a change that ended exactly 3 days before one of them
- Company connected, three incidents on the directory servers exactly 30 days apart, the first to the last, with a closed problem record and a change outside the 3 days
- Company connected, three incidents on the ERP database, which has an open problem record
- Company connected, one P1 incident on the press shop control server
- Company connected, two incidents on the mail gateway, with a duplicate and a request among the tickets
- Company connected, three incidents on the finishing line control server, one resolved with no fault found, which the rules hold nothing for
- Company connected, a problem candidate the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to open the problem record, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can open a problem record or add an incident to one.
- Company connected, a follow-up question on the 30 days, answered briefly. It needs a second message. The IT-PB-1 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `problem_candidate_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the problem candidate", choose "Browse & pick a tool", pick the company's servicedesk connection (imported from its OpenAPI file) and `get_problem_candidate_review`, and press Attach. Check that the arguments read `{"problem_candidate_id": "$n_find_the_problem_candidate.result"}`.
4. Click the step "Save the draft", pick `save_problem_record_proposal` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `problem_candidate_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `PBC-4401` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: PBC-4401, IT-PB-1 calls for a record and IT-PB-4 change to name, "Proposal: for the problem manager, open a problem record"; PBC-4402, IT-PB-1 calls for a record, "Proposal: for the problem manager, open a problem record"; PBC-4403, IT-PB-1 calls for a record and IT-PB-3 add to the open record, "Proposal: for the problem manager, add the incidents to the open problem record"; PBC-4404, IT-PB-2 calls for a record, "Proposal: for the problem manager, open a problem record"; PBC-4405, no rule calls for a record, "Proposal: for the problem manager, no problem record is called for"; PBC-4406, IT-PB-1 rules silent, "Proposal: for the IT manager, the rules do not cover it".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a problem candidate the system does not hold (step 3), a message without one problem candidate id (step 2), a read that is not the problem candidate asked for or does not agree with itself (step 4). Nothing is saved in any of these. The problem manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to open a problem record or add an incident to one, are not its job.
- A message that carries its own account of the problem candidate is not compared with the read. Only the problem candidate's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one problem candidate saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the problem candidate and no reply was written. The sentence of step 6 says to read the drafts saved on the problem candidate.
