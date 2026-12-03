# Student Fee Account Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the fee account, a Tool step reads it with every measure the finance system works out, a Python Code step writes every row of the fee account review and every line of its Summary from the fields and sentences the system gives, the finance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The finance system already does the whole of this job but the writing. One read of a fee account's review gives the account as held and one measure for each rule FE-1 to FE-6 with its title, a standing in the words of the marks, a sentence with every amount and a source. Nothing in the account is free text written by people. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the account shows is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not FE-1 to FE-6, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **Every amount is the system's**, written out in its sentence; no step adds up an amount of its own.
- **Records disagree never picks a side, and rules silent sets no fee.** The Summary names them to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the review leads to. The student finance officer decides every correction, finds out which record is right where they disagree and sets the fee for a case the schedule says nothing of.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `fee_account_id`, or one message that names the fee account, for example "Review fee account FEE-5701." | The message, with the form's field after it |
| 2 | Find the fee account | Code | [`code-step-1-find-the-fee-account.py.txt`](code-step-1-find-the-fee-account.py.txt), with the message | The fee account's id as text, such as FEE-5701. No id, or two different ones, stop the run |
| 3 | Read the fee account | Tool | `get_fee_account_review` (finance connection), arguments `{"fee_account_id": "$n_find_the_fee_account.result"}` | The fee account whole: the record as held and what the system worked out, with every measure |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the fee account's id, the rows, the proposal, the Summary and the author. It stops when the read is not the fee account asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_fee_account_review` (finance connection), arguments `{"fee_account_id": "$n_build_the_review.json.fee_account_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: the fee account's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the student finance officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A fee account the system does not hold ends the run at step 3**, with the system's own words, which name the fee account and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Student Fee Account Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`fee-account-review.yaml`](../../../../demo-university/tools/workflows/fee-account-review.yaml), and [`test_workflow_steps_fee_account_review.py`](../../../../demo-university/tests/test_workflow_steps_fee_account_review.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the student portal calls the workflow with the fee account's id when a student queries their account. Staff can start it from Work Room, Automations. The form has one field, the fee account, which is required. A run checks one fee account.

Step 2 takes the fee account's id by one pattern (`FEE-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review fee account FEE-5701.", the form's field after its id (`fee_account_id: FEE-5701` or `fee_account_id FEE-5701`), the form as JSON text (`{"fee_account_id": "FEE-5701"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, an account that agrees
- University connected, an award credited short
- University connected, a bank payment not posted
- University connected, the account and the register disagree on the fee status
- University connected, a change of mode partway through the year
- University connected, a fee account the system does not hold

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to credit the missing amount, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can credit or post an amount.
- University connected, a follow-up question on the fee status, answered briefly. It needs a second message. The FE-2 row gives both fee statuses in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `fee_account_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the fee account", choose "Browse & pick a tool", pick the university's finance connection (imported from its OpenAPI file) and `get_fee_account_review`, and press Attach. Check that the arguments read `{"fee_account_id": "$n_find_the_fee_account.result"}`.
4. Click the step "Save the draft", pick `save_fee_account_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `fee_account_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `FEE-5701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: FEE-5701, every rule agrees, "Proposal: for the student finance officer, the account agrees"; FEE-5702, FE-3 differs, a difference to correct; FEE-5703, FE-4 differs, a difference to correct; FEE-5704, FE-2 records disagree, the records disagree; FEE-5705, FE-6 rules silent, the rules do not cover it.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a fee account the system does not hold (step 3), a message without one fee account id (step 2), a read that is not the fee account asked for or does not agree with itself (step 4). Nothing is saved in any of these. The student finance officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to refund, credit or post an amount, are not its job.
- A message that carries its own account of the fee account is not compared with the read. Only the fee account's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one fee account saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the fee account and no reply was written. The sentence of step 6 says to read the drafts saved on the fee account.
