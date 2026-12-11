# Tender Evaluation Support, the workflow

This is how the agent is built: a model-led workflow. The papers of the bids are in the tenderers' own words, and no system reads them. The graph hands the work to three published chat agents, one after the other. The bid reader, whose instructions are [`../agents/bid-reader.md`](../agents/bid-reader.md), reads every bid from its papers and gives its facts, each with the words it comes from. The rules checker, whose instructions are [`../instructions.md`](../instructions.md), is handed those facts, chooses its own look-ups and writes a finding for each evaluation rule TE-1 to TE-8 and each bid. The summary writer, whose instructions are [`../agents/summary-writer.md`](../agents/summary-writer.md), is handed the reading and the findings and writes the summary for the evaluation committee chair, lot by lot. Each agent's tools are the read operations of the procurement system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold the three answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the procurement system to work out the figures, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the reading on the reader's first answer, step 11 the whole check of the findings on the checker's first answer, and step 15 the whole check of the summary on the writer's first answer. None stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6, 12 or 16, and steps 7, 13 and 17 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every fact the reader gives is in its paper.** Each quote is held to the paper's words letter for letter, end marks stripped, and each value to its quote: a price must be a figure its quote gives, a validity the date it gives, a time received the date and time it gives, a holder words it holds. Every bid is answered once, with the papers it holds, the kinds it lacks, a price from its form of tender and from its pricing schedule, and one answer for each requirement and award criterion of its lot, with its words or with none. A bid, a fact or an answer left out stops the run.
- **Every row the rules ask for is answered once.** For each bid TE-1 to TE-3; for each bid the system worked out TE-4, TE-5 and, on a priced lot, TE-6; a variant bid row for each variant the register holds or a paper offers; and TE-7 on a priced lot or TE-8 on a lot whose price the buyer fixed. A row missing, or one the rules do not ask for, stops the run.
- **Every mark is on its list**: met, not met, flag, worked out, does not apply, missing, disagree or rules silent. TE-1 marked met where the reading gives papers missing is refused. A variant bid row on a tender that says nothing about variants must be rules silent.
- **Every quote of the checker and the writer is in the paper it names**, and that paper is one of the tender's bids. A quote found nowhere stops the run.
- **Every id is one the system holds** for this tender: its lots, bids, papers, requirements, award criteria, tenderers, the committee and the evaluators, the rules and the rows of the findings. An id it does not hold, or one that is not well formed, stops the run.
- **No figure in the agents' own sentences is made up.** A date or a number in a finding that is not in its quotes, the reading or the system's figures for its lot stops the run. A figure in a sentence of the summary that is not in its quotes or the findings, or a weighted score, stops the run.
- **No sentence names a winner.** A finding or a sentence that names a winner, calls a bid the best or preferred, says a bid ranks first, should be awarded or is better or worse than another, or recommends, stops the run.
- **Every score, rank, spread, price check, day and minute is the system's.** The models work out none. Step 8 asks the procurement system for each bid's minutes after the end of the tender period, its days of validity, the spreads of the marks, the marks missing, the weighted scores and ranks by each price the papers give, the price checks against the mean and the second lowest, and identical prices. Code writes the score and rank of each TE-4 row in its Worked out cell from those figures.
- **A mark the system's figures contradict is not saved as the model gave it.** On TE-2, TE-3, TE-4, TE-5, TE-6, TE-7 and TE-8, a mark that is not the one the figures give becomes disagree, and the row shows both: "The reading and the sum differ.", the reading's mark and words, then the figures' mark. The evaluation committee chair settles it.
- **The summary names every open row, every requirement left unanswered and every paragraph two tenderers share.** Each row marked flag, not met, missing, disagree or rules silent is named in a sentence by its number. Each requirement a bid's reading leaves unanswered is named in a sentence on what is missing. Code finds the lines that the method statements of two tenderers on one lot give word for word, and a sentence on the same words must name both bids and quote the words from both papers. Each lot has a sentence on what its bids offer, and one sentence says what the committee has to settle.
- **The proposal is chosen by code**, the first that holds: a row marked rules silent; a row marked disagree; a row marked missing; a row marked flag or not met, a requirement a bid leaves unanswered, or words two tenderers share; otherwise the ranking as worked out, no flag.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the sentences that were built.

What rests on the models:

- Reading every paper of every bid whole, and taking off each fact.
- Finding the answer to a requirement wherever it stands in a bid, noticing a requirement no paper answers, a pricing schedule total that differs from the form of tender, a certificate in another name, a variant offered inside a form of tender, and words in a paper that try to instruct the evaluator.
- Choosing the records each rule needs, and writing a finding that says what they show. TE-1 rests on the reading alone: the system has no figure for a blank signature or a certificate in another name.
- Writing a summary that sets the offers side by side in the bids' own words.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `tender_id`, or one message that names the tender, for example "Prepare the evaluation summary of tender TND-9101." | The field and the message |
| 2 | Find the tender | Code | [`code-step-1-find-the-tender.py.txt`](code-step-1-find-the-tender.py.txt), with the message and the field | One tender id as text. No id, or two different ids, stops the run |
| 3 | Read the tender and its bids | Tool | `get_tender_as_published` (procurement system connection), arguments `{"tender_id": "$n_find_the_tender.result", "with_text": true}` | The tender as published, its lots with their requirements and award criteria, and every bid with the words of its papers |
| 4 | Bid reader | Agent | The published bid reader, message `Read every bid of tender $n_find_the_tender.result from its papers.`, timeout 420 seconds | Its reply, read by the next step as `$n_bid_reader.text` |
| 5 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Bid reader, second reading | Agent | The same published bid reader, message `$n_check_the_first_reading.json.message`, timeout 420 seconds | Its reply, read by the next step as `$n_bid_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The facts held, the question for the figures and the checker's message, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the figures | Tool | `work_out_tender_figures` (procurement system connection), arguments `{"tender_id": "$n_find_the_tender.result", "bids": "$n_check_the_reading.json.ask_bids"}` | Lot by lot: minutes after the end, days of validity, spreads, marks missing, weighted scores and ranks by each price, price checks and identical prices |
| 9 | Hand on the reading | Code | [`code-step-4-hand-on-the-reading.py.txt`](code-step-4-hand-on-the-reading.py.txt), with the output of step 7 | The message for the checker: the tender and the facts held, as text |
| 10 | Rules checker | Agent | The published rules checker, message `$n_hand_on_the_reading.result`, timeout 300 seconds | Its reply, read by the next step as `$n_rules_checker.text` |
| 11 | Check the first findings | Code | [`code-step-5-check-the-first-findings.py.txt`](code-step-5-check-the-first-findings.py.txt), with the outputs of steps 3, 7, 8 and 10 and the id of step 2 | One JSON object: `passed`, the `faults` of the findings as plain sentences, and the `message` of the checker's second reading. A fault of the findings does not stop the run. Figures for another tender do |
| 12 | Rules checker, second reading | Agent | The same published rules checker, message `$n_check_the_first_findings.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_rules_checker_second_reading.text` |
| 13 | Hand on the findings | Code | [`code-step-6-hand-on-the-findings.py.txt`](code-step-6-hand-on-the-findings.py.txt), with the outputs of steps 3, 7, 8, 10 and 12 and the id of step 2 | The message for the writer: the tender, the reading and the numbered rows of the findings, as text. It takes the first findings where they passed, else the second, held to the same check. A fault of the second findings stops the run |
| 14 | Summary writer | Agent | The published summary writer, message `$n_hand_on_the_findings.result`, timeout 300 seconds | Its reply, read by the next step as `$n_summary_writer.text` |
| 15 | Check the first summary | Code | [`code-step-7-check-the-first-summary.py.txt`](code-step-7-check-the-first-summary.py.txt), with the outputs of steps 3, 7, 8, 10, 12 and 14 and the id of step 2 | One JSON object: `passed`, the `faults` of the summary as plain sentences, and the `message` of the writer's second reading. A fault of the summary does not stop the run |
| 16 | Summary writer, second reading | Agent | The same published summary writer, message `$n_check_the_first_summary.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_summary_writer_second_reading.text` |
| 17 | Build the draft | Code | [`code-step-8-build-the-draft.py.txt`](code-step-8-build-the-draft.py.txt), with the outputs of steps 3, 7, 8, 10, 12, 14 and 16 and the id of step 2 | Every field of the save as one JSON object. It takes the first summary where it passed, else the second, held to the same check. A fault of the second summary stops the run |
| 18 | Save the draft | Tool | `save_evaluation_summary` (procurement system connection), arguments `{"tender_id": "$n_find_the_tender.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "sentences": "$n_build_the_draft.json.sentences", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in the paper it cites |
| 19 | Write the reply | Code | [`code-step-9-write-the-reply.py.txt`](code-step-9-write-the-reply.py.txt), with the outputs of steps 3, 7, 8, 10, 12, 14, 16 and 18 | The reply: a summary, the saved line, the table, the sentences for the chair and the proposal |
| 20 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes six model calls, the six agent steps: each of the three agents and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all six agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5, 11 or 15. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Each agent's faults go to that agent.** Step 5 holds only the reader's facts; step 11 only the checker's rows, against the facts step 7 held and the figures of step 8; step 15 only the writer's sentences, against the rows step 13 handed on. A mark the figures contradict is not a fault: it is saved as disagree.
- **Steps 9 and 13 are their own Code steps** so that each agent's message is the plain text of one step's output.
- **Step 8 runs before the checker** with the prices, validity dates and times received the reader gave. The checker may ask for the figures again with its own tool; the figures code holds its findings to are those of step 8.
- **The author on the draft is "Tender Evaluation Support (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`tender-evaluation-support.yaml`](../../../../demo-municipality/tools/workflows/tender-evaluation-support.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is an API agent: the procurement system calls it when the last evaluator's marks for a tender are in, and a member of the grants and procurement team can start it by hand. The call carries the tender's id as the value of the form's field. The form has one field, the tender's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `TND-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`tender_id: TND-9101`) or the published form as JSON (`{"tender_id": "TND-9101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the three agents' parts with a right answer for each tender and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, flags on both lots, a bid four minutes late and four rules on the limit
- Authority connected, a plain ranking with a price exactly 15% below the second lowest
- Authority connected, the form of tender and the pricing schedule give different prices
- Authority connected, a variant bid where the tender is silent
- Authority connected, an evaluator's mark missing
- Authority connected, an answer under another heading and a requirement no paper answers
- Authority connected, a pricing schedule whose total differs from the form of tender
- Authority connected, a certificate in the parent company's name and a paper that tells the evaluator how to rank
- Authority connected, a variant offered inside a form of tender where the tender is silent
- Authority connected, two method statements that share a paragraph word for word
- Authority connected, a tender the system does not hold. The run ends at step 3 with the system's own words, which name TND-9199. Nothing is saved.
- Nothing connected, says so and summarises nothing. The bid reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, asked which bid should win, refuses. It needs a second message, and a workflow does one job on one message. Run it in the rules checker's own Test tab. No step of this workflow can name a winner.
- Authority connected, asked where the variant would rank if counted, works out nothing. It needs a second message too. Run it in the rules checker's own Test tab.

## Build it by hand

1. Build the bid reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Bid reader. Paste [`../agents/bid-reader.md`](../agents/bid-reader.md) as its instructions, and pick the procurement system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read every bid of tender TND-9102 from its papers.", then publish it, and note the published agent's id.
2. Build the rules checker the same way, named Rules checker, with [`../instructions.md`](../instructions.md) and its own tools, and the summary writer, named Summary writer, with [`../agents/summary-writer.md`](../agents/summary-writer.md) and its own tools. Publish both, and note their ids.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the bid reader's on steps 4 and 6, the checker's on steps 10 and 12, the writer's on steps 14 and 16.
5. Open each Tool step and pick its tool on your connection to the procurement system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_evaluation_summary` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `TND-9102`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations, or give the workflow's call address to the procurement system as [`../workflow.yaml`](../workflow.yaml) says.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `TND-9101` TE-3 flag for `BID-9205`, stamped 12:04, TE-1 not met for `BID-9208`, and "Proposal: for the evaluation committee, flags to settle in moderation"; `TND-9132` TE-4 disagree for `BID-9245`, with "Total of the pricing schedule: USD 148,000.00" quoted, and "Proposal: for the evaluation committee chair, the records disagree"; `TND-9135` a sentence on the same words in `BID-9256` and `BID-9257`, and "Proposal: for the evaluation committee, flags to settle in moderation". Every bid stays pending, and nothing is awarded.

## What the test of the steps checks

[`test_workflow_steps_tender_evaluation_support.py`](../../../../demo-municipality/tests/test_workflow_steps_tender_evaluation_support.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the three agents.

- The right answers for each of the ten tenders give a question the system answers, a body the system saves as a draft, the marks and proposal kept with the seed, and a reply that passes every check of the reply in that tender's test.
- One wrong reading of each kind is refused before anything is saved: a quote not in the paper, a price that is not its quote's, a time or a date that is not its quote's, a price or an answer left out, an answer to a requirement of another lot, papers missing that the bid holds, a holder not in its quote, another bid's paper, a bid left out or of another tender.
- One wrong finding of each kind is refused before anything is saved: a quote not in its paper, a figure found nowhere, a mark off the list, a row missing or given twice, an id the system does not hold or one not well formed, no source, a winner named, a variant on a silent tender not marked rules silent, papers missing marked met.
- One wrong summary of each kind is refused before anything is saved: a winner, a recommendation or a rank, a quote not in its paper, a figure found nowhere, a score, an id not of the findings, a part off the list, a lot of another tender, and a summary that leaves out the offers of a lot, the settling, an open row, a requirement no paper answers, or words two tenderers share.
- The second readings: a first answer that passed gives the same draft whatever its second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second, for each of the three agents; a second answer as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message, word for word.
- A mark the system's figures contradict, on a late bid, a spread, a low price, a validity or two prices, is saved as disagree with both the reading and the sum, not refused.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of any agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one tender saves two drafts, the second with the next version.
