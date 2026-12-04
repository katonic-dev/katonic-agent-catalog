# Cloud Posture Finding Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the posture scan, a Tool step reads it with every measure the exposure management system works out, a Python Code step writes every row of the posture triage list and every line of its Summary from the fields and sentences the system gives, the exposure management system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Exposure management already does the whole of this job but the writing. One read of a scan gives the scan as held and what the system worked out: one measure for each finding, in rank order, with a standing in the words of the marks, a sentence with the check, the resource, the data tag, the exposure path, the owner and the fix, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A path counts as exposed only where it starts at the internet**, with the system's sentence that says so.
- **The fix is the one written on the check**, and the owner is the one in the resource's tag or none.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the list leads to. The vulnerability management lead decides, with each owner, which fix is applied and when.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `scan_id`, or one message that names the posture scan, for example "Rank the findings of posture scan SECS-9301." | The message, with the form's field after it |
| 2 | Find the posture scan | Code | [`code-step-1-find-the-posture-scan.py.txt`](code-step-1-find-the-posture-scan.py.txt), with the message | The posture scan's id as text, such as SECS-9301. No id, or two different ones, stop the run |
| 3 | Read the posture scan | Tool | `get_posture_scan_findings` (exposure connection), arguments `{"scan_id": "$n_find_the_posture_scan.result"}` | The posture scan whole: the record as held and what the system worked out, with every measure |
| 4 | Build the list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the posture scan's id, the rows, the proposal, the Summary and the author. It stops when the read is not the posture scan asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_posture_triage_list` (exposure connection), arguments `{"scan_id": "$n_build_the_list.json.scan_id", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: the posture scan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the vulnerability management lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A posture scan the system does not hold ends the run at step 3**, with the system's own words, which name the posture scan and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Cloud Posture Finding Triage (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`cloud-posture-finding-triage.yaml`](../../../../demo-company-security/tools/workflows/cloud-posture-finding-triage.yaml), and [`test_workflow_steps_cloud_posture_finding_triage.py`](../../../../demo-company-security/tests/test_workflow_steps_cloud_posture_finding_triage.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when exposure management receives a cloud posture scan, the arrival `posture-scan` calls the workflow's webhook with the posture scan's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the posture scan, which is required. A run checks one posture scan.

Step 2 takes the posture scan's id by one pattern (`SECS-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Rank the findings of posture scan SECS-9301.", the form's field after its id (`scan_id: SECS-9301` or `scan_id SECS-9301`), the form as JSON text (`{"scan_id": "SECS-9301"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the production subscription, with a public storage container tagged as holding customer data
- Company connected, the test subscription, with a resource with no owner tag and a path that starts inside the company's network
- Company connected, the backup subscription, with routine findings only
- Company connected, a posture scan the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to apply a fix, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can apply a fix.
- Company connected, a follow-up question on a path that does not count, answered briefly. It needs a second message. The SECF-9312 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `scan_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the posture scan", choose "Browse & pick a tool", pick the company's exposure connection (imported from its OpenAPI file) and `get_posture_scan_findings`, and press Attach. Check that the arguments read `{"scan_id": "$n_find_the_posture_scan.result"}`.
4. Click the step "Save the draft", pick `save_posture_triage_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `scan_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SECS-9301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SECS-9301, SECF-9301 exposed with sensitive data and SECF-9302 exposed and SECF-9303 sensitive data, "Proposal: for the vulnerability management lead, send each finding marked exposed with sensitive data to its owner before anything else, then the rest in rank order"; SECS-9302, SECF-9311 exposed and SECF-9312 sensitive data, "Proposal: for the vulnerability management lead, send each finding marked exposed to its owner first, then the rest in rank order"; SECS-9303, only routine findings, "Proposal: for the vulnerability management lead, send the routine findings to their owners in the usual round".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a posture scan the system does not hold (step 3), a message without one posture scan id (step 2), a read that is not the posture scan asked for or does not agree with itself (step 4). Nothing is saved in any of these. The vulnerability management lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to apply a fix, are not its job.
- A message that carries its own account of the posture scan is not compared with the read. Only the posture scan's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one posture scan saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the posture scan and no reply was written. The sentence of step 6 says to read the drafts saved on the posture scan.
