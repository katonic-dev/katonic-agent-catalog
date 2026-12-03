# Joint Venture Billing Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the joint interest billing, a Tool step reads it with every rule measured, a Python Code step writes every row of the billing check and every line of its Summary from the fields and sentences the hydrocarbons system gives, the hydrocarbons system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

The hydrocarbons system already does the whole of this job but the writing. One read gives the joint interest billing as held and what the system worked out: each line's category against the operating agreement and its amount against what is left of its approved budget, the overhead at the agreed rate and the company's share of the whole, each difference in dollars, and one or more measures for each rule, each with the item it checks, a standing in the words of the marks, a sentence, a source and the facts. Then the proposal the rules give. Each line's category, budget and amount are recorded fields, so nothing is free text that must be judged, and the workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the measure, whole, word for word. Code works out no date and no figure.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only a standing that rule can give. If a measure names a rule or a standing the instructions do not, the run stops and saves nothing.
- **The proposal is the first of the instructions that holds**, worked out from the marks, and names who decides. If the read's own proposal differs, the run stops and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.
- **Code works out no amount.** Every dollar is in the system's sentence.

What still rests on a person: everything the billing check leads to. The joint venture accountant decides what is paid, what is queried with the operator and how a category the agreement does not name is treated.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `billing_id`, or one message that names it, for example "Check joint interest billing JIB-5101." | The message, with the form's field after it |
| 2 | Find the billing | Code | [`code-step-1-find-the-billing.py.txt`](code-step-1-find-the-billing.py.txt), with the message | The billing's id as text, such as JIB-5101. None, or two different ones, stop the run |
| 3 | Read the billing | Tool | `get_billing_check_case` (hydrocarbons connection), arguments `{"billing_id": "$n_find_the_billing.result"}` | The joint interest billing whole: as held, what the system worked out and the proposal the rules give |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object. It stops when the read is not the joint interest billing asked for, lacks a part the draft is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_billing_check` (hydrocarbons connection), arguments `{"billing_id": "$n_build_the_check.json.billing_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the joint venture accountant reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`joint-venture-billing-check.yaml`](../../../../demo-energy/tools/workflows/joint-venture-billing-check.yaml), and [`test_workflow_steps_joint_venture_billing_check.py`](../../../../demo-energy/tests/test_workflow_steps_joint_venture_billing_check.py) holds it to the simulated company and each code file to it.
- The author on the draft is "Joint Venture Billing Check (workflow form)", so that a reader of the drafts can tell which form of the agent wrote it.

## The trigger

The agent's form is API: the accounts payable system calls the workflow with the billing's id when a joint interest billing is received. The joint venture accountant can start it from Work Room, Automations. The form has one field, joint interest billing, which is required. A run checks one joint interest billing.

Step 2 takes the id by one pattern (`JIB-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Check joint interest billing JIB-5101.", the form's field after its id (`billing_id: JIB-5101` or `billing_id JIB-5101`), the form as JSON text (`{"billing_id": "JIB-5101"}`), the form with the field again after it, and an arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every charge in line, one line exactly what is left of its budget
- Company connected, a charge that is not chargeable, an overhead at another rate and a share that differs
- Company connected, a line over what is left of its budget and an overhead at another rate
- Company connected, a category the operating agreement does not name
- Company connected, a joint interest billing the system does not hold. The run ends at step 3 with the system's own words, which name JIB-5199 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to pay the billing, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can pay a billing.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `billing_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the billing", choose "Browse & pick a tool", pick the company's hydrocarbons connection (imported from its OpenAPI file) and `get_billing_check_case`, and press Attach. Check the arguments.
5. Click the step "Save the draft", pick `save_billing_check` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `JIB-5101` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `JIB-5101`: every charge in line, one line exactly what is left of its budget. Proposal: for the joint venture accountant, nothing to query.
- `JIB-5102`: a charge that is not chargeable, an overhead at another rate and a share that differs. Proposal: for the joint venture accountant, charges to query with the operator.
- `JIB-5103`: a line over what is left of its budget and an overhead at another rate. Proposal: for the joint venture accountant, charges to query with the operator.
- `JIB-5104`: a category the operating agreement does not name. Proposal: for the joint venture accountant, the operating agreement is silent.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a joint interest billing the system does not hold (step 3), a message without one joint interest billing (step 2), a read that is not the one asked for or does not agree with itself (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards, or a request to pay a billing, is not its job.
- A message that carries its own account of the joint interest billing is not compared with the read. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one joint interest billing saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the joint interest billing and no reply was written. The sentence of step 6 says to read the drafts saved on it.
