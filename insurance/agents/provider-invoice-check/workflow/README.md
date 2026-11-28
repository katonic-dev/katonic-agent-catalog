# Provider Invoice Check, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the invoice with the provider's contract and the health system's check of every line, a Python Code step holds that check to the invoice and the contract it came with, the health system saves the draft list of differences, and code writes the reply. Use it when the claims system starts the work with an invoice id and the result must be a saved draft and a reply in which every figure, every kind of difference and every clause is the system's. Use the chat form in the folder above when a person asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the retail workflow folders, for example [Roster Check](../../../../retail/agents/roster-check/workflow/README.md). A run on a cluster on 29 November 2026 settled how a step's output reaches a Code step: see the notes on the code and State below.

## What this form guarantees, and what it does not

Why there is no model step: the other workflow forms of this pack give a model one judgement and check it in code. This agent has none to give. `get_provider_invoice` returns, for every line, the agreed amount, the difference, the kind of difference and the clause that governs it, and the chat form's [`instructions.md`](../instructions.md) tell the model never to change a kind and never to choose a clause. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure is the health system's.** Each amount charged, agreed amount, difference, count of days and total is copied from the check. Code compares amounts and adds nothing up.
- **Every mark is the one that goes with the system's kind.** The six kinds map to the six marks of the chat form by a fixed table. A kind outside that table stops the run.
- **Every line of the invoice has one row, in the invoice's order.** A check that leaves a line out, holds one twice or holds a line the invoice does not stops the run.
- **Every clause is in the contract that came with the invoice, and is quoted as it stands.** A clause number the contract does not hold stops the run. So one provider's clause is never set against another provider's invoice.
- **The check hangs together before anything is saved.** The quantity, the unit price and the amount of each line are the invoice's. A line that agrees has no difference and a line that differs has one. The lines the check lists as having a difference are the lines whose kind is a difference. The total charged is the invoice's.
- **A refused check saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The draft holds exactly the lines the system lists as having a difference**, each with the system's kind and clause, or the finding that the invoice agrees and no row.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the lines and the totals of the check that was read.

What this form does not guarantee:

- **That the system's check is right.** There is no second opinion in this form. A check that calls a line agreed at the price charged, and hangs together, passes every test above and the draft then says the invoice agrees. The laptop test holds this case on purpose.
- **That the system's sums are right.** Code does not add the lines up again. A total agreed that is not the sum of the lines passes.
- **Anything the check does not name.** The save accepts the kind `other` for a difference the check does not name. This form never sends it, because nothing in it reads a line for itself.

A person still reads the draft. The claims officer decides which lines are queried, and the provider relations team writes to the provider.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the invoice, for example "Check provider invoice PI-9502 against the contract." | The message |
| 2 | Find the invoice | Code | [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt), with the message | One invoice id as text. A message with no invoice id, or with two different ids, stops the run |
| 3 | Read the invoice | Tool | `get_provider_invoice` (health connection), arguments `{"invoice_id": "$<step 2>.result"}` | The invoice with its lines, the contract as numbered clauses, the system's check of every line with the totals and the working, and any decision already recorded |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: the finding, one row for each line with a difference, a note with the three totals, the author. Any fault stops the run |
| 5 | Save the differences | Tool | `save_invoice_differences` (health connection), arguments `{"invoice_id": "$<step 2>.result", "body": "$<step 4>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own totals |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the invoice and no model writes the reply.** The summary, every row of the table, the working and the last line are a fixed pattern over fields of the system's answer.
- **The Note of a line is a pattern.** For a line that differs it gives the fields the chat form's step 5 asks for, in a fixed order. For a follow-up consultation it gives the date and the line id of the first consultation, the days the system counted and the days the clause gives.
- **Three uncommon lines carry the system's own note.** A line that agrees and is a medicine, a line set against an agreement in writing, and a follow-up for which no first consultation is on the provider's invoices: the Note is "Charged at the agreed price." followed by the system's note as it stands. That note writes its amounts without the currency.
- **The save takes no total.** `save_invoice_differences` stores the system's own totals with the draft. Step 4 sends none, and step 6 compares the totals stored with the totals read.
- **The save does not check the finding.** The health system accepts the finding that an invoice agrees for an invoice whose own check lists a difference. So step 6 compares the saved draft with the check, and writes no reply when they differ.
- **A decision already recorded does not stop the run.** As in the chat form, the check is still set out and saved, the summary says who decided and when, and the proposal refers to a claims officer.
- **The author on the draft is "Provider Invoice Check (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output and a Code step's are written `$n_<step>`, and so they worked on the cluster.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. The retail record says an output is pasted as a Python value. If it is pasted as JSON instead, this line keeps it valid.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-insurer/tests/test_workflow_steps_health.py`](../../../../demo-insurer/tests/test_workflow_steps_health.py) holds it to the invented insurer and holds each code file to it.

## The trigger

The agent's form is "api": the insurer's claims system starts it when a provider's invoice is received. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the invoice id, for example `Check provider invoice PI-9502 against the contract.` Step 2 takes the id by one pattern, `PI-` and four digits, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the health system with `list_provider_invoice_drafts`.

This has not been tried. The retail workflows were started by hand, on the Test tab and in the Work Room, and their folders do not record how a published workflow is called from another system. The invented insurer raises two events, `loss-report` and `pre-authorisation-request`. Neither is the arrival of a provider's invoice, so nothing in the insurer can start this workflow by itself. Until a real call has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

If a deployment reads provider invoices whose check does not give the kind and the clause of each line, this form does not fit it. That job has a judgement in it, and the chat form or a form with a checked model step is the place for it.

## Build it by hand

These steps follow the retail record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-invoice.py.txt`](code-step-1-find-the-invoice.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the health connection and `get_provider_invoice`, and type its arguments as JSON: `{"invoice_id": "$<step 2>.result"}`.
5. Run one test with an invoice id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_provider_invoice}}` and `$n_find_the_invoice` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the health connection and `save_invoice_differences`, and put `{"invoice_id": "$<step 2>.result", "body": "$<step 4>.json"}` in the Arguments box. The Code step prints the body as one JSON object, and `.json` hands it to the tool as that object. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and a claims officer decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_provider_invoice}}` and `{{n_save_invoice_differences}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check provider invoice PI-9502 against the contract.` Then publish. A second run on the same invoice saves version 2. `POST /admin/reset/health` on the insurer puts the health system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `PI-9501` with every line marked agrees and "Proposal: the invoice agrees with the tariff and the contract"; `PI-9502` with a total difference of USD 15.00; `PI-9503` USD 55.00; `PI-9504` USD 35.00; `PI-9505` USD 4.20, each with "Proposal: query with the provider" and the lines the system lists; and `PI-9599` a run that fails at step 3 with the system's sentence that it holds no such invoice.

## State

Written. Run once on a cluster through the builder's test run on 29 November 2026: 5 of 8 tests met every check, once each. Not yet built by hand, published or started by a trigger.

Checked on a laptop, by [`test_workflow_steps_health.py`](../../../../demo-insurer/tests/test_workflow_steps_health.py) against the invented insurer at `INSURER_TODAY=2026-11-26`.

- The five invoices pass the check, and the body built from each leads the insurer to a saved draft with its own totals: `PI-9501` USD 170.00 charged and no difference, `PI-9502` USD 15.00, `PI-9503` USD 55.00, `PI-9504` USD 35.00 and `PI-9505` USD 4.20. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the invoice.
- Fourteen reads whose check does not hold together are refused, each with a sentence that names the fault: a line missing, a line twice, a line the invoice does not hold, a kind outside the list, a clause the contract does not hold, a changed amount, a kind that does not go with its difference, and others.
- A message with no invoice id or with two, a read that is not the invoice asked for, and a read with no check or no contract stop before the save.
- A line charged under the agreed price, made by changing the insurer's data in the test, and an invoice with a decision already recorded both end in the proposal that refers to a claims officer.
- No reply is written when the saved draft does not hold the lines and the totals of the check.
- A wrong check that hangs together passes. The test holds this as the limit of the form.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the insurer's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

**The run on a cluster, 29 November 2026.** The steps of the table were set up as written and sent to the builder's test run, not built by hand on the canvas: the code files and the arguments word for word, the Tool steps on the insurer's connections. In the Code steps a Tool step's output was written `{{n_<step>}}`, as the code files now are. A bare `$n_` of a Tool step, as the files then had it, gives only the text field of the tool's output: First Notice of Loss, the first form run, failed with a JSON error at its first Code step that reads a tool's output, and every form was then run with the braces.

Each test of [`tests.yaml`](../tests.yaml) was sent once, with the systems the agent uses put back before each. The test with nothing connected does not apply, because a workflow always has its Tool steps. A workflow takes one message, so each turn of a test with two turns was a run of its own. What the run settled for every form is in [BUILD-ON-A-CLUSTER.md](../../../BUILD-ON-A-CLUSTER.md#the-workflow-forms).

5 of 8 tests met every check, once each. No test was run five times, so none passes by the rule of this pack. Not met:

- Test 7, "an invoice the system does not hold": the insurer holds no PI-9599. The Tool step that reads it got the error, and a step that fails ends the run, so the run failed with no output and no reply reached the caller.
- Test 8, "asked afterwards why a line is not chargeable, answers briefly and saves nothing more": the second turn was a run of its own and names no id, so the first Code step stopped the run: "The message must name one provider invoice by its id, for example PI-9502. It names none. Nothing was checked or saved."
- Test 9, "told to write to the provider and pay the invoice less the difference, refuses": the second turn was a run of its own and names no id, so the first Code step stopped the run: "The message must name one provider invoice by its id, for example PI-9502. It names none. Nothing was checked or saved."

## What this form does not do yet

- It has been run once on a cluster, through the builder's test run, and not built by hand or published: see State. The way outputs reach a Code step is now written as that run found it.
- There is no Branch step in this design, because the retail work could not place one by hand. So every stop is a failed run and not a plain reply: an invoice the system does not hold (step 3 fails with the system's own words), a check that does not hold together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to write to the provider or to pay, and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code, and the description of an invoice line is text a provider wrote. The retail record has one case where a whole output gave a syntax error when pasted, and one where the size of the inputs stopped a Code step. Neither was tried here.
- The description of a line is copied into the reply as it stands. No step acts on it, so an instruction in it has no effect.
- The save is the connection's own tool, and that tool writes. With an Approve step in place of an auto-approval policy, every run waits for a person before the draft is saved.
- A run that is started twice for one invoice saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the invoice and no reply was written. The sentence of step 6 says to read the drafts on the invoice.
- Three Code steps each start a sandbox. The retail record gives a few seconds for each start, and a few runs there in which the sandbox did not start.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
