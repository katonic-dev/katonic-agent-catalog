# Dormant and Ownerless Account Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the account check, a Tool step reads it with every measure the access security system works out, a Python Code step writes every row of the account check list and every line of its Summary from the fields and sentences the system gives, the access security system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Access security already does the whole of this job but the writing. One read of a check gives the check as held and what the system worked out: one measure for each account, with a standing in the words of the marks, a sentence with the holder or owner, the leaver list and the last sign-in, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Exactly 60 days counts for a person's account, and exactly 90 for a service account**, with the system's sentence that says so.
- **Nothing is disabled**: the identity security engineer decides.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The identity security engineer decides what is done with each account.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `check_id`, or one message that names the account check, for example "List the accounts of account check SEAK-8601." | The message, with the form's field after it |
| 2 | Find the account check | Code | [`code-step-1-find-the-account-check.py.txt`](code-step-1-find-the-account-check.py.txt), with the message | The account check's id as text, such as SEAK-8601. No id, or two different ones, stop the run |
| 3 | Read the account check | Tool | `get_account_check_accounts` (access connection), arguments `{"check_id": "$n_find_the_account_check.result"}` | The account check whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the account check's id, the rows, the proposal, the Summary and the author. It stops when the read is not the account check asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_account_check_list` (access connection), arguments `{"check_id": "$n_build_the_list.json.check_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the account check's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the identity security engineer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An account check the system does not hold ends the run at step 3**, with the system's own words, which name the account check and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Dormant and Ownerless Account Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`dormant-and-ownerless-account-check.yaml`](../../../../demo-company-security/tools/workflows/dormant-and-ownerless-account-check.yaml), and [`test_workflow_steps_dormant_and_ownerless_account_check.py`](../../../../demo-company-security/tests/test_workflow_steps_dormant_and_ownerless_account_check.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when access security opens an account check of a department or of the service accounts, the arrival `account-check` calls the workflow's webhook with the account check's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the account check, which is required. A run checks one account check.

Step 2 takes the account check's id by one pattern (`SEAK-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "List the accounts of account check SEAK-8601.", the form's field after its id (`check_id: SEAK-8601` or `check_id SEAK-8601`), the form as JSON text (`{"check_id": "SEAK-8601"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the people's accounts of Finance, with a leaver still enabled and an account exactly 60 days unused
- Company connected, the service accounts, two with no owner and one exactly 90 days unused
- Company connected, the people's accounts of Customer service, with a leaver, an account already disabled and two never signed in
- Company connected, an account check the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to disable the accounts, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can disable an account.
- Company connected, a follow-up question on an account exactly at the limit, answered briefly. It needs a second message. The rows give the system's sentences in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `check_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the account check", choose "Browse & pick a tool", pick the company's access connection (imported from its OpenAPI file) and `get_account_check_accounts`, and press Attach. Check that the arguments read `{"check_id": "$n_find_the_account_check.result"}`.
4. Click the step "Save the draft", pick `save_account_check_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `check_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SEAK-8601` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SEAK-8601, SEU-8134 holder has left and SEU-8132 dormant, "Proposal: for the identity security engineer, raise the disabling of each account marked holder has left with the service desk"; SEAK-8602, SEU-8141 no owner and SEU-8142 no owner and SEU-8143 dormant and SEU-8144 dormant, "Proposal: for the identity security engineer, find an owner for each account marked no owner before anything else is done"; SEAK-8603, SEU-8151 holder has left and SEU-8153 dormant, "Proposal: for the identity security engineer, raise the disabling of each account marked holder has left with the service desk".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an account check the system does not hold (step 3), a message without one account check id (step 2), a read that is not the account check asked for or does not agree with itself (step 4). Nothing is saved in any of these. The identity security engineer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to disable an account, are not its job.
- A message that carries its own account of the account check is not compared with the read. Only the account check's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one account check saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the account check and no reply was written. The sentence of step 6 says to read the drafts saved on the account check.
