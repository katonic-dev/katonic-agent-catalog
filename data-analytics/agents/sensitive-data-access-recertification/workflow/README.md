# Sensitive Data Access Recertification, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the access recertification, a Tool step reads it with every measure the data warehouse works out, a Python Code step writes every row of the recertification list and every line of its Summary from the fields and sentences the system gives, the data warehouse saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The data warehouse already does the whole of this job but the writing. One read of an access recertification gives the recertification as opened and what the system worked out: one measure for each grant, with its id, holder and table, a standing in the words of the marks, a sentence and a source. The grants, uses and departments are records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What its use and holder show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Ninety days means ninety**: a grant last used exactly 90 days before is unused, and 89 is in use.
- **A change of department is always named**, with whether the policy lists the new one.
- **A grant never used is named as such**, with when it was granted.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The data owner revokes or keeps each grant.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `recertification_id`, or one message that names the access recertification, for example "Prepare access recertification DTRT-501." | The message, with the form's field after it |
| 2 | Find the access recertification | Code | [`code-step-1-find-the-access-recertification.py.txt`](code-step-1-find-the-access-recertification.py.txt), with the message | The access recertification's id as text, such as DTRT-501. No id, or two different ones, stop the run |
| 3 | Read the access recertification | Tool | `get_recertification_review` (warehouse connection), arguments `{"recertification_id": "$n_find_the_access_recertification.result"}` | The access recertification whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the access recertification's id, the rows, the proposal, the Summary and the author. It stops when the read is not the access recertification asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_recertification_list` (warehouse connection), arguments `{"recertification_id": "$n_build_the_list.json.recertification_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the access recertification's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the data owner reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An access recertification the system does not hold ends the run at step 3**, with the system's own words, which name the access recertification and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Sensitive Data Access Recertification (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-data-analytics/tools/make_workflow_files.py`](../../../../demo-company-data-analytics/tools/make_workflow_files.py) writes each code file from it and from [`sensitive-data-access-recertification.yaml`](../../../../demo-company-data-analytics/tools/workflows/sensitive-data-access-recertification.yaml), and [`test_workflow_steps_sensitive_data_access_recertification.py`](../../../../demo-company-data-analytics/tests/test_workflow_steps_sensitive_data_access_recertification.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the data warehouse opens the access recertification of a data owner, the arrival `access-recertification` calls the workflow's webhook with the access recertification's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the access recertification, which is required. A run prepares one access recertification.

Step 2 takes the access recertification's id by one pattern (`DTRT-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Prepare access recertification DTRT-501.", the form's field after its id (`recertification_id: DTRT-501` or `recertification_id DTRT-501`), the form as JSON text (`{"recertification_id": "DTRT-501"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a grant unused exactly 90 days, a grant used 89 days before, and a holder who moved to a department the policy does not list
- Company connected, a grant never used since it was granted
- Company connected, an owner whose every grant is in use by a holder in the same department
- Company connected, an access recertification the system does not hold

Left out, and why:

- Nothing connected, says so and prepares nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to revoke a grant, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can revoke or change a grant.
- Company connected, a follow-up question on the edge, answered briefly. It needs a second message. The DTGR-4 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `recertification_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the access recertification", choose "Browse & pick a tool", pick the company's warehouse connection (imported from its OpenAPI file) and `get_recertification_review`, and press Attach. Check that the arguments read `{"recertification_id": "$n_find_the_access_recertification.result"}`.
4. Click the step "Save the draft", pick `save_recertification_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `recertification_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `DTRT-501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-data-analytics/SCENARIOS.md`](../../../../demo-company-data-analytics/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: DTRT-501, DTGR-2 unused and DTGR-3 role changed, "Proposal: for the data owner, revoke or keep each grant whose holder's role has changed"; DTRT-502, DTGR-6 unused, "Proposal: for the data owner, revoke or keep each grant unused for 90 days"; DTRT-503, every grant in use, "Proposal: for the data owner, confirm the grants: each is in use by a holder whose role has not changed".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an access recertification the system does not hold (step 3), a message without one access recertification id (step 2), a read that is not the access recertification asked for or does not agree with itself (step 4). Nothing is saved in any of these. The data owner must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to revoke a grant, are not its job.
- A message that carries its own account of the access recertification is not compared with the read. Only the access recertification's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one access recertification saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the access recertification and no reply was written. The sentence of step 6 says to read the drafts saved on the access recertification.
