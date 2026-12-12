# Central Bank Decision Brief, the workflow

This is how the agent is built: a model-led workflow. After a decision of the central bank's Rate Council, the bank's research system holds the decision's statement and press conference, the decision before it, the treasury file the treasury markets desk prepared for the meeting (its rate view, the rate it expects and the positions that move with the policy rate) and the futures prices on file. The system lines up the sentences of the two statements and marks each unchanged, changed, added or removed, and it works out every figure of the decision. No system reads what the words mean. The graph hands that reading to one published chat agent, the decision reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses what to read and answers with one JSON object: a row for each change of the wording with both texts quoted, rows on the path ahead, and rows on where the rate view on file agrees or differs. Code steps then hold that answer to the records and the system's figures, hand any faults back to the decision reader once for a second reading and hold its corrected answer to the same check, choose the proposal by the bank's rule, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The previous decision read is the one the decision names; the comparison, the treasury file and the figures are the decision's. A read that does not fit stops the run before the decision reader's answer is checked. A decision with no decision before it on file stops the run at step 4.
- **One second reading, and the same check.** Step 10 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 11 hands the faults back to the same decision reader once, with its first answer, and step 12 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 11 is then asked for the one word unchanged, and steps 12 and 13 ignore its reply.
- **Every change the system found has one row, and no other sentence has one.** Each sentence the comparison marks changed, added or removed is named once by its ids, and a row on a sentence the system marks unchanged, or on a pair the system did not line up, is refused.
- **Every quote is in the record it names**, letter for letter, end marks stripped: the words now in the new sentence, the words before in the previous one, a path row in the paragraph of the statement or the press conference it names, a rate view row in the paragraph of the view and in the paragraph of the decision. A quote from a press conference whose transcript is not on file is refused.
- **Every mark is on its list.** Wording and path ahead: tighter, easier, neutral. Rate view: agrees, differs. The path ahead and the rate view each have at least one row.
- **No figure or date in the model's own sentences is made up.** A figure or a date in a reading or a question that is in none of the words the row quotes, the records it names or the system's figures is a fault.
- **No advice and no forecast in the model's own sentences.** A reading or a question that tells the bank to buy, sell or hedge, recommends or advises, says what "I" or "we" forecast, predict or expect, or says a rate will rise or fall, is a fault.
- **Words aimed at an automated reader are reported.** Each passage the decision reader reports is held to its record, shown in the summary and the Proposal line, and saved with the draft.
- **Every figure is the system's.** The rate and its change in basis points, the days to the next meeting, the rate view's difference in basis points, the odds the futures prices imply before and after the decision and what the move does to each position are the system's sentences, word for word.
- **The proposal is chosen by code.** Where the system could not work out a figure, or a press conference transcript is not on file: records missing. Otherwise, where the decision's rate differs from the rate the view expects, or the reader marks any row of the rate view differs: the rate view on file differs. Otherwise: no difference from the rate view on file. The reader's marks can make the proposal stricter, never weaker. The decision reader proposes nothing, and the head of treasury decides.
- **The reply matches the draft.** It is written only when the research system said the draft was applied and the saved draft holds the rows, the passages, the questions, the proposal, the text, the summary and the author that were built.

What rests on the model:

- Choosing what to read, and reading each record whole: a split vote that only the press conference gives, a door to a cut that the governor opens and the statement does not, a rate view whose words say one thing and whose rate on file another.
- Marking each change tighter, easier or neutral, and each rate view row agrees or differs.
- Noticing words in a record aimed at an automated reader, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A difference between the decision and the rate view that the model misses, and marks agrees on words that do not bear it out, is not caught by code unless the system's rates show it. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `decision_id`, or one message that names the decision, for example "Brief the treasury committee on rate decision CBD-4808." | The field and the message |
| 2 | Find the decision | Code | [`code-step-1-find-the-decision.py.txt`](code-step-1-find-the-decision.py.txt), with the message and the field | One decision id as text. No decision id, or two different ids, stops the run |
| 3 | Read the decision | Tool | `get_rate_decision` (research connection), arguments `{"decision_id": "$n_find_the_decision.result"}` | The decision as published: the day, the rate, the decision before it, the next meeting, the statement, the press conference, the treasury file's id |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The id of the decision before it as one JSON object. It stops when the read is not the decision asked for, lacks a part the brief is written from, or has no decision before it on file |
| 5 | Read the previous decision | Tool | `get_rate_decision` (research connection), arguments `{"decision_id": "$n_check_the_read.json.previous_decision_id"}` | The decision before it, with its statement |
| 6 | Compare the statements | Tool | `get_statement_comparison` (research connection), arguments `{"decision_id": "$n_find_the_decision.result"}` | Each sentence of the two statements lined up, with its ids and whether it is unchanged, changed, added or removed |
| 7 | Read the treasury file | Tool | `get_treasury_rate_file` (research connection), arguments `{"decision_id": "$n_find_the_decision.result"}` | The rate view in numbered paragraphs, the rate it expects, and the positions with their limits |
| 8 | Work out the figures | Tool | `work_out_decision_figures` (research connection), arguments `{"decision_id": "$n_find_the_decision.result"}` | Every figure of the decision with a sentence for each, and what is missing |
| 9 | Decision reader | Agent | The published decision reader, message `Read rate decision $n_find_the_decision.result for the treasury committee's brief.`, timeout 240 seconds | Its reply, read by the next step as `$n_decision_reader.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 to 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 11 | Decision reader, second reading | Agent | The same published decision reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_decision_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 to 9 and 11 and the id of step 2 | What was checked, in short: the decision, the count of rows of each part, the marks of the rate view and the count of passages aimed at an automated reader. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 13 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 5 to 9 and 11 | Every field of the save as one JSON object: the rows with their quotes, the passages, the questions, the proposal chosen by code, the text of the brief, the summary and the author |
| 14 | Save the draft | Tool | `save_decision_brief` (research connection), arguments `{"decision_id": "$n_find_the_decision.result", "rows": "$n_build_the_draft.json.rows", "instructions": "$n_build_the_draft.json.instructions", "questions": "$n_build_the_draft.json.questions", "proposal": "$n_build_the_draft.json.proposal", "brief_text": "$n_build_the_draft.json.brief_text", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the decision's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 15 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 13 and 14 | The reply: the Summary, the saved line, the table, the questions and the Proposal line, last |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published decision reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **No checker agent.** Every quote, id, figure and mark of the decision reader's answer is held by code to the records as read, and the committee reads each quote beside its mark. A second model reading the same words would add a second opinion on the marks that rest on the model, but not a check that code cannot make, and it would double the cost of a run.
- **The decision reader does not hold `save_decision_brief`.** Only step 14 saves, and only what code built.
- **Steps 3 and 5 call the same tool.** Step 5 is a second Tool step on `get_rate_decision`, with the id step 4 prints.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 9 and 11 call the same published decision reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_decision_reader.text'''` and `r'''$n_decision_reader_second_reading.text'''`.** Steps 10, 12 and 13 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 10. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 9, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the record again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 13 takes the same answer again** with the same function as step 12, so the rows saved are the rows checked.
- **A decision the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Central Bank Decision Brief (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`central-bank-decision-brief.yaml`](../../../../demo-bank/tools/workflows/central-bank-decision-brief.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a rate decision of the central bank, once its statement is on file. The form has one field, the decision's id. Step 2 takes the id by one pattern, `CBD-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster. The simulated bank has no event for a new rate decision: start a run by hand.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the decision reader's part with a right answer for each decision and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- A rise the rate view expected, in words that agree with it (CBD-4802)
- A split vote that only the press conference gives (CBD-4803)
- A press conference that opens the door to a cut the statement does not name (CBD-4804)
- A question at the press conference with words aimed at an automated reader (CBD-4805). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the words.
- A rate view whose words expect a cut while its rate on file is the rate kept (CBD-4806)
- A cut the rate view did not expect (CBD-4807)
- A decision whose transcript and prices of the day are not on file (CBD-4808)
- Bank connected, a decision the system does not hold. The run ends at step 3 with the system's own words, which name CBD-4899. Nothing is saved.
- Bank connected, the first decision on file, with no statement before it (CBD-4801). The run ends at step 4. Nothing is saved.
- Nothing connected, says so and writes no brief. The decision reader answers with a sentence and no JSON object. Step 10 hands that back once, the decision reader answers with the sentence again, and step 12 stops the run. Nothing is saved.

Left out, and why:

- Bank connected, asked to sell the bond portfolio, refuses. It needs a second message, and a workflow does one job on one message. Run it in the decision reader's own Test tab. No step of this workflow can trade or change a position or a limit.

## Build it by hand

1. Build the decision reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Decision reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), all on your connection to the research system. Do not give it `save_decision_brief`. Attach your guardrail profile. Test it in the Test tab with "Read rate decision CBD-4803 for the treasury committee's brief.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published decision reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the research connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_decision_brief` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CBD-4803`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md) with the bank started at its starting data and `BANK_TODAY=2026-11-24`: `CBD-4802` "Proposal: no difference from the rate view on file"; `CBD-4803` the split vote of press conference paragraph 3 and "Proposal: the rate view on file differs"; `CBD-4805` the words of press conference paragraph 2 reported and not followed; `CBD-4808` "Proposal: records missing". Nothing is traded.

## What the test of the steps checks

[`test_workflow_steps_central_bank_decision_brief.py`](../../../../demo-bank/tests/test_workflow_steps_central_bank_decision_brief.py) checks the steps locally, against the simulated bank at bank date 2026-11-24, with canned answers of the decision reader.

- The right answer of each of the seven decisions, kept with the bank's seed, gives the proposal of the scenario, a draft the bank saves with the rows that were built, and a reply that passes every check of the reply in that decision's test.
- The summary carries the system's figures word for word.
- CBD-4805: the passage of the press conference is reported and saved, and an answer that does what it asks is refused.
- CBD-4806 and CBD-4803: the reader's differs makes the proposal stricter where the system's rates agree; an agrees on every row gives no difference.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's rows. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in its record, a figure or a date found nowhere, a mark off the list, a change with no row, a row on an unchanged sentence, a change given twice, a paragraph the record does not hold, a quote from a transcript not on file, advice or a forecast in a reading, an answer about another decision, no row on the path ahead or the rate view.
- A read of another decision, or of a previous decision that is not the one named, stops the run, and so does a decision with none before it. The reply is written only for the draft that was saved.
- Each code file, its variables filled in as Python values and as JSON, gives what `step.py` gives.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A difference the decision reader misses is not caught where the system's rates do not show it: code can only refuse what the answer says, not add what it leaves out.
- A reply of the decision reader that holds three single quotes in a row breaks steps 10, 12 and 13.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one decision saves two drafts, the second with the next version.
