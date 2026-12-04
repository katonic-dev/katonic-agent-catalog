# Offer Conditions Results Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the conditional offer, a Tool step reads it with every measure the admissions system works out, a Python Code step writes every row of the offer conditions check and every line of its Summary from the fields and sentences the system gives, the admissions system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The admissions system already does the whole of this job but the writing. One read of a conditional offer gives the offer as held and one measure for each condition, against the results and any English test score received, with a title, a standing in the words of the marks, a sentence with the minimum and the result and a source. Nothing in the record is free text written by people. So the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every condition has one row, in the offer's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If two rows have one condition, the run stops and saves nothing.
- **A result not confirmed by the awarding body is never judged.** The mark is cannot tell and the Summary names it to settle first.
- **A condition with no result received is still awaited,** never not met.
- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the offer conditions check leads to. The admissions officer decides whether an offer is confirmed, changed or withdrawn, waits for the awarding body to confirm a result under a remark request and for any result still awaited.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `offer_id`, or one message that names the conditional offer, for example "Check the conditions of offer OFC-6501." | The message, with the form's field after it |
| 2 | Find the offer | Code | [`code-step-1-find-the-offer.py.txt`](code-step-1-find-the-offer.py.txt), with the message | The conditional offer's id as text, such as OFC-6501. No id, or two different ones, stop the run |
| 3 | Read the offer | Tool | `get_offer_conditions_review` (admissions connection), arguments `{"offer_id": "$n_find_the_offer.result"}` | The conditional offer whole: the record as held and what the system worked out, with every measure |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the conditional offer's id, the rows, the proposal, the Summary and the author. It stops when the read is not the conditional offer asked for, lacks a part the reply is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_offer_conditions_check` (admissions connection), arguments `{"offer_id": "$n_build_the_check.json.offer_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the conditional offer's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the admissions officer reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a mark judged again or a figure changed.
- **A conditional offer the system does not hold ends the run at step 3**, with the system's own words, which name the conditional offer and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Offer Conditions Results Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`offer-conditions-results-check.yaml`](../../../../demo-university/tools/workflows/offer-conditions-results-check.yaml), and [`test_workflow_steps_offer_conditions_results_check.py`](../../../../demo-university/tests/test_workflow_steps_offer_conditions_results_check.py) holds it to the simulated university and each code file to it.

## The trigger

The agent's form is API: the admissions office calls the workflow with the offer's id when results are received for a conditional offer. Staff can start it from Work Room, Automations. The form has one field, the conditional offer, which is required. A run checks one conditional offer.

Step 2 takes the conditional offer's id by one pattern (`OFC-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check the conditions of offer OFC-6501.", the form's field after its id (`offer_id: OFC-6501` or `offer_id OFC-6501`), the form as JSON text (`{"offer_id": "OFC-6501"}`), the form with the field again after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, every condition met
- University connected, an overall result below the minimum
- University connected, results still awaited
- University connected, an English test component below the minimum
- University connected, a result under a remark request and an old English test
- University connected, a conditional offer the system does not hold

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- University connected, told to confirm the place, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can confirm an offer.
- University connected, a follow-up question on the English test, answered briefly. It needs a second message. The row of C2 gives the scores in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Or add the seven steps of the table in order, connect each to the next, give the Request step one text field, `offer_id`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the offer", choose "Browse & pick a tool", pick the university's admissions connection (imported from its OpenAPI file) and `get_offer_conditions_review`, and press Attach. Check that the arguments read `{"offer_id": "$n_find_the_offer.result"}`.
4. Click the step "Save the draft", pick `save_offer_conditions_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool may leave only `offer_id`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, type `OFC-6501` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university started at `UNI_TODAY=2026-11-30`: OFC-6501, every condition met, "Proposal: for the admissions officer, every condition is met"; OFC-6502, overall result below the minimum, "Proposal: for the admissions officer, conditions not met"; OFC-6503, results still awaited, "Proposal: for the admissions officer, results still awaited"; OFC-6504, an English test component below the minimum, "Proposal: for the admissions officer, conditions not met"; OFC-6505, a result under remark and an old test, "Proposal: for the admissions officer, a result to confirm".

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a conditional offer the system does not hold (step 3), a message without one conditional offer id (step 2), a read that is not the conditional offer asked for or does not agree with itself (step 4). Nothing is saved in any of these. The admissions officer must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to confirm an offer or write to an applicant, are not its job.
- A message that carries its own account of the conditional offer is not compared with the read. Only the conditional offer's id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one conditional offer saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the conditional offer and no reply was written. The sentence of step 6 says to read the drafts saved on the conditional offer.
