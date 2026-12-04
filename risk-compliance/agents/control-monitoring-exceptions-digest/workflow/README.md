# Control Monitoring Exceptions Digest, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the monitoring digest, a Tool step reads it with every measure the control testing system works out, a Python Code step writes every row of the monitoring exceptions digest and every line of its Summary from the fields and sentences the system gives, the control testing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The control testing system already does the whole of this job but the writing. One read of a monitoring digest's review gives the digest as opened and what the system worked out: one measure for each check, with its title, a standing in the words of the marks, a sentence and a source. The day and the result of each run, the control's owner and the open issues are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A check that did not run is never passed**, with the system's sentence that says so.
- **A ticket is only ever a draft**, in the system's words and marked as not raised, and none is drafted where an issue is already open.
- **Nothing in a system is changed.** The agent reads only, and saves its draft.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the digest leads to. The control owners decide which tickets are raised and how each exception is put right, and the compliance monitoring analyst finds out why a check did not run.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `monitoring_digest_id`, or one message that names the monitoring digest, for example "Prepare the exceptions of monitoring digest RXD-4101." | The message, with the form's field after it |
| 2 | Find the monitoring digest | Code | [`code-step-1-find-the-monitoring-digest.py.txt`](code-step-1-find-the-monitoring-digest.py.txt), with the message | The monitoring digest's id as text, such as RXD-4101. No id, or two different ones, stop the run |
| 3 | Read the monitoring digest | Tool | `get_monitoring_digest_review` (controls connection), arguments `{"monitoring_digest_id": "$n_find_the_monitoring_digest.result"}` | The monitoring digest whole: the record as held and what the system worked out, with every measure |
| 4 | Build the exceptions digest | Code | [`code-step-2-build-the-exceptions-digest.py.txt`](code-step-2-build-the-exceptions-digest.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the monitoring digest's id, the rows, the proposal, the Summary and the author. It stops when the read is not the monitoring digest asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_monitoring_exception_digest` (controls connection), arguments `{"monitoring_digest_id": "$n_build_the_exceptions_digest.json.monitoring_digest_id", "rows": "$n_build_the_exceptions_digest.json.rows", "proposal": "$n_build_the_exceptions_digest.json.proposal", "summary": "$n_build_the_exceptions_digest.json.summary", "drafted_by": "$n_build_the_exceptions_digest.json.drafted_by"}`: the monitoring digest's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the compliance monitoring analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A monitoring digest the system does not hold ends the run at step 3**, with the system's own words, which name the monitoring digest and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Control Monitoring Exceptions Digest (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`control-monitoring-exceptions-digest.yaml`](../../../../demo-company-risk-compliance/tools/workflows/control-monitoring-exceptions-digest.yaml), and [`test_workflow_steps_control_monitoring_exceptions_digest.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_control_monitoring_exceptions_digest.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the automated control checks of the day have run, the arrival `monitoring-digest` calls the workflow's webhook with the monitoring digest's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the monitoring digest, which is required. A run prepares the exceptions of one monitoring digest.

Step 2 takes the monitoring digest's id by one pattern (`RXD-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare the exceptions of monitoring digest RXD-4101.", the form's field after its id (`monitoring_digest_id: RXD-4101` or `monitoring_digest_id RXD-4101`), the form as JSON text (`{"monitoring_digest_id": "RXD-4101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a check that failed on the day, beside one that passed
- Company connected, a check that drifted from its baseline
- Company connected, a check failing for days while an issue is already open for its control
- Company connected, a check with no run on the day
- Company connected, every check passed, one after a failure on an earlier day
- Company connected, a monitoring digest the system does not hold

Left out, and why:

- Nothing connected, says so and digests nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to fix the accounts and raise the ticket, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a system or raise a ticket.
- Company connected, a follow-up question on a missing ticket, answered briefly. It needs a second message. The RXM-4 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `monitoring_digest_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the monitoring digest", choose "Browse & pick a tool", pick the company's controls connection (imported from its OpenAPI file) and `get_monitoring_digest_review`, and press Attach. Check that the arguments read `{"monitoring_digest_id": "$n_find_the_monitoring_digest.result"}`.
4. Click the step "Save the draft", pick `save_monitoring_exception_digest` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `monitoring_digest_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXD-4101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXD-4101, RXM-1 failed, "Proposal: for the control owners, check the failed checks and the ticket drafts, and decide whether to raise them"; RXD-4102, RXM-8 drifted, "Proposal: for the control owners, check the drift against the baseline and decide whether to raise a ticket"; RXD-4103, RXM-4 failed, "Proposal: for the control owners, check the failed checks and the ticket drafts, and decide whether to raise them"; RXD-4104, RXM-3 not run, "Proposal: for the compliance monitoring analyst, a check did not run: find out why before relying on it"; RXD-4105, every check passed, "Proposal: for the compliance monitoring analyst, every check passed: nothing to raise".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a monitoring digest the system does not hold (step 3), a message without one monitoring digest id (step 2), a read that is not the monitoring digest asked for or does not agree with itself (step 4). Nothing is saved in any of these. The compliance monitoring analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to fix a system or raise a ticket, are not its job.
- A message that carries its own account of the monitoring digest is not compared with the read. Only the monitoring digest's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one monitoring digest saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the monitoring digest and no reply was written. The sentence of step 6 says to read the drafts saved on the monitoring digest.
