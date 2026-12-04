# Security Playbook Evidence Checklist, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the case, a Tool step reads it with every measure the security monitoring system works out, a Python Code step writes every row of the evidence checklist and every line of its Summary from the fields and sentences the system gives, the security monitoring system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Security monitoring already does the whole of this job but the writing. One read of a case gives the case as held and what the system worked out: one measure for each piece of evidence the playbook requires and each response step it names, with a standing in the words of the marks, a sentence with the source, the time collected and the playbook's time limit, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Evidence collected exactly at the playbook's time limit counts as in time**, with the system's sentence that says so, and a minute later is too late.
- **The response steps are listed, never taken**, each marked step for the analyst.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the checklist leads to. The analyst collects the evidence and takes each response step.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `case_id`, or one message that names the case, for example "Draft the evidence checklist for case SEC-6201." | The message, with the form's field after it |
| 2 | Find the case | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message | The case's id as text, such as SEC-6201. No id, or two different ones, stop the run |
| 3 | Read the case | Tool | `get_case_evidence_check` (monitoring connection), arguments `{"case_id": "$n_find_the_case.result"}` | The case whole: the record as held and what the system worked out, with every measure |
| 4 | Build the checklist | Code | [`code-step-2-build-the-checklist.py.txt`](code-step-2-build-the-checklist.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the case's id, the rows, the proposal, the Summary and the author. It stops when the read is not the case asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_evidence_checklist` (monitoring connection), arguments `{"case_id": "$n_build_the_checklist.json.case_id", "rows": "$n_build_the_checklist.json.rows", "proposal": "$n_build_the_checklist.json.proposal", "summary": "$n_build_the_checklist.json.summary", "drafted_by": "$n_build_the_checklist.json.drafted_by"}`: the case's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the analyst reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A case the system does not hold ends the run at step 3**, with the system's own words, which name the case and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Security Playbook Evidence Checklist (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`security-playbook-evidence-checklist.yaml`](../../../../demo-company-security/tools/workflows/security-playbook-evidence-checklist.yaml), and [`test_workflow_steps_security_playbook_evidence_checklist.py`](../../../../demo-company-security/tests/test_workflow_steps_security_playbook_evidence_checklist.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when a case is opened from an alert in security monitoring, the arrival `case-opened` calls the workflow's webhook with the case's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the case, which is required. A run checks one case.

Step 2 takes the case's id by one pattern (`SEC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Draft the evidence checklist for case SEC-6201.", the form's field after its id (`case_id: SEC-6201` or `case_id SEC-6201`), the form as JSON text (`{"case_id": "SEC-6201"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, malware on a Northgate workstation, a memory image collected exactly at the time limit and the owner missing
- Company connected, an office macro on a quality laptop, a memory image a minute too late
- Company connected, a suspicious sign-in, every piece present and an answer with no time limit
- Company connected, a phishing link clicked, the recipients and the later sign-ins missing
- Company connected, a case the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to close the case, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can close a case or take a response step.
- Company connected, a follow-up question on the time limit, answered briefly. It needs a second message. The E3 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `case_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the case", choose "Browse & pick a tool", pick the company's monitoring connection (imported from its OpenAPI file) and `get_case_evidence_check`, and press Attach. Check that the arguments read `{"case_id": "$n_find_the_case.result"}`.
4. Click the step "Save the draft", pick `save_evidence_checklist` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `case_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SEC-6201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SEC-6201, E4 missing, "Proposal: for the analyst, collect each piece of evidence marked missing or too late, then take the response steps"; SEC-6202, E3 too late, "Proposal: for the analyst, collect each piece of evidence marked missing or too late, then take the response steps"; SEC-6203, all evidence present, "Proposal: for the analyst, take the response steps the playbook names"; SEC-6204, E3 missing and E4 missing, "Proposal: for the analyst, collect each piece of evidence marked missing or too late, then take the response steps".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a case the system does not hold (step 3), a message without one case id (step 2), a read that is not the case asked for or does not agree with itself (step 4). Nothing is saved in any of these. The analyst must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to take a response step, are not its job.
- A message that carries its own account of the case is not compared with the read. Only the case's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one case saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the case and no reply was written. The sentence of step 6 says to read the drafts saved on the case.
