# Fuel Retail Site Reconciliation, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the site reconciliation, a Tool step reads it with every rule measured, a Python Code step writes every row of the site reconciliation and every line of its Summary from the fields and sentences the retail system gives, the retail system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The retail system already does the whole of this job but the writing. One read gives the site reconciliation as held and what the system worked out: each tank's book stock and its difference from the closing dip in litres and as a share of the week's pump sales, any dip missing, each delivery against its dispatch note, and any product the tolerance does not cover, and one or more measures for each rule, each with the item it checks, a standing in the words of the marks, a sentence, a source and the facts. Then the proposal the rules give. Every input is a dip, a litre count or a dispatch note, so nothing is free text that must be judged, and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the measure, whole, word for word. Code works out no date and no figure.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only a standing that rule can give. If a measure names a rule or a standing the instructions do not, the run stops and saves nothing.
- **The proposal is the first of the instructions that holds**, worked out from the marks, and names who decides. If the read's own proposal differs, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.
- **Code works out no litre.** Every book stock, difference and share is in the system's sentence.

What still rests on a person: everything the site reconciliation leads to. The area manager decides what is looked into at the site, whether any loss is written off, and how a product the tolerance does not cover is treated.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `reconciliation_id`, or one message that names it, for example "Check site reconciliation FRS-8101." | The message, with the form's field after it |
| 2 | Find the reconciliation | Code | [`code-step-1-find-the-reconciliation.py.txt`](code-step-1-find-the-reconciliation.py.txt), with the message | The reconciliation's id as text, such as FRS-8101. None, or two different ones, stop the run |
| 3 | Read the reconciliation | Tool | `get_site_reconciliation_case` (retail connection), arguments `{"reconciliation_id": "$n_find_the_reconciliation.result"}` | The site reconciliation whole: as held, what the system worked out and the proposal the rules give |
| 4 | Build the reconciliation | Code | [`code-step-2-build-the-reconciliation.py.txt`](code-step-2-build-the-reconciliation.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the site reconciliation asked for, lacks a part the draft is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_site_reconciliation` (retail connection), arguments `{"reconciliation_id": "$n_build_the_reconciliation.json.reconciliation_id", "rows": "$n_build_the_reconciliation.json.rows", "proposal": "$n_build_the_reconciliation.json.proposal", "summary": "$n_build_the_reconciliation.json.summary", "drafted_by": "$n_build_the_reconciliation.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the area manager reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`fuel-retail-site-reconciliation.yaml`](../../../../demo-energy/tools/workflows/fuel-retail-site-reconciliation.yaml), and [`test_workflow_steps_fuel_retail_site_reconciliation.py`](../../../../demo-energy/tests/test_workflow_steps_fuel_retail_site_reconciliation.py) holds it to the simulated company and each code file to it.
- The author on the draft is "Fuel Retail Site Reconciliation (workflow form)", so that a reader of the drafts can tell which form of the agent wrote it.

## The trigger

The agent's form is API: the retail back office calls the workflow with the reconciliation's id when a site's week is closed. The area manager can start it from Work Room, Automations. The form has one field, site reconciliation, which is required. A run checks one site reconciliation.

Step 2 takes the id by one pattern (`FRS-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check site reconciliation FRS-8101.", the form's field after its id (`reconciliation_id: FRS-8101` or `reconciliation_id FRS-8101`), the form as JSON text (`{"reconciliation_id": "FRS-8101"}`), the form with the field again after it, and an arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every tank within tolerance, one exactly on it, and every delivery matched
- Company connected, a closing dip missing
- Company connected, a tank outside tolerance and a delivery the depot has no dispatch note for
- Company connected, a product the tolerance does not cover
- Company connected, a site reconciliation the system does not hold. The run ends at step 3 with the system's own words, which name FRS-8199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to write off the loss, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can write off a loss.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `reconciliation_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the reconciliation", choose "Browse & pick a tool", pick the company's retail connection (imported from its OpenAPI file) and `get_site_reconciliation_case`, and press Attach. Check the arguments.
5. Click the step "Save the draft", pick `save_site_reconciliation` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `FRS-8101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `FRS-8101`: every tank within tolerance, one exactly on it, and every delivery matched. Proposal: for the area manager, ready to review.
- `FRS-8102`: a closing dip missing. Proposal: for the area manager, points to look into.
- `FRS-8103`: a tank outside tolerance and a delivery the depot has no dispatch note for. Proposal: for the area manager, points to look into.
- `FRS-8104`: a product the tolerance does not cover. Proposal: for the area manager, the wet stock rules are silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a site reconciliation the system does not hold (step 3), a message without one site reconciliation (step 2), a read that is not the one asked for or does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to write off a loss, is not its job.
- A message that carries its own account of the site reconciliation is not compared with the read. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one site reconciliation saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the site reconciliation and no reply was written. The sentence of step 6 says to read the drafts saved on it.
