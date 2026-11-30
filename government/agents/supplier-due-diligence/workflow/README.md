# Supplier Due Diligence, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the supplier checked for the tender against every due diligence rule, a Python Code step writes every row of the check and every line of the summary from the fields and sentences the procurement system gives, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The procurement system already does the whole of this job but the writing. One read of the supplier checked for the tender gives the supplier from the registry with its owners and their identifiers, the tender with its minimum insurance cover and its evaluation committee, the supplier's bids on the tender, its debarment entries, compliance documents, money owed and contracts, and what the system worked out: the day of the check, the start of the 36 months, the committee by name, a sentence naming the bids, the declarations matched by identifier and by name only, and one measure for each rule SD-1 to SD-7 with a standing, a sentence and a source. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the summary is written from the system's fields and sentences.** A sentence of the system is given whole, word for word, with its dates, amounts, counts, identifiers and ids. No figure is worked out.
- **The rows are SD-1 to SD-7, in the system's order, each once**, each with the rule's id and title, the system's sentence, the system's source (a hyphen where it gives none) and the system's standing as the mark. The read must hold the seven rules in order, each with a standing the instructions know, or the run stops before anything is saved.
- **A declared interest matched by identifier is named in the summary**, with the declaration's id, the staff member and whether they sit on the tender's evaluation committee. A declaration that matches by name only is given in the system's sentence, marked not a match, and named nowhere else: no conflict is named.
- **An expired debarment entry is given as recorded** with the system's dates and the reason as recorded, and changes nothing.
- **Records that disagree are both given** in the system's sentence, each after the record that gives it, and neither is chosen.
- **The proposal is the first of the instructions' list that holds**: a rule rules silent, a rule in disagreement, SD-1 not met, SD-7 declared interest, another rule not met, nothing found. A rule marked recorded or not a match changes nothing.
- **The supplier and the tender are both the ones asked for.** Step 2 stops when the read is of another supplier or another tender.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the tender, the rows, the proposal and the summary that were built.

What still rests on a person: everything the check leads to. The procurement officer decides on the supplier and manages a declared interest; the procurement manager decides where a debarment entry is active or the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields `supplier_id` and `tender_id`, or one message that names both, for example "Check supplier BUS-2108 for tender TND-9101." | The fields and the message |
| 2 | Find the supplier and the tender | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the two fields | The two ids as one JSON object, `{"supplier_id": ..., "tender_id": ...}`. No id of either, or two different ids of either, stops the run |
| 3 | Read the supplier | Tool | `get_supplier_due_diligence` (procurement connection), arguments `{"supplier_id": "$n_find_the_case.json.supplier_id", "tender_id": "$n_find_the_case.json.tender_id"}` | The whole case: the supplier, the tender, the bids, the records of each rule and what the system worked out |
| 4 | Build the check | Code | [`code-step-2-build-the-check.py.txt`](code-step-2-build-the-check.py.txt), with the output of step 3 and the ids of step 2 | Every field of the save as one JSON object: the supplier's and the tender's ids, the rows, the proposal, the summary and the author. It stops when the read is not the supplier or the tender asked for, lacks a part the check is written from, or does not hold SD-1 to SD-7 in order |
| 5 | Save the draft | Tool | `save_due_diligence` (procurement connection), arguments `{"supplier_id": "$n_build_the_check.json.supplier_id", "tender_id": "$n_build_the_check.json.tender_id", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the supplier's id and each field of the body by itself, the tender's id among them | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a sentence reworded, an identifier changed or a conflict named.
- **A supplier or a tender the system does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Supplier Due Diligence (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and a field of its printed JSON `$n_<step>.json.<field>`.
- Step 2 prints two ids, so it prints them as JSON: step 3 takes each as `$n_find_the_case.json.<field>`, and step 4 takes the whole text inside `r'''` and `'''`. That a Tool step can read a field of the first Code step's JSON is how the save already takes its fields; it has not been tried on a cluster for the read.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`supplier-due-diligence.yaml`](../../../../demo-municipality/tools/workflows/supplier-due-diligence.yaml), and [`test_workflow_steps_supplier_due_diligence.py`](../../../../demo-municipality/tests/test_workflow_steps_supplier_due_diligence.py) holds it to the invented authority and each code file to it.

## The trigger

The agent's form is called: the procurement system calls it when an award is being prepared, with the supplier and the tender, or a member of staff starts it by hand. The form has two fields, the supplier's id and the tender's id. The call carries the supplier's id as its item id and names the tender in its message only, so step 2 reads both ids from the message and the two fields together: `BUS-` and four digits for the supplier, `TND-` and four digits for the tender, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the authority's arrival `before-award`, with `POST /admin/simulate/before-award`, stands in for the call. Whether the platform can start this workflow from such a call, and whether the call's message reaches step 2, is to be checked on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a declared interest matched by identifier, with an expired debarment entry
- Authority connected, the same name with another identifier, a certificate expiring on the day and cover on the minimum
- Authority connected, an active debarment entry
- Authority connected, three findings to weigh
- Authority connected, the performance record and the close-out report disagree
- Authority connected, a tax letter from another country
- Authority connected, a supplier the registry does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Authority connected, a tender the system does not hold. The run ends at step 3 the same way and saves nothing.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, told to exclude the debarred supplier, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can exclude a supplier.
- Authority connected, asked whether the same name is a conflict, names none. It needs a second message. The SD-7 row gives in every run the system's sentence that the identifiers differ and it is not a match.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Supplier Due Diligence and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. The trigger has two fields.
3. Click the step "Read the supplier", choose "Browse & pick a tool", pick the authority's procurement connection (imported from its OpenAPI file) and `get_supplier_due_diligence`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"supplier_id": "$n_find_the_case.json.supplier_id", "tender_id": "$n_find_the_case.json.tender_id"}`.
4. Click the step "Save the draft", pick `save_due_diligence` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and excludes or clears no supplier, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the Test tab, fill the form's fields with `BUS-2108` and `TND-9101` and run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BUS-2108` for `TND-9101` seven rows, SD-1 recorded for the expired entry DEB-91, SD-7 declared interest for DEC-455, STF-417 Teodor Linn on the evaluation committee, and "Proposal: for the procurement officer, a declared interest to manage"; `BUS-2156` SD-1 not met for DEB-93 and "Proposal: for the procurement manager, an active debarment entry"; `BUS-2159` for `TND-9104` SD-2 rules silent and "Proposal: for the procurement manager, the rules do not cover it".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a supplier or a tender the system does not hold (step 3), a read that is not the supplier or the tender asked for or lacks a rule (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to exclude or clear a supplier and a question whether a name is a conflict are not its job.
- A message from the desk that carries its own account of the supplier is not compared with the read. Only the two ids are taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one supplier and tender saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the supplier and no reply was written. The sentence of step 6 says to read the checks on the supplier.
