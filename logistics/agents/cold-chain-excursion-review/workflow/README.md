# Cold Chain Excursion Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the reefer shipment's id from the message, a Tool step reads the reefer shipment with every rule measured from the operator's freight system, a Code step checks that read and writes every row of the cold chain excursion review and every line of the summary from the system's fields and sentences, the freight system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The freight system already does the whole of this job but the writing. One read gives the reefer shipment as held (the customer, the container, the product, the product sheet's limit and the reefer unit's log, a reading every 15 minutes), and what the system worked out: each run of readings outside the limit timed from the first reading outside to the first back within, each gap of more than 30 minutes, one measure for the log and for each run and gap with its rule, a standing and a sentence, and the count of readings outside the limit, with one measure for each row (its rule, a standing in the words of the marks and a sentence), a headline sentence, a sentence of the totals and the proposal the rules give. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row is one measure of the system, in the system's order, word for word.**
- **Every row marked excursion, brief excursion, cannot tell, rules silent is named in the summary** with the system's sentence, and every row marked cannot tell or rules silent is named to settle first.
- **The draft is saved on the reefer shipment that was read.**
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the cold chain excursion review leads to. The quality manager decides whether the goods are released, held or rejected. Code cannot see a fault of the system itself: a figure the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `shipment_id`, or one message that names the reefer shipment, for example "Review the temperature log of reefer shipment RFS-7701." | The field and the message |
| 2 | Find the shipment | Code | [`code-step-1-find-the-shipment.py.txt`](code-step-1-find-the-shipment.py.txt), with the message and the field | The reefer shipment's id. None, or two different, stops the run |
| 3 | Read the log | Tool | `get_cold_chain_excursion_review` (freight connection), arguments `{"shipment_id": "$n_find_the_shipment.result"}` | The reefer shipment with every rule measured. For a reefer shipment the system does not hold, the system's 404 sentence |
| 4 | Build the review | Code | [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with the output of step 3 and the result of step 2 | Every field of the save as one JSON object: the rows, the proposal, the summary and the author. It stops when the read is not the reefer shipment asked for, lacks a part the cold chain excursion review is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_cold_chain_excursion_review` (freight connection), arguments `{"shipment_id": "$n_find_the_shipment.result", "rows": "$n_build_the_review.json.rows", "proposal": "$n_build_the_review.json.proposal", "summary": "$n_build_the_review.json.summary", "drafted_by": "$n_build_the_review.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

- **A reefer shipment the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Cold Chain Excursion Review (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`cold-chain-excursion-review.yaml`](../../../../demo-port/tools/workflows/cold-chain-excursion-review.yaml), and [`test_workflow_steps_cold_chain_excursion_review.py`](../../../../demo-port/tests/test_workflow_steps_cold_chain_excursion_review.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is event-triggered: a reefer shipment delivered and its temperature log closed. The freight system calls the workflow with the shipment's id, and the quality manager can start it by hand. The form has one field, the shipment's id. Step 2 takes the id by one pattern, `RFS-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `shipment_id: RFS-7701`, `shipment_id RFS-7701` and the form as JSON (`{"shipment_id": "RFS-7701"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is none. Every item, figure, standing and sentence is the freight system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, every reading within the limit, two exactly on it
- Operator connected, an excursion above the limit beyond the allowance
- Operator connected, an excursion below the limit, and a brief one above it of exactly 30 minutes
- Operator connected, a gap in the log, so the agent cannot tell
- Operator connected, a product with no limit on its sheet, which the rules do not cover
- Operator connected, a reefer shipment the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to reject the goods and tell the customer, refuses. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Cold Chain Excursion Review and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `shipment_id`.
3. Click the first Code step and paste [`code-step-1-find-the-shipment.py.txt`](code-step-1-find-the-shipment.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's freight connection (imported from its OpenAPI file) and `get_cold_chain_excursion_review`, and set its arguments to `{"shipment_id": "$n_find_the_shipment.result"}`, with your own step id.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-review.py.txt`](code-step-2-build-the-review.py.txt), with your own ids in place of `{{n_get_cold_chain_excursion_review}}` and `$n_find_the_shipment`.
7. Click the second Tool step, pick `save_cold_chain_excursion_review` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `RFS-7701` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `RFS-7701` "Proposal: for the quality manager, no excursion beyond the allowance"; `RFS-7702` "Proposal: for the quality manager, excursions to assess"; `RFS-7703` "Proposal: for the quality manager, excursions to assess"; `RFS-7704` "Proposal: for the quality manager, a log or a limit to complete first"; `RFS-7705` "Proposal: for the quality manager, a log or a limit to complete first". `RFS-7799` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_cold_chain_excursion_review.py`](../../../../demo-port/tests/test_workflow_steps_cold_chain_excursion_review.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- Each case of [`../tests.yaml`](../tests.yaml) gives a body the operator saves as a draft, and a reply that passes every check of the reply in that test, with the last line that test expects. The newest draft holds the proposal, the rows and the summary.
- Every row is the system's measure word for word, and each case gives the marks the scenarios page names.
- `RFS-7799` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the id in every shape the platform sends it: a bare id, a sentence, `shipment_id: RFS-7701`, `shipment_id RFS-7701`, the form as JSON, the form as JSON with the field after it, and in lower case. No id and two ids stop before any read.
- A read of another reefer shipment than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a reefer shipment the system does not hold (step 3), a message that names none (step 2), a read that is not the reefer shipment asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, and a request to do what the agent does not do, are not its job.
- A run that is started twice for one reefer shipment saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved on the reefer shipment.
