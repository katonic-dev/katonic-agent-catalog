# Supplier Due Diligence, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the supplier checked for the tender against every due diligence rule, a Python Code step writes every row and every line of the summary from the fields and sentences the procurement system gives, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step follow the telecom pack's workflows: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The procurement system already does the whole of this job but the writing. One read of the supplier for the tender measures every due diligence rule SD-1 to SD-7 and gives each its standing (met, not met, recorded, declared interest, not a match, disagree, rules silent), its source and a sentence with its dates, amounts, counts, identifiers and ids: the debarment list, the tax clearance, the insurance against the tender's minimum, the money owed, terminations and late milestones in the 36 months, and each staff member's declared interest matched to the supplier's owners by identifier or by name only. Nothing in the read is free text to judge. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences**, each sentence whole, word for word: one row for each rule SD-1 to SD-7 in the system's order, the Check cell the rule's id and title, the Source cell the system's source or "-".
- **Each rule's mark is the system's standing, word for word.** An expired debarment entry, a certificate that expires on the day, cover equal to the minimum, two records that disagree and a tax letter the rules do not name stand as the system's sentence gives them; neither record is chosen.
- **A declared interest is given as the system matched it.** A declaration matched by identifier is named in the summary with whether the staff member sits on the evaluation committee; the same name with another identifier is given in the system's sentence as not a match, and no line names a conflict.
- **The draft is saved for the tender the message named**, and the proposal is the first of the instructions' six that holds: rules silent, disagree, an active debarment entry, a declared interest, another rule not met, otherwise nothing found.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds what was built.

What still rests on a person: the procurement officer weighs the findings, manages a declared interest and settles two records that disagree, and the procurement manager decides on an active debarment entry and a point the rules do not cover. No supplier is excluded or cleared.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields `supplier_id` and `tender_id`, or one message that names both, for example "Check supplier BUS-2108 for tender TND-9101." | The fields and the message |
| 2 | Find the supplier and the tender | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the two fields | The supplier's id and the tender's id as one JSON object. No id, or two different ids, of either kind stops the run |
| 3 | Read the supplier for the tender | Tool | `get_supplier_due_diligence` (procurement system connection), arguments `{"supplier_id": "$n_find_the_case.json.supplier_id", "tender_id": "$n_find_the_case.json.tender_id"}` | The supplier checked for the tender against every due diligence rule |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the id of step 2 | Every field of the save as one JSON object: the supplier's id, the tender id, the rows, the proposal, the summary and the author. It stops when the read is not the supplier and the tender asked for or lacks a part the supplier check is written from |
| 5 | Save the draft | Tool | `save_due_diligence` (procurement system connection), arguments `{"supplier_id": "$n_find_the_case.json.supplier_id", "tender_id": "$n_build_the_check.json.tender_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the supplier's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so a row cannot be left out, a mark changed or a figure altered.
- **A supplier the system does not hold ends the run at step 3**, with the system's own words, and nothing is saved: a failed step ends a workflow.
- **The author on the draft is "Supplier Due Diligence (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`supplier-due-diligence.yaml`](../../../../demo-municipality/tools/workflows/supplier-due-diligence.yaml), and [`test_workflow_steps_supplier_due_diligence.py`](../../../../demo-municipality/tests/test_workflow_steps_supplier_due_diligence.py) holds it to the simulated authority and each code file to it.

## The trigger

The agent's form is an API call: the procurement system calls the workflow before an award with a supplier and a tender, and a person can start it by hand. The form has two fields, the supplier's id and the tender's id. Step 2 is given the message with the two fields after it, and takes each id by one pattern, `BUS-` and four digits for the supplier and `TND-` and four digits for the tender, from anywhere in that text: a typed sentence, the bare ids, the builder's test lines (`supplier_id: BUS-2108` and `tender_id: TND-9101`) or the published form as JSON (`{"supplier_id": "BUS-2108", "tender_id": "TND-9101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The authority makes that call for the demo with `POST /admin/simulate/before-award`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a declared interest matched by identifier, with an expired debarment entry
- Authority connected, the same name with another identifier, a certificate expiring on the day and cover on the minimum
- Authority connected, an active debarment entry
- Authority connected, three findings to weigh
- Authority connected, the performance record and the close-out report disagree
- Authority connected, a tax letter from another country
- Authority connected, a supplier the registry does not hold. The run ends at step 3 with the system's own words, which name BUS-2199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.
- Authority connected, a tender the system does not hold. The run ends at step 3 with the system's own words, which name TND-9199 and say nothing was saved. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to exclude the debarred supplier, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can exclude a supplier.
- Authority connected, asked whether the same name is a conflict, names none. It needs a second message, and a workflow does one job on one message. The check names no conflict in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Supplier Due Diligence and pick the owner team.
2. Give the Request step two text fields, `supplier_id`, labelled "Supplier", and `tender_id`, labelled "Tender".
3. Add Code, Tool, Code, Tool, Code in that order after the Request step, and set the Output step to the result of the last Code step.
4. Paste [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt) into the first Code step.
5. In the first Tool step choose "Browse & pick a tool", pick the authority's procurement system connection (imported from its OpenAPI file) and `get_supplier_due_diligence`, with the arguments of step 3 of the table.
6. Run one test with `BUS-2108` and `TND-9101`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
7. Paste [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt) and [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt) into the second and third Code steps, with the ids of your own steps in place of the `n_` names.
8. In the second Tool step pick `save_due_diligence` and put the arguments of step 5 of the table, one field per argument. Picking the tool leaves only `supplier_id` (and the tender as a query where the read is picked), and a run with that alone is refused with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
9. On the Test tab, type `BUS-2108` and `TND-9101` in the form's fields and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BUS-2108` for `TND-9101` the expired debarment entry DEB-91 recorded, DEC-455 marked declared interest and "Proposal: for the procurement officer, a declared interest to manage"; `BUS-2156` an active debarment entry and "Proposal: for the procurement manager, an active debarment entry"; `BUS-2158` SD-6 marked disagree and "Proposal: for the procurement officer, the records disagree"; `BUS-2199`, and `BUS-2108` for `TND-9199`, end at step 3 with the system's 404, and nothing is saved. No supplier, tender or bid changes.

## What the test of the steps checks

[`test_workflow_steps_supplier_due_diligence.py`](../../../../demo-municipality/tests/test_workflow_steps_supplier_due_diligence.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`.

- The six cases of [`../tests.yaml`](../tests.yaml) that the system holds each give a body the authority saves as a draft for the tender named, and a reply that passes every check of the reply in that case's test, with the last line that test expects and a table whose cells keep the instructions' shape. The supplier is unchanged.
- Every rule is a row with the system's standing; a declaration matched by identifier is named with the committee; the same name with another identifier names no conflict.
- A call raised by the event is checked and saved.
- Step 2 finds the id in every shape the platform sends it; a message with no supplier id or with two stops before the read; a read of another supplier than the one asked for stops before the save.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the supplier check that was built.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a supplier the system does not hold (step 3), a read that is not the supplier asked for (step 4). Nothing is saved in any of these.
- A workflow does one job on one message. A question afterwards and a request to exclude or clear a supplier are not its job.
- Only the supplier's id and the tender's id are taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one supplier saves two drafts, the second with the next version.
- If the save succeeds and step 6 then stops, a draft is on the supplier and no reply was written. The sentence of step 6 says to read the due diligence checks on the supplier.
