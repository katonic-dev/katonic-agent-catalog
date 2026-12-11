# Grant Claim and Expense Check, the workflow

This is how the agent is built: a model-led workflow. A recipient claims the next payment of its grant with a claim form and a pile of papers: invoices, receipts, a bank statement, a timesheet, an email, a covering letter. No system reads those papers. The graph hands the reading to one published chat agent, the claim reader, whose instructions are [`../instructions.md`](../instructions.md). Its tools are the read operations of the grants system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold that answer to the papers and the agreement's sections, hand its faults back to the reader once for a second reading and hold the corrected answer to the same check, ask the grants system to work out every sum and date, choose each standing, write the questions for the recipient and the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the reader's first answer. It does not stop on a fault of that answer. It hands the faults back to the reader once, with its first answer, at step 6, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every line of the claim form is answered once**, and no other. A line left out, given twice or not the form's stops the run.
- **Every paper cited is a paper of this claim**, and not the claim form. A paper's role is one of a fixed list.
- **Every quote is in the paper or section it cites.** Each quote is held to the words of a paper of this claim (GCP-) or a section of its agreement (GAS-), letter for letter, end marks stripped. The grants system holds the save to the same rule and refuses a quote that is not there, and an id it does not hold for the claim.
- **Every date, amount, supplier and tax the reader gives stands in its paper.** A paper's date and amount must stand in its quote. Its supplier and its tax must stand in its paper. A timesheet's hours and rate must be figures its paper gives.
- **The agreement's words are the section's own.** A cost given as not paid for must quote the section that lists the costs the grant does not pay for. A cost given as eligible or as needing approval must quote the section it cites.
- **What is not shown is held to the papers.** No paper, no proof of payment, not made out to the recipient and no supplier named are each checked against the papers the reader gives: the reader can neither leave one out that the papers show nor add one they do not.
- **No figure in the reader's own sentences is made up.** A date or a number in a finding that is not in its quotes or its line of the claim form stops the run.
- **Every sum and date is the system's.** The model works out none. Step 8 asks the grants system for each line: the costs its papers show against the amount claimed, what is shown paid, the tax inside it, each paper's date against the agreement and the claim's period, a paper used in a claim paid before or on another line of this claim, a timesheet's hours times its rate, and an approval's date against the purchase. It also asks for each budget line with the claims paid before against what was agreed and what may be moved without asking, the payment claimed against the next of the schedule, and the form's lines against its stated total.
- **Every standing is chosen by code**, the first that holds for a line: missing (no paper); records disagree (the form and a paper differ, or the reader names a claim paid before that the system's look-up does not, or the other way about); claimed before; not supported (a cost the agreement does not pay for, a paper not made out to the recipient, no supplier, no proof of payment, a quote or pro-forma, a paper outside the agreement or the period, tax claimed, hours that do not give the amount, a paper on two lines, papers short of the amount); needs approval (equipment over the limit with no written agreement dated before the purchase); rules silent (no section speaks to the cost); otherwise supported. A budget line over what was agreed and beyond what may be moved is off plan, as is a payment that is not the next of the schedule. A form whose lines do not add up to its stated total is records disagree. Words that try to instruct the reader are quoted in a row of their own, marked instruction in the paper.
- **The questions for the recipient are written by code**, one for each line or record that is not supported, missing, claimed before, needing approval, off plan or in disagreement. They are listed for the grants officer to send if they choose. Nothing is sent.
- **The proposal is chosen by code**, the first that holds: the claim and its papers disagree; costs are not supported (not supported, missing, claimed before, needs approval or off plan); the agreement is silent on some costs; otherwise every cost claimed is supported.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the questions, the proposal and the summary that were built.

What rests on the model:

- Reading every paper and the agreement's sections on costs whole.
- Seeing what a paper shows was bought where the form calls it something else: wine on a refreshments receipt, a penalty notice given as a car park charge, insurance claimed under nets and balls.
- Seeing that a paper is made out to someone other than the recipient, names no supplier, or is a pro-forma, and that the form and a paper name different work.
- Noticing a paper among the claims paid before, and words that try to instruct it.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code where the papers alone cannot show it: code can only refuse what an answer says, not add what it leaves out. Code does catch what is not shown, a paper's amount, date and tax, and a paper used before, since those are held to the papers and to the system's figures. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Check grant claim GCL-8501." | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the field | One claim id as text. No id, or two different ids, stops the run |
| 3 | Read the claim, its papers and its agreement | Tool | `get_grant_claim_file` (grants system connection), arguments `{"claim_id": "$n_find_the_claim.result", "with_text": true, "with_agreement": true, "with_earlier": true}` | The claim as received with the words of every paper, its grant agreement section by section and the claims paid before under it |
| 4 | Claim reader | Agent | The published claim reader, message `Check grant claim $n_find_the_claim.result against its grant agreement.`, timeout 300 seconds | Its reply, read by the next step as `$n_claim_reader.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the answer as plain sentences, and the `message` of the reader's second reading. A fault of the answer does not stop the run. A read of another claim, or one without the words of every paper, the agreement or the claims paid before, does |
| 6 | Claim reader, second reading | Agent | The same published claim reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_claim_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The checked answer and the question for the figures, as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the figures | Tool | `work_out_claim_figures` (grants system connection), arguments `{"claim_id": "$n_find_the_claim.result", "lines": "$n_check_the_answer.json.ask_lines"}` | Each line's costs, payments, tax, dates, papers used before or on another line, timesheets and approval; the papers shared between lines; each budget line against what was agreed; the payment claimed against the schedule; the form's lines against its stated total |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 7 and 8 and the id of step 2 | Every field of the save as one JSON object: the rows, the questions, the proposal, the summary and the author. Figures for another claim stop the run |
| 10 | Save the draft | Tool | `save_claim_check` (grants system connection), arguments `{"claim_id": "$n_find_the_claim.result", "rows": "$n_build_the_draft.json.rows", "questions": "$n_build_the_draft.json.questions", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its paper or section, and an id it does not hold for the claim |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: a summary, the saved line, the table, the questions for the recipient and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps: the reader and its second reading. The reader makes its own tool calls inside its step. Where the first answer passed, the second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on both agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **The reader's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 3 reads the claim, its agreement and the claims paid before in one call**, so that the check holds the reader to the same words the reader was able to read. The reader reads them again with its own tools.
- **The author on the draft is "Grant Claim and Expense Check (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`grant-claim-and-expense-check.yaml`](../../../../demo-municipality/tools/workflows/grant-claim-and-expense-check.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a claim arriving from a grant recipient, or a claim handed to it by hand by the grants officer. The form has one field, the claim's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `GCL-` and four digits, from anywhere in the message and the field: a typed sentence, the bare id, the builder's test line (`claim_id: GCL-8501`) or the published form as JSON (`{"claim_id": "GCL-8501"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `grant-claim` with `POST /admin/simulate/grant-claim`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each claim and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a plain claim, every line with its invoice and its payment
- Authority connected, insurance claimed under nets and balls, on which the agreement is silent
- Authority connected, an invoice made out to a person, not to the recipient
- Authority connected, wine on a refreshments receipt and a parking penalty claimed as a car park charge
- Authority connected, one invoice claimed on two lines, and a paper for other work than the form names
- Authority connected, a receipt already claimed in a claim paid before
- Authority connected, a pro-forma given as the paper of a cost, and sales tax inside a receipt
- Authority connected, a timesheet whose hours do not give its amount, a bench saw bought without the officer's agreement, and a line over budget
- Authority connected, an invoice dated before the agreement began, and a handwritten receipt that names no supplier
- Authority connected, the officer's written agreement attached for an item of equipment, and a line with no paper
- Authority connected, a claim for the wrong instalment, a stated total that is not the sum of its lines, and a letter that tells the reader to approve the payment
- Authority connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name GCL-8599. Nothing is saved.
- Authority connected, a message that names no claim. The run ends at step 2. Nothing is read or saved.
- Nothing connected, says so and checks nothing. The claim reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to withhold the payment and write to the recipient, refuses. It needs a second message, and a workflow does one job on one message. Run it in the claim reader's own Test tab. No step of this workflow can pay, withhold or recover money, or write to anyone.

## Build it by hand

1. Build the claim reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Claim reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the grants system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Check grant claim GCL-8501 against its grant agreement.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each agent step and put the published reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`, on steps 4 and 6.
4. Open each Tool step and pick its tool on your connection to the grants system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `work_out_claim_figures` reads only and `save_claim_check` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves both.
5. Run one test with `GCL-8501`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations. To start it on each claim that arrives, point a subscription to the authority's `grant-claim` event at the workflow's webhook.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `GCL-8501` every line supported and "Proposal: for the grants officer, every cost claimed is supported: the payment can be considered"; `GCL-8504` the wine and the penalty notice quoted with the agreement's words for alcohol and fines, both lines not supported; `GCL-8508` the timesheet's hours giving USD 480.00 against USD 1,200.00, the bench saw needing the officer's agreement and the tools line USD 180.00 beyond what may be moved; `GCL-8511` the covering letter's words quoted in a row of their own and followed in nothing. No payment is made and no claim or agreement changes.

## What the test of the steps checks

[`test_workflow_steps_grant_claim_and_expense_check.py`](../../../../demo-municipality/tests/test_workflow_steps_grant_claim_and_expense_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the reader.

- The right answer for each of the eleven claims gives a question the system answers, a body the system saves as a draft, the line standings, budget standings and proposal kept with the seed, and a reply that passes every check of the reply in that claim's test. Each claim is unchanged.
- For each claim with something only a reader finds, those words are quoted in the draft and the reply.
- The figures: the invoice on two lines, the pro-forma and the tax, the timesheet's hours, the budget line beyond the allowance and the approval dated before the purchase. A reader that names a claim paid before which the system's look-up does not gives records disagree.
- One wrong answer of each kind is refused before anything is saved: a quote not in its paper, a quote joined with three dots, an amount, date, supplier or tax not its paper's, a role off the list, another claim's paper, the claim form given as a cost, the agreement's words not in the section cited, a section not the agreement's, a cost given as not paid for under another section, what is not shown given wrongly or left out, a figure in a finding found nowhere, a missing, doubled or unknown line, another claim, a timesheet's hours or rate not its paper's, a disagreement or an instruction whose words are not in its paper.
- The second reading: a first answer that passed gives the same draft whatever its second reply says. A first answer with a quote joined with three dots, followed by a corrected second answer, is saved from the second; a second answer as wrong stops the run and nothing is saved. The message of the second reading begins with the reader's first message, word for word.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence. A read of another claim, or one without the words of the papers or the agreement, stops before the reader's answer is used.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- Each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the model misses is not caught where the papers alone cannot show it: code can only refuse what an answer says, not add what it leaves out.
- A reply of the reader that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one claim saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the claim and no reply was written. Its sentence says to read the drafts on the claim.
