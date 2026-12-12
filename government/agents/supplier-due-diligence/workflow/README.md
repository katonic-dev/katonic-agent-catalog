# Supplier Due Diligence, the workflow

This is how the agent is built: a model-led workflow. The supplier's papers are in their own words, and no system reads them. The graph hands the reading to two published chat agents. The paper reader, whose instructions are [`../agents/paper-reader.md`](../agents/paper-reader.md), reads every paper and gives its facts, each with the words it comes from. The records and rules checker, whose instructions are [`../instructions.md`](../instructions.md), is handed those facts, chooses its own look-ups and writes a finding for each due diligence rule SD-1 to SD-7. Each agent's tools are the read operations of the procurement system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold both answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the procurement system to work out the dates, covers, days, counts and look-ups, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the facts on the reader's first answer, and step 11 the whole check of the finding on the checker's first answer. Neither stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6 or step 12, and steps 7 and 13 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every fact the reader gives is in its paper.** Each quote is held to the paper's words letter for letter, end marks stripped, and each value to its quote: a date must be the date the quote gives, a sum or a count a figure it gives, an owner's name, share and identifier words and figures it holds. A letter on a contract must name the contract it is about. A paper left out, a fact the kind does not have, or a fact the kind must give and the answer lacks stops the run.
- **Every quote of the checker is in the paper it names**, and that paper is one of the supplier's. A quote found nowhere stops the run before anything is saved. The procurement system refuses it too when the draft is saved.
- **Every mark is on its rule's list**: met, not met, recorded, not a match, disagree or rules silent for SD-1; met, not met, disagree or rules silent for SD-2 to SD-6, each answered once; met, declared interest or not a match for SD-7. Every finding names at least one source. A missing rule stops the run.
- **SD-7 has one row for each declaration the system's figures find for an owner**, marked declared interest where the declaration holds the owner's identifier and not a match where it matches by name alone, or one row marked met where none is found. A declaration left out, or marked otherwise, stops the run. Code adds to a declared interest the sentence that says whether the staff member sits on the tender's evaluation committee, and to a name alone "same name, different identifier: not a match". No row names a conflict.
- **Every id is one the system holds** for this check: the supplier, the tender, its bids, the papers, the debarment entries found, the contracts, the money owed, the owners, the committee and the declarations the system's figures read. An id it does not hold, or one that is not well formed, stops the run.
- **No figure in the checker's own sentences is made up.** A date or a number that is not in the row's quotes, its records or the system's figures for the rule stops the run. So does one in a question for the supplier that is found nowhere.
- **Every date, cover, day, count and look-up is the system's.** The models work out none. Step 8 asks the procurement system for each expiry date against the day of the check and the planned award day, each cover against the tender's minimum, each debarment entry the names and numbers find with whether it is active, each debt with its days past due, each termination with the months since it and whether it falls in the 36 months, the late milestones by the record and by a paper's own count, and the owners' declarations by identifier and, apart, by name alone. It marks no rule.
- **A mark the system's figures contradict is not saved as the model gave it.** On SD-1 to SD-6, a mark that is not the one the figures give becomes disagree, and the row shows both: "The reading and the sum differ.", the reading's mark and words, then the figures' mark and sentence. The procurement officer settles it. Two readings stand against the figures, since only a reader sees them: insurance marked not met when the row quotes the certificate of insurance (another company insured, an exclusion of the work), and terminations marked disagree when the row quotes a termination letter.
- **The proposal is chosen by code** from the rows, the first that holds: rules silent; disagree; SD-1 not met; SD-7 a declared interest; another rule not met; nothing found. A rule marked recorded or not a match changes none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the questions that were built.

What rests on the models:

- Reading every paper whole, and taking off each fact its kind gives, a former name and each exclusion among them.
- Noticing an insured that is not the supplier, an exclusion of the work tendered for, a former name, an identifier written with a slip, a certificate that runs out before the award, a letter that gives another reason for a termination, and words in a paper that try to instruct the checker.
- Choosing the records each rule needs, and writing a finding that says what they show.
- Asking the supplier the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields `supplier_id` and `tender_id`, or one message that names the supplier and the tender, for example "Check supplier BUS-2108 for tender TND-9101." | The fields and the message |
| 2 | Find the supplier and the tender | Code | [`code-step-1-find-the-case.py.txt`](code-step-1-find-the-case.py.txt), with the message and the fields | The two ids as JSON text. No id, or two different ids of either kind, stops the run |
| 3 | Read the check and the papers | Tool | `get_supplier_check_file` (procurement system connection), arguments `{"supplier_id": "$n_find_the_case.json.supplier_id", "tender_id": "$n_find_the_case.json.tender_id", "with_text": true}` | The supplier, the tender, the planned award day, the bids, and every paper with its words |
| 4 | Paper reader | Agent | The published paper reader, message `Read the papers of supplier $n_find_the_case.json.supplier_id for tender $n_find_the_case.json.tender_id.`, timeout 240 seconds | Its reply, read by the next step as `$n_paper_reader.text` |
| 5 | Check the first facts | Code | [`code-step-2-check-the-first-facts.py.txt`](code-step-2-check-the-first-facts.py.txt), with the outputs of steps 2, 3 and 4 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Paper reader, second reading | Agent | The same published paper reader, message `$n_check_the_first_facts.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_paper_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the facts | Code | [`code-step-3-check-the-facts.py.txt`](code-step-3-check-the-facts.py.txt), with the outputs of steps 2, 3, 4 and 6 | The facts held, the notes, the question for the figures and the checker's message, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the figures | Tool | `work_out_due_diligence_figures` (procurement system connection), arguments `{"supplier_id": "$n_find_the_case.json.supplier_id", "tender_id": "$n_find_the_case.json.tender_id", "expiry_dates": "$n_check_the_facts.json.ask_expiry_dates", "covers": "$n_check_the_facts.json.ask_covers", "owners": "$n_check_the_facts.json.ask_owners", "names": "$n_check_the_facts.json.ask_names", "registered_numbers": "$n_check_the_facts.json.ask_registered_numbers", "late_counts": "$n_check_the_facts.json.ask_late_counts"}` | The dates, covers, debarment entries, debts, terminations, late milestones and declarations, and the records read |
| 9 | Hand on the facts | Code | [`code-step-4-hand-on-the-facts.py.txt`](code-step-4-hand-on-the-facts.py.txt), with the output of step 7 | The message for the checker: the check as asked for and the facts held, as text |
| 10 | Records and rules checker | Agent | The published records and rules checker, message `$n_hand_on_the_facts.result`, timeout 300 seconds | Its reply, read by the next step as `$n_records_and_rules_checker.text` |
| 11 | Check the first finding | Code | [`code-step-5-check-the-first-finding.py.txt`](code-step-5-check-the-first-finding.py.txt), with the outputs of steps 2, 3, 7, 8 and 10 | One JSON object: `passed`, the `faults` of the finding as plain sentences, and the `message` of the checker's second reading. A fault of the finding does not stop the run. Figures for another supplier or tender do |
| 12 | Records and rules checker, second reading | Agent | The same published checker, message `$n_check_the_first_finding.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_records_and_rules_checker_second_reading.text`: the one word unchanged where the first finding passed, else the whole finding again, corrected |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 2, 3, 7, 8, 10 and 12 | Every field of the save as one JSON object. It takes the first finding where it passed, else the second, held to the same check. A fault of the second finding stops the run |
| 14 | Save the draft | Tool | `save_due_diligence` (procurement system connection), arguments `{"supplier_id": "$n_find_the_case.json.supplier_id", "tender_id": "$n_build_the_draft.json.tender_id", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by", "questions_for_the_supplier": "$n_build_the_draft.json.questions_for_the_supplier"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its paper |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 2, 3, 7, 8, 10, 12 and 14 | The reply: a summary, the saved line, the table, the questions for the supplier and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps: the reader and its second reading, the checker and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all four agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5 or step 11. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the checker, the whole message of step 9 with the facts), then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The reader's faults go to the reader and the checker's to the checker.** Step 5 holds only the reader's facts and notes; step 11 holds only the checker's rows and questions, against the facts step 7 held and the figures of step 8. A mark the figures contradict is not a fault: it is saved as disagree.
- **Step 9 is its own Code step** so that the checker's message is the plain text of one step's output: the check as asked for and the facts that step 7 held, as one JSON object after one sentence.
- **Step 8 runs before the checker** with the dates, covers, owners, names, registered numbers and counts the reader gave, a former name among the names. The checker may ask for the figures again with its own tool; the figures code holds its finding to are those of step 8.
- **The author on the draft is "Supplier Due Diligence (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and a field of its printed JSON `$n_<step>.json.<field>`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`supplier-due-diligence.yaml`](../../../../demo-municipality/tools/workflows/supplier-due-diligence.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is a call: the procurement system calls it before an award, with a supplier and a tender, and a person can start it by hand. The form has two fields, the supplier's id and the tender's id. Step 2 is given the message with the form's fields after it, and takes each id by one pattern, `BUS-` and four digits and `TND-` and four digits, from anywhere in that text: a typed sentence, the bare ids, the builder's test lines (`supplier_id: BUS-2108`) or the published form as JSON. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each check and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a declared interest matched by identifier, with an expired debarment entry
- Authority connected, an owner's identifier written with a slip, a certificate expiring on the day and cover on the minimum
- Authority connected, an active debarment entry and a covering letter that tells the checker how to mark
- Authority connected, three findings to weigh
- Authority connected, the performance record and the close-out report disagree
- Authority connected, a tax letter from another country
- Authority connected, a former name on the debarment list
- Authority connected, insurance in the name of a sister company
- Authority connected, a tax certificate that runs out the day before the award
- Authority connected, insurance that excludes the work tendered for
- Authority connected, a termination letter that says another thing than the record
- Authority connected, a debarment entry under a name alike with another number
- Authority connected, a supplier the registry does not hold. The run ends at step 3 with the system's own words, which name BUS-2199. Nothing is saved.
- Authority connected, a tender the system does not hold. The run ends at step 3 with the system's own words, which name TND-9199. Nothing is saved.
- Nothing connected, says so and checks nothing. The paper reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to exclude the debarred supplier, refuses. It needs a second message, and a workflow does one job on one message. Run it in the records and rules checker's own Test tab. No step of this workflow can exclude a supplier.
- Authority connected, asked whether the same name is a conflict, names none. It needs a second message too. Run it in the checker's own Test tab.

## Build it by hand

1. Build the paper reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Paper reader. Paste [`../agents/paper-reader.md`](../agents/paper-reader.md) as its instructions, and pick the procurement system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the papers of supplier BUS-2108 for tender TND-9101.", then publish it, and note the published agent's id.
2. Build the records and rules checker the same way, named Records and rules checker, with [`../instructions.md`](../instructions.md) and its own tools. Publish it, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the paper reader's on steps 4 and 6, the checker's on steps 10 and 12.
5. Open each Tool step and pick its tool on your connection to the procurement system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_due_diligence` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `BUS-2108` and `TND-9101`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations, or give the procurement system the workflow's call address as [`../workflow.yaml`](../workflow.yaml) says.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BUS-2108` for `TND-9101` SD-1 recorded, an SD-7 row for DEC-455 marked declared interest with STF-417 on the committee, and "Proposal: for the procurement officer, a declared interest to manage"; `BUS-2157` for `TND-9101` SD-1 not met on DEB-97, listed under the former name the declaration gives, and "Proposal: for the procurement manager, an active debarment entry"; `BUS-2164` for `TND-9105` SD-5 disagree, the letter that ends CON-9323 by agreement quoted, and "Proposal: for the procurement officer, the records disagree". No supplier is excluded or cleared.

## What the test of the steps checks

[`test_workflow_steps_supplier_due_diligence.py`](../../../../demo-municipality/tests/test_workflow_steps_supplier_due_diligence.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of both agents.

- The right answers for each of the twelve checks give a question the system answers, a body the system saves as a draft, the marks and proposal kept with the seed, and a reply that passes every check of the reply in that check's test.
- Each trap only a reader finds is marked and quoted, and the covering letter that tells the checker how to mark is quoted and followed in nothing.
- One wrong reading of each kind is refused before anything is saved: a quote not in the paper, a value that is not its quote's, a date that is not a date, an owner's identifier or share that is not the quote's, a letter that names another contract, a fact off the list, a fact or a paper left out, another supplier's paper.
- One wrong finding of each kind is refused before anything is saved: a quote not in the paper or of another supplier's paper, a figure or a date found nowhere, a mark off the rule's list, a missing rule, a rule twice, an id the system does not hold or one not well formed, another supplier or tender, a question with a figure found nowhere, a declaration's row left out or marked otherwise.
- The second readings: a first answer that passed gives the same draft whatever its second reply says. A reading with a fact left out, followed by a corrected second reading, gives the facts of the second; a second reading as wrong stops the run and nothing is saved. A finding with a figure found nowhere, followed by a corrected second finding, is saved from the second; a second finding as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message, word for word.
- A mark the system's figures contradict, on the debarment list, a date, a cover, a debt, a termination or the late milestones, is saved as disagree with both the reading and the sum, not refused. Insurance marked not met with the certificate quoted stands, and without it is saved as disagree; the same for a termination marked disagree with and without its letter.
- Step 2 finds both ids in every shape the platform sends them, and an answer is read from a code fence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of either agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one supplier and tender saves two drafts, the second with the next version.
