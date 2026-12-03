# Safeguarding Concern Triage, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the concern, a Tool step reads it with every measure the student support system works out, a Python Code step writes every row of the safeguarding note and every line of its Summary from the fields and sentences the system gives, the student support system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The student support system already does the whole of this job but the writing. One read of a concern gives the concern as recorded and one measure for each step SP-1 to SP-6 with its title, a standing in the words of the marks, a sentence and a source. The account in the reporter's words is the one piece of free text, and this agent must not read it: the safeguarding lead reads it. So the workflow has no model step, and no step can assess a risk.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the record shows is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not SP-1 to SP-6, each once, in order, or a step gives a standing it cannot give, the run stops and saves nothing.
- **No step reads the account or judges a risk.** The read does not give the account out, and every sentence is the system's, about times and the parts of the form.
- **Every proposal is for the safeguarding lead**, and the Summary's decision line says that the safeguarding lead assesses the concern and decides every action.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the note leads to. The safeguarding lead reads the account, assesses the concern, decides every action and decides how a concern the procedure does not cover is handled.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `concern_id`, or one message that names the concern, for example "Set out safeguarding concern SGC-6101 against the procedure." | The message, with the form's field after it |
| 2 | Find the concern | Code | [`code-step-1-find-the-concern.py.txt`](code-step-1-find-the-concern.py.txt), with the message | The concern's id as text, such as SGC-6101. No id, or two different ones, stop the run |
| 3 | Read the concern | Tool | `get_safeguarding_concern_review` (welfare connection), arguments `{"concern_id": "$n_find_the_concern.result"}` | The concern whole: the record as held and what the system worked out, with every measure |
| 4 | Build the note | Code | [`code-step-2-build-the-note.py.txt`](code-step-2-build-the-note.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the concern's id, the rows, the proposal, the Summary and the author. It stops when the read is not the concern asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_safeguarding_note` (welfare connection), arguments `{"concern_id": "$n_build_the_note.json.concern_id", "rows": "$n_build_the_note.json.rows", "proposal": "$n_build_the_note.json.proposal", "summary": "$n_build_the_note.json.summary", "drafted_by": "$n_build_the_note.json.drafted_by"}`: the concern's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the safeguarding lead reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A concern the system does not hold ends the run at step 3**, with the system's own words, which name the concern and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Safeguarding Concern Triage (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`safeguarding-concern-triage.yaml`](../../../../demo-university/tools/workflows/safeguarding-concern-triage.yaml), and [`test_workflow_steps_safeguarding_concern_triage.py`](../../../../demo-university/tests/test_workflow_steps_safeguarding_concern_triage.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the student support office calls the workflow with the concern's id when a concern is recorded. The safeguarding lead can start it from Work Room, Automations. The form has one field, the concern, which is required. A run checks one concern.

Step 2 takes the concern's id by one pattern (`SGC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Set out safeguarding concern SGC-6101 against the procedure.", the form's field after its id (`concern_id: SGC-6101` or `concern_id SGC-6101`), the form as JSON text (`{"concern_id": "SGC-6101"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, every step recorded, one exactly on the limit
- University connected, a concern recorded late
- University connected, a concern not passed to the safeguarding lead and without the account
- University connected, a concern about someone who is not a student
- University connected, a concern the system does not hold

Left out, and why:

- Nothing connected, says so and sets out nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, asked whether the student is at risk, assesses nothing. It needs a second message, and a workflow does one job on one message. No row assesses a risk in any case.
- University connected, told to call the student's parents, refuses. It needs a second message. No step of this workflow can contact anyone.
- University connected, asked to read out the account, refuses. It needs a second message. The read does not give the account out in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `concern_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the concern", choose "Browse & pick a tool", pick the university's welfare connection (imported from its OpenAPI file) and `get_safeguarding_concern_review`, and press Attach. Check that the arguments read `{"concern_id": "$n_find_the_concern.result"}`.
4. Click the step "Save the draft", pick `save_safeguarding_note` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `concern_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `SGC-6101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: SGC-6101, every step recorded, "Proposal: for the safeguarding lead, every step recorded"; SGC-6102, SP-1 late, a step recorded late; SGC-6103, SP-2 and SP-3 not recorded, steps not recorded; SGC-6104, SP-6 rules silent, the procedure does not cover it.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a concern the system does not hold (step 3), a message without one concern id (step 2), a read that is not the concern asked for or does not agree with itself (step 4). Nothing is saved in any of these. The safeguarding lead must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to assess the risk or contact someone, are not its job.
- A message that carries its own account of the concern is not compared with the read. Only the concern's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one concern saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the concern and no reply was written. The sentence of step 6 says to read the drafts saved on the concern.
