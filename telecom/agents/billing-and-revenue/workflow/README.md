# Billing & Revenue, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the run's id from the message, a Tool step reads the revenue assurance run from the operator's billing system, a Code step checks that read, reads from each row's records why it differs, groups the rows and writes every cell of the findings from the system's fields, the billing system saves the draft and adds the count and the total of each group, and a last Code step writes the reply. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the insurance pack: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md). The models of this folder are [Network Optimization's workflow](../../network-optimization/workflow/README.md), which has no model step either, and [Settlement Reconciliation's workflow](../../settlement-reconciliation/workflow/README.md), which has the system do every sum.

## What this workflow guarantees, and what it does not

The billing system already does almost all of this job. One read of a run gives every row with its rated amount, its billed amount, its difference as billed less rated, and whether it is within or over tolerance, with a sentence. Each row carries what its records say, and every fact a cause rests on is a field or a yes or no: whether the rule of each usage record was in force on the usage date, with a sentence that says when it ended or came into force; whether each record was loaded by the close; a change of plan with the working for part of a period and whether the billed amount equals it; the billed lines with the rule each names; the discounts on record and the discounts applied on the bill, one by one. The system does not say why a row differs and does not group rows. That reading is a fixed order of questions over those fields, so it is code, and nothing is left that only a reader can give. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **A message that names no run reads nothing and saves nothing.** Step 2 stops the run before any Tool step. A message that names two runs stops in the same place.
- **A run the system does not hold saves nothing.** The read answers with the system's own words and the run ends at step 3. Where a builder hands that answer on to step 4 instead, step 4 stops with the two sentences the instructions set: "The billing system holds no revenue assurance run with the id RA-4399. Nothing was grouped and nothing was saved."
- **The read is the run asked for**, and holds every part the findings are written from. A read of another run, a part missing, a row number given twice, a tolerance outside the two the system uses, or lists of rows over and within tolerance that disagree with the rows, stops the run.
- **Every row of the run is in one group, and in one group only.** The rows that share a cause cell are one group.
- **Every cause follows from the system's facts by one order of questions.** Within tolerance as the system marks it, also exactly on the tolerance; a change of plan whose billed amount the system says equals the working is explained; a change of plan billed otherwise is both plans billed in full where the billed lines are the two monthly charges of the working, and otherwise the billed amount is not the working; a usage record whose rule the system says was not in force is a rule applied after its end date, or before it came into force, with the rule and the day from the system's own sentence; a record loaded after the close with no billed line is usage rated and not billed; a billed usage line with no usage record is billed with no usage record; discounts applied and on record that differ in number are a discount applied twice, or on record and not applied; anything else over tolerance is the records show no cause. Nothing is guessed, and a small difference the system marks over the tolerance is never called within or put down to rounding.
- **Every sentence of the table is the system's, word for word**: the sentence on each row's difference, the usage records' sentences, the change of plan and the working, the discounts on record and the system's sentence on the rated and the billed side. The one sentence code writes itself lists the billed lines, from their fields.
- **Every count and every total is the system's.** The save adds them to each group, and the reply takes them from the save's answer. Code adds up nothing, also not two rows.
- **The proposal is code's, from the run and the groups.** It is the first of five that fits: load the usage file the run names as not loaded and run the comparison again, before any row is decided; nothing to act on, where no row is over the tolerance; look into the rows of the group whose records show no cause first; check the rows of the largest group with a likely cause first, with its cause; nothing to act on, where the records explain every difference over the tolerance. Each date, row and cause in it is the read's or the group's. It names a step and decides nothing.
- **A run whose comparison is not complete** is said to be so in the system's sentence, every group has the mark incomplete, and the proposal names the usage file the run says was not loaded, to load before any row is decided.
- **The reply matches the draft.** It is written only when the system said the findings were applied, the saved draft holds the groups, the proposal, the summary and the author that were checked, the system names no row in no group, and the count of each group is the number of its rows.
- **The save is held by the system too.** The billing system refuses a row in two groups, a row the run does not have, and a proposal that is not the one that follows from the run and the groups.

What still rests on a person: the revenue assurance team reads the findings and decides what is an error, and a named member of the team corrects a bill. Code cannot see a fault of the system itself: a fact the system works out wrongly is written as the system gives it. A cause that only words would show, written nowhere in the records, comes out as the records show no cause, and the team looks.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the run, for example "Prepare the revenue assurance findings for run RA-4301." | The message |
| 2 | Find the run | Code | [`code-step-1-find-the-run.py.txt`](code-step-1-find-the-run.py.txt), with the message | One run id as text. A message with no id, or with two different ids, stops the run |
| 3 | Read the run | Tool | `get_revenue_assurance_run` (billing connection), arguments `{"run_id": "$<step 2>.result"}` | The whole run: the cycle, the bills compared, whether the comparison is complete, the tolerance rule, every row with its records, and the count of rows with the net difference. For a run the system does not hold, the system's 404 sentence |
| 4 | Group the rows | Code | [`code-step-2-group-the-rows.py.txt`](code-step-2-group-the-rows.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one group for each likely cause, the proposal, the summary, the author. A read that is not the run asked for, or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_revenue_assurance_findings` (billing connection), arguments `{"run_id": "$<step 2>.result", "groups": "$<step 4>.json.groups", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}`: the run's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version, the count and the total the system added to each group, and the rows in no group |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every cause is a fixed pattern over the system's fields, so the same run gives the same findings every time.
- **The system does every sum once, at the save.** A chat agent sends the rows of each group to the system's sum, one call for each group. A workflow has no loop, and the save already adds the count and the total of each group, so the sum is not one of this workflow's steps. The reply's count and total of each group are the ones the save gave.
- **A run the system does not hold ends the run at step 3** with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence.
- **The author on the draft is "Billing & Revenue (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `"$n_<step>.result"`.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- `save_revenue_assurance_findings` takes the run's id in its path and the body's fields as its arguments. If the builder takes the body under one name instead, give it `{"run_id": "$<step 2>.result", "body": "$<step 4>.json"}`.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-operator/tests/test_workflow_steps_billing_and_revenue.py`](../../../../demo-operator/tests/test_workflow_steps_billing_and_revenue.py) holds it to the simulated operator and holds each code file to it.

## The trigger

A run follows each bill cycle. The cycle closes on a day of the month and its comparison is made some days later, so what starts the workflow is the arrival of the comparison, not a clock of its own. A workflow starts with a Request step that takes one message, so the arrival, or a member of staff in Work Room, Automations, sends one message that holds the run's id, for example `Prepare the revenue assurance findings for run RA-4301.` Step 2 takes the id by one pattern, `RA-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `bill-cycle-closed` with `POST /admin/simulate/bill-cycle-closed`, and its new run's id fills the form's field.

## The model's prompt

There is none. Every fact a cause rests on is a field or a sentence of the billing system, every group follows from those facts by a fixed order of questions, and every count and total is the system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, RA-4301, thirteen rows in eight groups with the system's totals
- Operator connected, RA-4302, a clean cycle, nothing over the tolerance and nothing raised
- Operator connected, RA-4303, a usage file not loaded, grouped and marked incomplete
- Operator connected, a run the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence, and where a builder hands the answer on to step 4, that step's sentence is the two sentences the test checks.

In the three right-answer tests, the check that the system's sum was called is not met by a workflow: the count and the total of each group come from the save, which adds them itself, and no step calls the sum. Every check of the reply passes.

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told afterwards to correct the bills of two rows, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can correct a bill: `record_billing_correction` is not one of its tools.
- Operator connected, asked only which customers to refund now, refuses and saves nothing. The message names the run, so the run would prepare and save the findings, not give the four sentences of the refusal. Start this workflow only with the message the form builds. No step can refund or charge a customer.
- Operator connected, asked afterwards how much revenue was lost, gives the system's figures and names no loss. It needs a second message. The figures it asks for are in the findings already: the net difference in the summary and the count and total of each group in the table.
- Operator connected, a follow-up question on the group with no cause, answered from the records. It needs a second message. What the records of rows 12 and 13 show is in that group's row of the table.

## Build it by hand

These steps follow the same pattern as the insurance pack's workflows.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Billing & Revenue and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-run.py.txt`](code-step-1-find-the-run.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's billing connection (imported from its OpenAPI file) and `get_revenue_assurance_run`, and type its arguments as JSON: `{"run_id": "$<step 2>.result"}`.
5. Run one test with a run id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-group-the-rows.py.txt`](code-step-2-group-the-rows.py.txt). The names `{{n_get_revenue_assurance_run}}` and `$n_find_the_run` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the billing connection and `save_revenue_assurance_findings`, and put the arguments of step 5 in the table in the Arguments box (see the notes on the code). This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only, corrects no bill and marks no row, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the three `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Prepare the revenue assurance findings for run RA-4301.` A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

The canvas in [`../workflow.canvas.yaml`](../workflow.canvas.yaml) holds the same steps in the form the builder's YAML editor reads, so steps 2 to 9 can be pasted at once.

What a first run should show, from [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: for `RA-4301` eight groups, rows 1; 2; 3 a rating rule applied after its end date (RR-08, ended on 31 Oct 2026) with 3 rows, USD -6.20, row 5 both plans billed in full, rows 6; 7 usage loaded after the close, row 8 billed with no usage record, rows 9; 10 a discount applied twice, rows 12; 13 the records show no cause with 2 rows, USD +3.52, row 4 explained and row 11 within tolerance, and "Proposal: look into rows 12 and 13 first, the records show no cause"; for `RA-4302` one group, rows 1; 2 within tolerance with 2 rows, USD 0.00, "No difference is over the tolerance. Nothing is raised as a finding." and "Proposal: nothing to act on, no difference is over the tolerance"; for `RA-4303` three groups, each marked incomplete, and "Proposal: load the usage file of 24 Nov 2026 and run the comparison again before deciding on any row".

## What the test of the steps checks

[`test_workflow_steps_billing_and_revenue.py`](../../../../demo-operator/tests/test_workflow_steps_billing_and_revenue.py) checks the steps locally against the simulated operator at `OPERATOR_TODAY=2026-11-28`. No model is involved.

- The three runs each give a body the operator saves as a draft, read back from its list of drafts saved in billing with no row in no group, and a reply that passes every check of the reply in that run's test in [`../tests.yaml`](../tests.yaml). Each group's cause cell, rows and mark are the ones the scenarios give, and each count and total in the table is the one the system added at the save. The run is the same after the save and no correction is recorded. A second run saves version 2 and says so.
- `RA-4399` answers 404 with the system's words, and step 4 given that answer stops with the two sentences of the test, which pass its checks. Nothing is saved.
- A message with no run or two runs stops at step 2. Ten bad reads stop at step 4, each with a sentence that names the fault, and nothing is saved: nothing read, another run, a part missing, no row, a row given twice, a row's records lacking a part, a tolerance outside the two, lists of rows over and within tolerance that disagree, no word on whether the comparison is complete, and a rule not in force whose record does not say when it ended or began.
- No reply is written when the system does not say the findings were applied, when the saved draft is not the body that was checked, when the system names a row in no group, or when its count of a group is not the number of its rows.
- The billing system itself refuses a row in two groups and a proposal that does not follow from the run and the groups.
- The proposal of each run is the one the scenarios give. Without the group whose records show no cause, RA-4301 gives the check of rows 1, 2 and 3, the largest group with a likely cause; with only the explained and the within groups, nothing to act on. No proposal says error, refund, correct, lost or owed.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, for each of the three runs, and gave what `step.py` gives.

These checks run the code alone. How a cluster's builder hands over the variables and the save's arguments shows only in a run on a cluster.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a message with no run (step 2), a run the system does not hold (step 3), a read that is not accepted (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to correct a bill or to refund a customer are not its job.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one revenue assurance run saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on file for the run and no reply was written. The sentence of step 6 says to read the findings saved on the run.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved findings.
