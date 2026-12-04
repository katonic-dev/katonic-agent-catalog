# Policy Attestation Follow-Up, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the attestation follow-up, a Tool step reads it with every measure the compliance system works out, a Python Code step writes every row of the attestation follow-up and every line of its Summary from the fields and sentences the system gives, the compliance system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The compliance system already does the whole of this job but the writing. One read of a follow-up gives the follow-up as opened and what the system worked out: one measure for each member of the team, with their name, a standing in the words of the marks, a sentence and a source. The start dates, due dates, attestations and leave are fields of the records: nothing is left to read as text. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** The What the records show cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If an item comes twice, or the standings by item are not the standings of the measures, the run stops and saves nothing.
- **A reminder is only ever a draft**, in the system's words and marked as not sent.
- **No discipline is proposed**, and no reason is given for anyone.
- **Leave and joiners are the system's**: a person on long leave is an exception, and a joiner has 30 days.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the follow-up leads to. The compliance officer decides whether each reminder is sent, and the manager follows up with the team.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `follow_up_id`, or one message that names the attestation follow-up, for example "Follow up the attestations of RXAF-9301." | The message, with the form's field after it |
| 2 | Find the attestation follow-up | Code | [`code-step-1-find-the-attestation-follow-up.py.txt`](code-step-1-find-the-attestation-follow-up.py.txt), with the message | The attestation follow-up's id as text, such as RXAF-9301. No id, or two different ones, stop the run |
| 3 | Read the attestation follow-up | Tool | `get_attestation_follow_up_review` (compliance connection), arguments `{"follow_up_id": "$n_find_the_attestation_follow_up.result"}` | The attestation follow-up whole: the record as held and what the system worked out, with every measure |
| 4 | Build the follow-up | Code | [`code-step-2-build-the-follow-up.py.txt`](code-step-2-build-the-follow-up.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the attestation follow-up's id, the rows, the proposal, the Summary and the author. It stops when the read is not the attestation follow-up asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_attestation_follow_up` (compliance connection), arguments `{"follow_up_id": "$n_build_the_follow_up.json.follow_up_id", "rows": "$n_build_the_follow_up.json.rows", "proposal": "$n_build_the_follow_up.json.proposal", "summary": "$n_build_the_follow_up.json.summary", "drafted_by": "$n_build_the_follow_up.json.drafted_by"}`: the attestation follow-up's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the compliance officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **An attestation follow-up the system does not hold ends the run at step 3**, with the system's own words, which name the attestation follow-up and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Policy Attestation Follow-Up (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company-risk-compliance/tools/make_workflow_files.py`](../../../../demo-company-risk-compliance/tools/make_workflow_files.py) writes each code file from it and from [`policy-attestation-follow-up.yaml`](../../../../demo-company-risk-compliance/tools/workflows/policy-attestation-follow-up.yaml), and [`test_workflow_steps_policy_attestation_follow_up.py`](../../../../demo-company-risk-compliance/tests/test_workflow_steps_policy_attestation_follow_up.py) holds it to the simulated company and each code file to it.

## The trigger

The agent's form is event-triggered: when the attestation follow-up of a manager's team is opened, the arrival `attestation-follow-up` calls the workflow's webhook with the attestation follow-up's id as its item id, and the message of the arrival names it in its own words. Staff can start it from Work Room, Automations. The form has one field, the attestation follow-up, which is required. A run follows up the team of one attestation follow-up.

Step 2 takes the attestation follow-up's id by one pattern (`RXAF-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Follow up the attestations of RXAF-9301.", the form's field after its id (`follow_up_id: RXAF-9301` or `follow_up_id RXAF-9301`), the form as JSON text (`{"follow_up_id": "RXAF-9301"}`), the form with the field again after it, and the arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, an accounts payable team with one person not attested and one who attested late
- Company connected, a production team with a person on long leave beside one not attested
- Company connected, an installation team whose newest member joined after the campaign opened
- Company connected, a warehouse team with a person on leave and a person who has not started yet
- Company connected, a team whose only member has attested
- Company connected, an attestation follow-up the system does not hold

Left out, and why:

- Nothing connected, says so and follow ups nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to start discipline, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can send anything or write to an HR file.
- Company connected, a follow-up question on a joiner, answered briefly. It needs a second message. The EMP-3137 row gives the system's sentence in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `follow_up_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the attestation follow-up", choose "Browse & pick a tool", pick the company's compliance connection (imported from its OpenAPI file) and `get_attestation_follow_up_review`, and press Attach. Check that the arguments read `{"follow_up_id": "$n_find_the_attestation_follow_up.result"}`.
4. Click the step "Save the draft", pick `save_attestation_follow_up` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `follow_up_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `RXAF-9301` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company-risk-compliance/SCENARIOS.md`](../../../../demo-company-risk-compliance/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: RXAF-9301, EMP-3005 not attested, "Proposal: for the compliance officer, check the reminder drafts and decide whether to send them"; RXAF-9302, EMP-3027 exception and EMP-3250 not attested, "Proposal: for the compliance officer, check the reminder drafts and decide whether to send them"; RXAF-9303, every member attested or not yet due, "Proposal: for the compliance officer, every member of the team has attested or is not yet due: nothing to send"; RXAF-9304, EMP-3035 exception, "Proposal: for the compliance officer, check each exception and decide when the person attests"; RXAF-9305, every member attested or not yet due, "Proposal: for the compliance officer, every member of the team has attested or is not yet due: nothing to send".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: an attestation follow-up the system does not hold (step 3), a message without one attestation follow-up id (step 2), a read that is not the attestation follow-up asked for or does not agree with itself (step 4). Nothing is saved in any of these. The compliance officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to send a reminder or propose discipline, are not its job.
- A message that carries its own account of the attestation follow-up is not compared with the read. Only the attestation follow-up's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one attestation follow-up saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the attestation follow-up and no reply was written. The sentence of step 6 says to read the drafts saved on the attestation follow-up.
