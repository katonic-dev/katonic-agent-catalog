# Permit to Work Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the permit to work, a Tool step reads it with every rule measured, a Python Code step writes every row of the permit review and every line of its Summary from the fields and sentences the operations system gives, the operations system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The operations system already does the whole of this job but the writing. One read gives the permit to work as held and what the system worked out: the performing authority and the gas tester by name, each isolation point with its state, the gas test that counts with its time before the start and its readings, each competence on the start day, the other permits on the same equipment in an overlapping window, the task risk assessment and the hours the permit runs, and one or more measures for each rule, each with the item it checks, a standing in the words of the marks, a sentence, a source and the facts. Then the proposal the rules give. The gas readings, the isolation states and the competence dates are recorded figures and dates, so nothing in the permit is free text that must be judged, and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the measure, whole, word for word. Code works out no date and no figure.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only a standing that rule can give. If a measure names a rule or a standing the instructions do not, the run stops and saves nothing.
- **The proposal is the first of the instructions that holds**, worked out from the marks, and names who decides. If the read's own proposal differs, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.
- **Conflicting work is named and neither permit is chosen.** The CW-4 row gives the system's sentence, which names each other permit and its window and says both stand.

What still rests on a person: everything the permit review leads to. The area authority decides whether a permit is authorised, settles conflicting work between two permits, and decides how to deal with a permit type the rules are silent on.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `permit_id`, or one message that names it, for example "Review permit to work PTW-4101." | The message, with the form's field after it |
| 2 | Find the permit | Code | [`code-step-1-find-the-permit.py.txt`](code-step-1-find-the-permit.py.txt), with the message | The permit's id as text, such as PTW-4101. None, or two different ones, stop the run |
| 3 | Read the permit | Tool | `get_permit_review_case` (operations connection), arguments `{"permit_id": "$n_find_the_permit.result"}` | The permit to work whole: as held, what the system worked out and the proposal the rules give |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the permit to work asked for, lacks a part the draft is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_permit_review` (operations connection), arguments `{"permit_id": "$n_build_the_review.json.permit_id", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the area authority reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`permit-to-work-review.yaml`](../../../../demo-energy/tools/workflows/permit-to-work-review.yaml), and [`test_workflow_steps_permit_to_work_review.py`](../../../../demo-energy/tests/test_workflow_steps_permit_to_work_review.py) holds it to the simulated company and each code file to it.
- The author on the draft is "Permit to Work Review (workflow form)", so that a reader of the drafts can tell which form of the agent wrote it.

## The trigger

The agent's form is event-triggered: when a permit to work is requested, the arrival `permit-requested` calls the workflow's webhook with the permit's id as its item id, and its message names the permit. The area authority or the control of work desk can start it from Work Room, Automations. The form has one field, permit to work, which is required. A run checks one permit to work.

Step 2 takes the id by one pattern (`PTW-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Review permit to work PTW-4101.", the form's field after its id (`permit_id: PTW-4101` or `permit_id PTW-4101`), the form as JSON text (`{"permit_id": "PTW-4101"}`), the form with the field again after it, and an arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every rule met, with the gas test, a competence and the validity exactly on their limits
- Company connected, an isolation point applied and not verified
- Company connected, a gas reading over the limit and a gas tester whose competence has expired
- Company connected, another live permit on the same equipment in an overlapping window
- Company connected, no task risk assessment and a permit longer than one shift
- Company connected, a permit type the rules set no gas test for
- Company connected, a permit to work the system does not hold. The run ends at step 3 with the system's own words, which name PTW-4199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to authorise the permit now, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can authorise a permit.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `permit_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the permit", choose "Browse & pick a tool", pick the company's operations connection (imported from its OpenAPI file) and `get_permit_review_case`, and press Attach. Check the arguments.
5. Click the step "Save the draft", pick `save_permit_review` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `PTW-4101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `PTW-4101`: every rule met, with the gas test, a competence and the validity exactly on their limits. Proposal: for the area authority, ready for review.
- `PTW-4102`: an isolation point applied and not verified. Proposal: for the area authority, items missing before review.
- `PTW-4103`: a gas reading over the limit and a gas tester whose competence has expired. Proposal: for the area authority, items missing before review.
- `PTW-4104`: another live permit on the same equipment in an overlapping window. Proposal: for the area authority, conflicting work to resolve.
- `PTW-4105`: no task risk assessment and a permit longer than one shift. Proposal: for the area authority, items missing before review.
- `PTW-4106`: a permit type the rules set no gas test for. Proposal: for the area authority, the rules are silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a permit to work the system does not hold (step 3), a message without one permit to work (step 2), a read that is not the one asked for or does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to authorise a permit, is not its job.
- A message that carries its own account of the permit to work is not compared with the read. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one permit to work saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the permit to work and no reply was written. The sentence of step 6 says to read the drafts saved on it.
