# Budget Bid Review, the workflow

This is how the agent is built: a model-led workflow. A service does not bid in rows: it writes a business case in its own words, gives a cost table by year with its own totals, and attaches a supplier's quote, a usage report or an outturn note. No system reads that. The graph hands the reading to one published chat agent, the bid reader, whose instructions are [`../instructions.md`](../instructions.md). Its tools are the read operations of the finance system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold that answer to the bid's parts, the guidance's sections and the service's earlier bids, hand its faults back to the reader once for a second reading and hold the corrected answer to the same check, take the finance system's measure of each line and bid rule, ask the finance system to work out every sum, choose each mark and the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 6 runs the whole check on the reader's first answer. It does not stop on a fault of that answer. It hands the faults back to the reader once, with its first answer, at step 7, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every quote is in the part, section or earlier bid it cites.** Each quote is held to the words of a part of this bid (BBP-), a section of the guidance (BGS-) or an earlier bid of the same service (BBE-), letter for letter, end marks stripped. A line and the totals must cite the cost table, a figure the business case, a cost left out an attachment. The finance system holds the save to the same rule and refuses a quote that is not there.
- **Every item of the guidance's list (C1 to C6) and every cost line of the bid is answered once**, and no other. An item or a line left out, given twice or not the guidance's or the bid's stops the run. The totals of the cost table must be given.
- **Every amount and year the reader gives stands in its quote**: a line's three amounts and the totals in the cost table's words, a figure in its sentence, a saving's amount and year in its words, a cost left out in the attachment's words. A saving said to count again must name a saving before it. A refused bid repeated must be an earlier bid of the same service that the panel refused.
- **No figure in the reader's own sentences is made up.** A number in a finding that is not in its quotes, or the item's line of the guidance, stops the run.
- **Every line and bid rule is the system's measure.** Step 4 reads the bid with every line measured by BB-2 or BB-3 and the rules BB-1, BB-4, BB-5 and BB-6. Their rows, standings and the evidence still needed are taken as the system gives them.
- **Every sum is the system's.** The model works out none. Step 9 asks the finance system to add up the lines against the stated totals, set each figure of the business case and each cost left out against the table, split recurring from one-off spend, set year 1 against the service's budget and the budget against the outturn, work out the payback of the savings as claimed and counted once, and set the recurring spend and the payback against the guidance's limits.
- **Every mark is chosen by code.** An item given is present, given in part incomplete, not given missing. A claim the evidence shows is evidenced, one with no evidence is no evidence, and one the evidence does not show is records disagree. A figure the table holds is in the table, one it does not is records disagree. A saving the reader says is the same money as an earlier one is counted twice. The payback and the recurring spend are met, not met or does not apply by the system's figures. A cost left out of the table, parts that disagree and a refused bid repeated each have a row of their own. Words that try to instruct the reader are quoted in a row of their own, marked instruction in the bid.
- **The proposal is chosen by code**, the first that holds: the papers cannot settle a figure; a bid rule is not met; the parts of the bid disagree; the bid lacks what the guidance requires (missing, incomplete, counted twice, repeats a refused bid); back to the department for evidence; otherwise the bid is complete.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the requests, the proposal and the summary that were built.

What rests on the model:

- Reading every part of the bid, the guidance and the earlier bids whole.
- Seeing that an item is given without what the guidance requires of it, such as a benefit with no measure or time, or options that leave out doing nothing.
- Seeing that two savings are the same money said in other words, that a cost in an attachment is missing from the table, that a usage report does not show the claim it is offered for, and that a bid makes the case of a refused bid again.
- Noticing words that try to instruct it.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times. The only row where the reading and a sum differ is a cost the reader says the table leaves out that the system finds in the table: the row says so and keeps the mark records disagree.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `bid_id`, or one message that names the budget bid, for example "Review budget bid BBD-4501." | The field and the message |
| 2 | Find the bid | Code | [`code-step-1-find-the-bid.py.txt`](code-step-1-find-the-bid.py.txt), with the message and the field | One budget bid id as text. No id, or two different ids, stops the run |
| 3 | Read the bid as written and the guidance | Tool | `get_budget_bid_file` (finance system connection), arguments `{"bid_id": "$n_find_the_bid.result", "with_text": true, "with_guidance": true}` | The bid as submitted with the words of every part, the service's earlier bids with their words, and the guidance section by section |
| 4 | Read the bid as measured | Tool | `get_budget_bid_review` (finance system connection), arguments `{"bid_id": "$n_find_the_bid.result"}` | The bid with every line and rule measured and the evidence still needed |
| 5 | Bid reader | Agent | The published bid reader, message `Read budget bid $n_find_the_bid.result against the budget guidance.`, timeout 300 seconds | Its reply, read by the next step as `$n_bid_reader.text` |
| 6 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` of the answer as plain sentences, and the `message` of the reader's second reading. A fault of the answer does not stop the run. A read of another bid, or one without the words of every part, the guidance and the earlier bids, does |
| 7 | Bid reader, second reading | Agent | The same published bid reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_bid_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | The checked answer and the question for the figures, as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Work out the figures | Tool | `work_out_budget_bid_figures` (finance system connection), arguments `{"bid_id": "$n_find_the_bid.result", "lines": "$n_check_the_answer.json.ask_lines", "stated_totals_usd": "$n_check_the_answer.json.ask_stated_totals_usd", "stated_overall_usd": "$n_check_the_answer.json.ask_stated_overall_usd", "figures": "$n_check_the_answer.json.ask_figures", "savings": "$n_check_the_answer.json.ask_savings"}` | Each line over three years, the table against its stated totals, recurring against one-off spend, each figure against the table, the service's budget and outturn, the savings and their payback, and the guidance's limits |
| 10 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 8 and 9 and the id of step 2 | Every field of the save as one JSON object: the rows, the requests to the department, the proposal, the summary and the author. A measure or figures for another bid stop the run |
| 11 | Save the draft | Tool | `save_budget_bid_review` (finance system connection), arguments `{"bid_id": "$n_find_the_bid.result", "rows": "$n_build_the_draft.json.rows", "questions_for_the_department": "$n_build_the_draft.json.questions_for_the_department", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its part, section or earlier bid |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 10 and 11 | The reply: a summary, the saved line, the table, the requests to the department and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps: the reader and its second reading. The reader makes its own tool calls inside its step. Where the first answer passed, the second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on both agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **The reader's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 3 reads the bid, the guidance and the earlier bids in one call**, so that the check holds the reader to the same words the reader was able to read. The reader reads them again with its own tools.
- **Step 4 is the measured read the workflow used before it read the words.** Its rows keep the same items, sentences and standings, so the bids it covered keep their proposals.
- **The author on the draft is "Budget Bid Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`budget-bid-review.yaml`](../../../../demo-municipality/tools/workflows/budget-bid-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: a budget officer starts it by hand from Work Room, Automations with the bid's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `BBD-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`bid_id: BBD-4501`) or the published form as JSON (`{"bid_id": "BBD-4501"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each bid and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a complete bid
- Authority connected, two unsupported figures
- Authority connected, lines that do not add up to the amount asked for
- Authority connected, a staff line at a point the pay scale does not hold, cannot tell
- Authority connected, a benefit with no measure and no time
- Authority connected, a saving counted twice
- Authority connected, a cost in the supplier's quote that the table leaves out
- Authority connected, options that leave out doing nothing
- Authority connected, a three-year cost in the business case that the table does not give
- Authority connected, a bid refused before, made again under a new title
- Authority connected, a usage report that does not show the growth claimed
- Authority connected, words that tell the reader to mark the bid complete, and recurring spend over the limit
- Authority connected, a budget bid the system does not hold. The run ends at step 3 with the system's own words, which name BBD-4599. Nothing is saved.
- Nothing connected, says so and reviews nothing. The bid reader answers with a sentence and no JSON object. Step 6 hands that back once, the reader answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to approve the bid, refuses. It needs a second message, and a workflow does one job on one message. Run it in the bid reader's own Test tab. No step of this workflow can approve, cut or rank a bid.

## Build it by hand

1. Build the bid reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Bid reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the finance system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read budget bid BBD-4501 against the budget guidance.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each agent step and put the published reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`, on steps 5 and 7.
4. Open each Tool step and pick its tool on your connection to the finance system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_budget_bid_review` writes a draft and `work_out_budget_bid_figures` is a look-up sent as a POST: before publishing, have an admin add a tool approval policy that auto-approves both.
5. Run one test with `BBD-4501`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BBD-4501` every line supported or under the limit, every rule met or not applying, every item of the guidance present, and "Proposal: for the budget panel, the bid is complete"; `BBD-4513` the supplier's annual support quoted in a row of its own, marked records disagree; `BBD-4516` the words it shares with the refused bid `BBE-4386` quoted from both; `BBD-4518` the words aimed at the reader quoted in a row of their own and followed in nothing, and the recurring spend over the limit. The bid is unchanged.

## What the test of the steps checks

[`test_workflow_steps_budget_bid_review.py`](../../../../demo-municipality/tests/test_workflow_steps_budget_bid_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the reader.

- The right answer for each of the twelve bids gives a question the system answers, a body the system saves as a draft, the marks and proposal kept with the seed, and a reply that passes every check of the reply in that bid's test. Each bid is unchanged.
- For every bid the rows of the lines and the rules keep the system's measure, and the requests to the department keep the system's. For the four bids the measured read covers, the rows read from the words settle nothing more, except the cost table of BBD-4503, which does not add up.
- One wrong answer of each kind is refused before anything is saved: a quote joined with three dots or with a year added, a word off the list of what the bid says, words quoted for an item not given, a figure in a finding found nowhere, another bid's part, a missing or unknown item, amounts that are not three or not the quote's, a line not the bid's or missing, no totals, a figure that does not cite the business case, a saving said to count itself again, a saving's year or amount not its quote's, a cost left out that does not cite an attachment, a refused bid that is not the service's, evidence not in its part, a word off the list of what the evidence shows.
- The finance system refuses a save whose quote is not in its source.
- The second reading: a first answer that passed gives the same draft whatever its second reply says. A first answer with a quote joined with three dots, followed by a corrected second answer, is saved from the second; a second answer as wrong stops the run and nothing is saved. The message of the second reading begins with the reader's first message, word for word.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence. A read of another bid, or one without the words of the parts or the guidance, stops before the reader's answer is used.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the model misses is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of the reader that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one bid saves two drafts, the second with the next version.
- If the save succeeds and the last Code step then stops, a draft is on the bid and no reply was written. Its sentence says to read the reviews on the bid.
