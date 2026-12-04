# Noisy Detection Rule Report, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the detection review, a Tool step reads it with every measure the security monitoring system works out, a Python Code step writes every row of the noise report and every line of its Summary from the fields and sentences the system gives, the security monitoring system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Security monitoring already does the whole of this job but the writing. One read of a detection review gives the review as held and what the system worked out: one measure for each rule, noisiest first, with the rule's name, a standing in the words of the marks, a sentence with the closed alerts, the false positives and their share and the rule's owner, and a source. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **Exactly 20 closed alerts is enough, and exactly 80 and 50 per cent count at the higher mark**, with the system's sentence that says so.
- **A rule with fewer than 20 closed alerts is never judged**, however high its share of false positives.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the report leads to. The detection engineer decides which rules are tuned or switched off, with each rule's owner.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `review_id`, or one message that names the detection review, for example "Draft the noise report for detection review SEDV-6101." | The message, with the form's field after it |
| 2 | Find the detection review | Code | [`code-step-1-find-the-detection-review.py.txt`](code-step-1-find-the-detection-review.py.txt), with the message | The detection review's id as text, such as SEDV-6101. No id, or two different ones, stop the run |
| 3 | Read the detection review | Tool | `get_detection_review_noise` (monitoring connection), arguments `{"review_id": "$n_find_the_detection_review.result"}` | The detection review whole: the record as held and what the system worked out, with every measure |
| 4 | Build the report | Code | [`code-step-2-build-the-report.py.txt`](code-step-2-build-the-report.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the detection review's id, the rows, the proposal, the Summary and the author. It stops when the read is not the detection review asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_noise_report` (monitoring connection), arguments `{"review_id": "$n_build_the_report.json.review_id", "rows": "$n_build_the_report.json.rows", "proposal": "$n_build_the_report.json.proposal", "summary": "$n_build_the_report.json.summary", "drafted_by": "$n_build_the_report.json.drafted_by"}`: the detection review's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the detection engineer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A detection review the system does not hold ends the run at step 3**, with the system's own words, which name the detection review and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Noisy Detection Rule Report (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-security/tools/make_workflow_files.py`](../../../../demo-company-security/tools/make_workflow_files.py) writes each code file from it and from [`noisy-detection-rule-report.yaml`](../../../../demo-company-security/tools/workflows/noisy-detection-rule-report.yaml), and [`test_workflow_steps_noisy_detection_rule_report.py`](../../../../demo-company-security/tests/test_workflow_steps_noisy_detection_rule_report.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the monthly detection review of a group of detection rules is ready in security monitoring, the arrival `detection-review` calls the workflow's webhook with the detection review's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the detection review, which is required. A run measures the rules of one detection review.

Step 2 takes the detection review's id by one pattern (`SEDV-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Draft the noise report for detection review SEDV-6101.", the form's field after its id (`review_id: SEDV-6101` or `review_id SEDV-6101`), the form as JSON text (`{"review_id": "SEDV-6101"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, the endpoint rules, a rule exactly on the noisy limit and a high share on too few alerts
- Company connected, the identity and mail rules, a share just below the noisy limit
- Company connected, the network rules, exactly 20 closed alerts and exactly 50 per cent
- Company connected, the cloud and data rules, no rule noisy or for review
- Company connected, a detection review the system does not hold

Left out, and why:

- Nothing connected, says so and measures nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to switch off a rule, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a rule.
- Company connected, a follow-up question on a high share left unjudged, answered briefly. It needs a second message. The SEDR-16 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `review_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the detection review", choose "Browse & pick a tool", pick the company's monitoring connection (imported from its OpenAPI file) and `get_detection_review_noise`, and press Attach. Check that the arguments read `{"review_id": "$n_find_the_detection_review.result"}`.
4. Click the step "Save the draft", pick `save_noise_report` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `review_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SEDV-6101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-security/SCENARIOS.md`](../../../../demo-company-security/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: SEDV-6101, SEDR-19 noisy and SEDR-34 noisy and SEDR-33 for review, "Proposal: for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review"; SEDV-6102, SEDR-11 noisy and SEDR-13 for review and SEDR-21 for review, "Proposal: for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review"; SEDV-6103, SEDR-18 noisy and SEDR-14 for review and SEDR-27 for review, "Proposal: for the detection engineer, tune or switch off each rule marked noisy, then look at each rule marked for review"; SEDV-6104, no rule noisy or for review, "Proposal: for the detection engineer, no rule needs tuning for the month".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a detection review the system does not hold (step 3), a message without one detection review id (step 2), a read that is not the detection review asked for or does not agree with itself (step 4). Nothing is saved in any of these. The detection engineer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to tune a rule, are not its job.
- A message that carries its own account of the detection review is not compared with the read. Only the detection review's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one detection review saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the detection review and no reply was written. The sentence of step 6 says to read the drafts saved on the detection review.
