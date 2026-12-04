# Software Renewal Usage Brief, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the software renewal, a Tool step reads it with every measure the assets system works out, a Python Code step writes every row of the renewal usage brief and every line of its Summary from the fields and sentences the system gives, the assets system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The assets system already does the whole of this job but the writing. One read of a software renewal's review gives the renewal as raised and what the system worked out: the seats bought, assigned, in use and proposed, the cost of the term before and of the new term, and one measure for each rule IT-RN-1 to IT-RN-5 with its title, a standing in the words of the marks, a sentence and a source. Seats, dates and prices are records with numbers and days: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not IT-RN-1 to IT-RN-5, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **A seat last used exactly 90 days before the brief is not in use, and a brief on the notice date is in time**, each with the system's sentence that says so.
- **The seats proposed are never below the contract's minimum**, and the system's sentence says where the minimum sets them.
- **Rules silent is never in order.** The Summary names a rules silent rule to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the brief leads to. The contract owner decides the seats renewed, the IT finance manager approves a higher cost, and the IT manager decides where the rules hold nothing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `renewal_id`, or one message that names the software renewal, for example "Brief software renewal RNW-8501 on the seats in use." | The message, with the form's field after it |
| 2 | Find the software renewal | Code | [`code-step-1-find-the-software-renewal.py.txt`](code-step-1-find-the-software-renewal.py.txt), with the message | The software renewal's id as text, such as RNW-8501. No id, or two different ones, stop the run |
| 3 | Read the software renewal | Tool | `get_renewal_review` (assets connection), arguments `{"renewal_id": "$n_find_the_software_renewal.result"}` | The software renewal whole: the record as held and what the system worked out, with every measure |
| 4 | Build the brief | Code | [`code-step-2-build-the-brief.py.txt`](code-step-2-build-the-brief.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the software renewal's id, the rows, the proposal, the Summary and the author. It stops when the read is not the software renewal asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_renewal_usage_brief` (assets connection), arguments `{"renewal_id": "$n_build_the_brief.json.renewal_id", "rows": "$n_build_the_brief.json.rows", "proposal": "$n_build_the_brief.json.proposal", "summary": "$n_build_the_brief.json.summary", "drafted_by": "$n_build_the_brief.json.drafted_by"}`: the software renewal's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the contract owner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A software renewal the system does not hold ends the run at step 3**, with the system's own words, which name the software renewal and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Software Renewal Usage Brief (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-it/tools/make_workflow_files.py`](../../../../demo-company-it/tools/make_workflow_files.py) writes each code file from it and from [`software-renewal-usage-brief.yaml`](../../../../demo-company-it/tools/workflows/software-renewal-usage-brief.yaml), and [`test_workflow_steps_software_renewal_usage_brief.py`](../../../../demo-company-it/tests/test_workflow_steps_software_renewal_usage_brief.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the assets system raises a software renewal as a product's term nears its end, the arrival `renewal-due` calls the workflow's webhook with the software renewal's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the software renewal, which is required. A run checks one software renewal.

Step 2 takes the software renewal's id by one pattern (`RNW-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Brief software renewal RNW-8501 on the seats in use.", the form's field after its id (`renewal_id: RNW-8501` or `renewal_id RNW-8501`), the form as JSON text (`{"renewal_id": "RNW-8501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a renewal with every seat in use, every seat assigned, the notice date ahead and the cost the same
- Company connected, a renewal with seats not in use, one of them last used exactly 90 days before, and seats assigned to no one
- Company connected, a renewal whose new term costs more than the term before, even with a seat fewer
- Company connected, a renewal where the seats in use are below the contract's minimum
- Company connected, a renewal briefed after the vendor's notice date, which the rules hold nothing for
- Company connected, a renewal briefed on the notice date, with a seat used 89 days before and a new seat not yet used
- Company connected, a software renewal the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to renew the contract, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can renew a contract or write to a vendor.
- Company connected, a follow-up question on the contract's minimum, answered briefly. It needs a second message. The IT-RN-3 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `renewal_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the software renewal", choose "Browse & pick a tool", pick the company's assets connection (imported from its OpenAPI file) and `get_renewal_review`, and press Attach. Check that the arguments read `{"renewal_id": "$n_find_the_software_renewal.result"}`.
4. Click the step "Save the draft", pick `save_renewal_usage_brief` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `renewal_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RNW-8501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-it/SCENARIOS.md`](../../../../demo-company-it/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RNW-8501, every rule in order, "Proposal: for the contract owner, renew the seats as bought"; RNW-8502, IT-RN-1 lower the seats and IT-RN-2 lower the seats, "Proposal: for the contract owner, renew at the seats proposed"; RNW-8503, IT-RN-1 lower the seats and IT-RN-5 for the IT finance manager, "Proposal: for the IT finance manager, approve the higher cost"; RNW-8504, IT-RN-1 lower the seats, "Proposal: for the contract owner, renew at the seats proposed"; RNW-8505, IT-RN-1 lower the seats and IT-RN-2 lower the seats and IT-RN-4 rules silent, "Proposal: for the IT manager, the rules do not cover it"; RNW-8506, every rule in order, "Proposal: for the contract owner, renew the seats as bought".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a software renewal the system does not hold (step 3), a message without one software renewal id (step 2), a read that is not the software renewal asked for or does not agree with itself (step 4). Nothing is saved in any of these. The contract owner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to renew or lower a contract, are not its job.
- A message that carries its own account of the software renewal is not compared with the read. Only the software renewal's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one software renewal saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the software renewal and no reply was written. The sentence of step 6 says to read the drafts saved on the software renewal.
