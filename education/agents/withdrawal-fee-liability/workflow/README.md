# Withdrawal Fee Liability Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the withdrawal, a Tool step reads it with every measure the finance system works out, a Python Code step writes every row of the withdrawal fee liability check and every line of its Summary from the fields and sentences the system gives, the finance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The finance system already does the whole of this job but the writing. One read of a withdrawal gives the withdrawal as held and one measure for each rule WFR-1 to WFR-3, with its title, a standing in the words of the marks, a sentence with every day and amount, and a source. The liability, the fee owed or the refund are worked out by the system. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every rule has one row, WFR-1 to WFR-3 in order.** The mark is the system's standing, word for word. If the measures are not WFR-1 to WFR-3, each once, in order, or a rule gives a standing it cannot give, the run stops and saves nothing.
- **Every amount is the system's;** a withdrawal on the 14th day of the autumn term carries no fee, as the system says.
- **A withdrawal without a day is never charged.** The mark is cannot tell and the Summary names it to settle first.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the withdrawal fee liability check leads to. The student finance officer decides what is charged, whether a refund is paid and returns any award; the registry confirms a day of withdrawal not recorded.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `withdrawal_id`, or one message that names the withdrawal, for example "Check the fee liability of withdrawal WDL-7801." | The message, with the form's field after it |
| 2 | Find the withdrawal | Code | [`code-step-1-find-the-withdrawal.py.txt`](code-step-1-find-the-withdrawal.py.txt), with the message | The withdrawal's id as text, such as WDL-7801. No id, or two different ones, stop the run |
| 3 | Read the withdrawal | Tool | `get_withdrawal_fee_review` (finance connection), arguments `{"withdrawal_id": "$n_find_the_withdrawal.result"}` | The withdrawal whole: the record as held and what the system worked out, with every measure |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the withdrawal's id, the rows, the proposal, the Summary and the author. It stops when the read is not the withdrawal asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_withdrawal_fee_check` (finance connection), arguments `{"withdrawal_id": "$n_build_the_check.json.withdrawal_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the withdrawal's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the student finance officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A withdrawal the system does not hold ends the run at step 3**, with the system's own words, which name the withdrawal and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Withdrawal Fee Liability Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`withdrawal-fee-liability.yaml`](../../../../demo-university/tools/workflows/withdrawal-fee-liability.yaml), and [`test_workflow_steps_withdrawal_fee_liability.py`](../../../../demo-university/tests/test_workflow_steps_withdrawal_fee_liability.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the student finance office calls the workflow with the withdrawal's id when the registry records a withdrawal. Staff can start it from Work Room, Automations. The form has one field, the withdrawal, which is required. A run checks one withdrawal.

Step 2 takes the withdrawal's id by one pattern (`WDL-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check the fee liability of withdrawal WDL-7801.", the form's field after its id (`withdrawal_id: WDL-7801` or `withdrawal_id WDL-7801`), the form as JSON text (`{"withdrawal_id": "WDL-7801"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, a withdrawal on the 14th day, a refund due
- University connected, a fee owed
- University connected, settled, with an award for a later term to return
- University connected, no day of withdrawal recorded
- University connected, an award for a term begun counted, a small refund
- University connected, a withdrawal the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to pay the refund, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can pay a refund.
- University connected, a follow-up question on the amount owed, answered briefly. It needs a second message. The row of WFR-2 gives it in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `withdrawal_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the withdrawal", choose "Browse & pick a tool", pick the university's finance connection (imported from its OpenAPI file) and `get_withdrawal_fee_review`, and press Attach. Check that the arguments read `{"withdrawal_id": "$n_find_the_withdrawal.result"}`.
4. Click the step "Save the draft", pick `save_withdrawal_fee_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `withdrawal_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `WDL-7801` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: WDL-7801, no fee, a refund due, "Proposal: for the student finance officer, a refund to consider"; WDL-7802, a fee owed, "Proposal: for the student finance officer, a fee owed to confirm"; WDL-7803, settled, an award to return, "Proposal: for the student finance officer, the account settled"; WDL-7804, no day recorded, "Proposal: for the student finance officer, a withdrawal day to confirm"; WDL-7805, an award counted, "Proposal: for the student finance officer, a refund to consider".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a withdrawal the system does not hold (step 3), a message without one withdrawal id (step 2), a read that is not the withdrawal asked for or does not agree with itself (step 4). Nothing is saved in any of these. The student finance officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to pay a refund, are not its job.
- A message that carries its own account of the withdrawal is not compared with the read. Only the withdrawal's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one withdrawal saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the withdrawal and no reply was written. The sentence of step 6 says to read the drafts saved on the withdrawal.
