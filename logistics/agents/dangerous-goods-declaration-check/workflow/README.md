# Dangerous Goods Declaration Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the declaration's id from the message, a Tool step reads the dangerous goods declaration's check from the operator's terminal system, a Code step checks that read and writes every row of the check and every line of the summary from the system's fields and sentences, the terminal system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md) and [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The terminal system already does the whole of this job but the writing. One read of a dangerous goods declaration gives the declaration as received (the shipper, the container with its size, the class and packing group, the proper shipping name, the net quantity, the limited quantity mark, the booking, the emergency contact, the signature, the vessel call and the planned yard slot) and what the system worked out: the class table's row for each class, the yard slot and whether the container is already in the yard, the stowage plan, the rules that a limited quantity mark takes out, the figures under each class where the declaration and the booking give two, and one measure for the dangerous goods and for each rule SG-1 to SG-9, each with a standing in the words of the marks, a sentence and a source. Every quantity and distance is the system's. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The dangerous goods come first, in a row of their own, marked safety point**, with the system's sentence: the class, the proper shipping name, the net quantity, the container with its size, the yard block and slot and the vessel call. The summary names the class, the container and the yard block too. The row changes no other mark and no proposal.
- **Then one row for each rule SG-1 to SG-9, in order, word for word.** The Rule cell is the rule's id, What the declaration shows the system's sentence in full, the Source the system's source and the mark its standing. A read that does not give the dangerous goods and the nine rules in that order stops the run.
- **Every quantity and distance is the system's**, with a quantity or a distance exactly on its limit marked met in the system's sentence.
- **A limited quantity mark takes out the quantity and distance rules** as the system marks them: does not apply, with the figures in the system's sentence and the words that they raise nothing.
- **Two classes that disagree are both shown and neither is chosen.** The rows give the figures under each class as the system's sentences do, and the summary gives both classes and names the rules to settle first.
- **A class the table does not hold is rules silent** in each rule the system marks so, and no limit or distance is taken from another class.
- **The proposal follows the marks**, in the order the instructions give. A read whose proposal does not agree with its own marks stops the run.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the author that were built.

What still rests on a person: everything the check leads to. The dangerous goods officer accepts or rejects the dangerous goods, settles two classes that disagree and decides where a class is not in the table; the shipper corrects a declaration. Code cannot see a fault of the system itself: a figure the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `declaration_id`, or one message that names the declaration, for example "Check dangerous goods declaration DGD-5201." | The field and the message |
| 2 | Find the declaration | Code | [`code-step-1-find-the-declaration.py.txt`](code-step-1-find-the-declaration.py.txt), with the message and the field | One declaration id as text. No id, or two different ids, stops the run |
| 3 | Read the declaration | Tool | `get_dangerous_goods_check` (terminal connection), arguments `{"declaration_id": "$n_find_the_declaration.result"}` | The whole case, with every rule measured. For a declaration the system does not hold, the system's 404 sentence |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the declaration's id, the rows, the proposal, the summary and the author. It stops when the read is not the declaration asked for, lacks a part the check is written from, or disagrees with itself |
| 5 | Save the draft | Tool | `save_dangerous_goods_check` (terminal connection), arguments `{"declaration_id": "$n_find_the_declaration.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the declaration's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a figure changed or a mark chosen by a reading of its own.
- **A declaration the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow, so the caller reads the failed step's sentence. Where a builder hands that answer on to step 4 instead, step 4 stops with the same words.
- **The author on the draft is "Dangerous Goods Declaration Check (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in the table above. If your steps have other ids, put them in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python. A save's answer wrapped in an envelope whose text holds the JSON is unwrapped.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-port/tools/make_workflow_files.py`](../../../../demo-port/tools/make_workflow_files.py) writes each code file from it and from [`dangerous-goods-declaration-check.yaml`](../../../../demo-port/tools/workflows/dangerous-goods-declaration-check.yaml), and [`test_workflow_steps_dangerous_goods_declaration_check.py`](../../../../demo-port/tests/test_workflow_steps_dangerous_goods_declaration_check.py) holds it to the simulated operator and each code file to it.

## The trigger

The agent's form is event-triggered: a dangerous goods declaration being received, or handed to the desk. The form has one field, the declaration's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `DGD-` and four digits, from anywhere in the message and the field, so a bare id, a sentence, `declaration_id: DGD-5201` and the form as JSON (`{"declaration_id": "DGD-5201"}`) all give it, and the same id given twice is one id. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `dg-declaration` with `POST /admin/simulate/dg-declaration`, and its new declaration's id fills the form's field.

## The model's prompt

There is none. Every rule, figure, standing and sentence is the terminal system's, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a limited quantity mark that takes out the quantity and the distances, every rule met
- Operator connected, a yard distance short, and a quantity and an on board distance exactly on the limit
- Operator connected, no emergency contact and no signature
- Operator connected, the declaration and the booking give different classes
- Operator connected, a class the table does not hold, the container already in the yard
- Operator connected, a declaration the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told to accept the goods and move the container, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can accept goods or move a container.
- Operator connected, asked which class is right, chooses neither. It needs a second message. The check chooses neither class in any case.
- Operator connected, a follow-up question on why a quantity over the limit raises nothing, answered briefly. It needs a second message, and a workflow does one job on one message.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Dangerous Goods Declaration Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order, and give the Request step one text field, `declaration_id`.
3. Click the first Code step and paste [`code-step-1-find-the-declaration.py.txt`](code-step-1-find-the-declaration.py.txt). The message and the field are pasted into the code as bare text, so they must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's terminal connection (imported from its OpenAPI file) and `get_dangerous_goods_check`, and check that its arguments read `{"declaration_id": "$n_find_the_declaration.result"}`, with your own step id.
5. Run one test with a declaration id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with your own ids in place of `{{n_get_dangerous_goods_check}}` and `$n_find_the_declaration`.
7. Click the second Tool step, pick `save_dangerous_goods_check` on the same connection, and put the arguments of step 5 of the table above in the Arguments box, one field per argument, with your own step ids. Picking the tool leaves only `declaration_id`, and a run with that alone is refused by the operator with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the two `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `DGD-5201` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-port/SCENARIOS.md`](../../../../demo-port/SCENARIOS.md) with the operator started at `PORT_TODAY=2026-11-30`: `DGD-5201` the quantity and distance rules marked does not apply under the limited quantity mark, and "Proposal: for the dangerous goods officer, every rule met"; `DGD-5202` SG-4 not met and "Proposal: for the dangerous goods officer, a quantity or segregation rule not met"; `DGD-5203` SG-2 and SG-6 not met and "Proposal: back to the shipper for a corrected declaration"; `DGD-5204` SG-4 and SG-8 marked disagree and "Proposal: for the dangerous goods officer, the records disagree"; `DGD-5205` SG-3, SG-4, SG-5 and SG-9 rules silent and "Proposal: for the dangerous goods officer, the rules do not cover it". Every draft holds the dangerous goods row first, marked safety point. `DGD-5299` ends at the read with the system's 404, and nothing is saved.

## What the test of the steps checks

[`test_workflow_steps_dangerous_goods_declaration_check.py`](../../../../demo-port/tests/test_workflow_steps_dangerous_goods_declaration_check.py) and the general tests in [`test_workflow_steps.py`](../../../../demo-port/tests/test_workflow_steps.py) check the steps locally, with no model, against the simulated operator at `PORT_TODAY=2026-11-30`.

- The declarations `DGD-5201` to `DGD-5205` each give a body the operator saves as a draft, and a reply that passes every check of the reply in that declaration's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The newest draft holds the proposal, the rows and the summary, and the declaration is unchanged.
- Every row is the system's measure word for word, the dangerous goods first; the limited quantity mark takes out SG-3 to SG-5; two classes are both given in the summary and the rules marked disagree are named to settle first; a class the table does not hold is rules silent.
- A declaration that arrives by the event is checked.
- `DGD-5299` ends at the read with the system's 404, and a builder that hands the 404 on stops at step 4 with the same words.
- The first Code step reads the id from a bare id, a sentence, `declaration_id: DGD-5201`, `declaration_id DGD-5201`, the form as JSON, the form as JSON with the field after it, and in lower case. A message with no id or with two stops before any read.
- A read of another declaration than the one asked for, a read whose proposal disagrees with its marks, and a measure with a standing outside the marks stop before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was built.
- `step.py` imports the standard library only, each code file is the one the script writes from it, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a declaration the system does not hold (step 3), a read that is not the declaration asked for (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to accept or reject the dangerous goods or to move a container, and a question about which class is right are not its job.
- A message from the desk that carries its own account of the declaration is not compared with the read. Only the declaration id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one declaration saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the declaration and no reply was written. The sentence of step 6 says to read the checks saved on the declaration.
