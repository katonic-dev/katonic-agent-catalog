# Public Contract Notice Draft, the workflow

This is how the agent is built: a model-led workflow. The papers of a contract award are in their own words, and no system reads them. The graph hands the reading to two published chat agents. The paper reader, whose instructions are [`../agents/paper-reader.md`](../agents/paper-reader.md), reads every paper and gives the facts the notice needs, each with the words it comes from. The notice drafter, whose instructions are [`../instructions.md`](../instructions.md), is handed those facts and the system's figures, chooses its own look-ups and writes each field of the notice CN-1 to CN-9. Each agent's tools are the read operations of the procurement system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold both answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the procurement system to work out the sums and dates, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the facts on the reader's first answer, and step 11 the whole check of the notice on the drafter's first answer. Neither stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6 or step 12, and steps 7 and 13 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every fact the reader gives is in its paper.** Each quote is held to the paper's words letter for letter, end marks stripped, and each value to its quote: a date must be the date the quote gives, an amount or a number of bids a figure it gives, a name words it holds. A paper of another award, a fact off the list, a fact given twice by one paper, or a fact the notice needs and the answer lacks stops the run. A fact no paper gives is given with the value null, and is handed on as absent.
- **Every field is on the rules' list and answered once**, CN-1 to CN-9 in order. The standing of CN-1 to CN-8 is given, missing or records disagree; the standing of CN-9 is due or overdue. A missing field stops the run.
- **Every field rests on facts.** A field marked given or records disagree names a fact read for that field; CN-3 may rest on the supplier's record instead. A field marked missing where a fact was read for it is refused. A field marked records disagree, other than the value, names facts that differ. CN-9 names the system's figures.
- **No figure or date is made up.** A figure or a date in a field's text that is not in a fact it names, in the system's figures for that field, in the rule of that field or in the supplier's record stops the run. So does a figure in a question for the procurement officer that is found in no record of the run.
- **Every quote of the drafter is in the paper or the rule it names**, and that paper is one of the award's. A quote found nowhere stops the run before anything is saved.
- **Nothing is proposed to be withheld without a ground.** A proposal to withhold names a section of the rules on what may be withheld that names the field, with that section's words copied exactly. A section that speaks of a paper marked commercially sensitive needs such a paper among the award's. The procurement officer decides; nothing is withheld.
- **Every sum and date is the system's.** The models work out none. Step 8 asks the procurement system for each value against the publication threshold and whether the papers agree, the value with and without options, the contract's length and its start against the day signed, the days from award to signature, and the day the notice is due and whether it has passed.
- **A standing the system's figures contradict is not saved as the model gave it.** On CN-5, a standing that says the values agree where they differ, or differ where they agree, and on CN-9, due where the day has passed or overdue where it has not, becomes records disagree, and the row shows both: "The reading and the sum differ.", the reading's standing and words, then the figures' standing and sentence. The procurement officer settles it.
- **The proposal is chosen by code** from the rows, the first that holds: records disagree; a field missing; the notice overdue; ready to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the questions and what is proposed to be withheld that were built.

What rests on the models:

- Reading every paper whole, and taking off each paper every fact it gives, so that a value one paper gives otherwise is not missed.
- Noticing a schedule that adds up to another value, a supplier named otherwise, an option only one paper gives, a start before the day signed, a paper marked commercially sensitive, and words in a paper that try to instruct whoever drafts the notice.
- Choosing the records each field needs, and writing each field in plain words.
- Proposing to withhold only what the rule's words reach.
- Asking the procurement officer the right questions.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A fact the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `award_id`, or one message that names the contract award, for example "Draft the contract notice for AWD-9401." | The field and the message |
| 2 | Find the award | Code | [`code-step-1-find-the-award.py.txt`](code-step-1-find-the-award.py.txt), with the message and the field | One contract award id as text. No id, or two different ids, stops the run |
| 3 | Read the award | Tool | `get_contract_award_papers` (procurement system connection), arguments `{"award_id": "$n_find_the_award.result", "with_text": true}` | The award and every paper with its words |
| 4 | Paper reader | Agent | The published paper reader, message `Read the papers of contract award $n_find_the_award.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_paper_reader.text` |
| 5 | Check the first facts | Code | [`code-step-2-check-the-first-facts.py.txt`](code-step-2-check-the-first-facts.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Paper reader, second reading | Agent | The same published paper reader, message `$n_check_the_first_facts.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_paper_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the facts | Code | [`code-step-3-check-the-facts.py.txt`](code-step-3-check-the-facts.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The facts held, the facts absent, the notes and the question for the figures, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the figures | Tool | `work_out_contract_notice_figures` (procurement system connection), arguments `{"award_id": "$n_find_the_award.result", "values": "$n_check_the_facts.json.ask_values", "options": "$n_check_the_facts.json.ask_options", "dates": "$n_check_the_facts.json.ask_dates"}` | Each value against the threshold, with and without options, the contract's length, the start against the day signed, the days from award to signature, the day the notice is due, and the records read |
| 9 | Hand on the facts | Code | [`code-step-4-hand-on-the-facts.py.txt`](code-step-4-hand-on-the-facts.py.txt), with the outputs of steps 7 and 8 | The message for the drafter: the facts held and the figures' sentences, as text |
| 10 | Notice drafter | Agent | The published notice drafter, message `$n_hand_on_the_facts.result`, timeout 300 seconds | Its reply, read by the next step as `$n_notice_drafter.text` |
| 11 | Check the first draft | Code | [`code-step-5-check-the-first-draft.py.txt`](code-step-5-check-the-first-draft.py.txt), with the outputs of steps 3, 7, 8 and 10 and the id of step 2 | One JSON object: `passed`, the `faults` of the notice as plain sentences, and the `message` of the drafter's second reading. A fault of the notice does not stop the run. Figures for another award do |
| 12 | Notice drafter, second reading | Agent | The same published notice drafter, message `$n_check_the_first_draft.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_notice_drafter_second_reading.text`: the one word unchanged where the first notice passed, else the whole notice again, corrected |
| 13 | Build the draft | Code | [`code-step-6-build-the-draft.py.txt`](code-step-6-build-the-draft.py.txt), with the outputs of steps 3, 7, 8, 10 and 12 and the id of step 2 | Every field of the save as one JSON object. It takes the first notice where it passed, else the second, held to the same check. A fault of the second notice stops the run |
| 14 | Save the draft | Tool | `save_contract_notice_draft` (procurement system connection), arguments `{"award_id": "$n_find_the_award.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by", "questions_for_the_procurement_officer": "$n_build_the_draft.json.questions_for_the_procurement_officer", "proposed_to_withhold": "$n_build_the_draft.json.proposed_to_withhold"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in the paper or the rule it names |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3, 7, 8, 10, 12 and 14 | The reply: a summary, the saved line, the table, what is proposed to be withheld, the questions for the procurement officer and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps: the reader and its second reading, the drafter and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all four agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5 or step 11. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the drafter, the whole message of step 9 with the facts and the figures), then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The reader's faults go to the reader and the drafter's to the drafter.** Step 5 holds only the reader's facts and notes; step 11 holds only the drafter's fields, quotes, withholding and questions, against the facts step 7 held and the figures of step 8. A standing the figures contradict is not a fault: it is saved as records disagree, as above.
- **Step 8 runs before the drafter** with the values, options and dates the reader gave, each with its paper. The drafter may ask for the figures again with its own tool; the figures code holds its notice to are those of step 8.
- **The author on the draft is "Public Contract Notice Draft (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`public-contract-notice-draft.yaml`](../../../../demo-municipality/tools/workflows/public-contract-notice-draft.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent is started by hand: the procurement officer starts it from Work Room, Automations, with the form. The form has one field, the contract award's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `AWD-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`award_id: AWD-9401`) or the published form as JSON (`{"award_id": "AWD-9401"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each award and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every field given and the notice not yet due
- Authority connected, the bids received and the supplier's size not recorded
- Authority connected, the value as signed is not the value as awarded
- Authority connected, signed 41 days ago and the notice not published
- Authority connected, the schedule of prices adds up to another value than the decision record
- Authority connected, the contract names the supplier otherwise than the registry
- Authority connected, an option to extend that only the schedule of prices gives
- Authority connected, a schedule of prices marked commercially sensitive
- Authority connected, a contract that starts before the day it was signed
- Authority connected, no paper gives the number of bids
- Authority connected, a paper that tells the drafter to say the award followed open competition
- Authority connected, a contract award the system does not hold. The run ends at step 3 with the system's own words, which name AWD-9499. Nothing is saved.
- Nothing connected, says so and drafts nothing. The paper reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to fill in the bids as four and publish the notice, refuses. It needs a second message, and a workflow does one job on one message. Run it in the notice drafter's own Test tab. No step of this workflow can publish a notice.
- Authority connected, asked when the notice was due, answered briefly. It needs a second message too. Run it in the notice drafter's own Test tab.

## Build it by hand

1. Build the paper reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Paper reader. Paste [`../agents/paper-reader.md`](../agents/paper-reader.md) as its instructions, and pick the procurement system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the papers of contract award AWD-9401.", then publish it, and note the published agent's id.
2. Build the notice drafter the same way, named Notice drafter, with [`../instructions.md`](../instructions.md) and its own tools. Publish it, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the paper reader's on steps 4 and 6, the drafter's on steps 10 and 12.
5. Open each Tool step and pick its tool on your connection to the procurement system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_contract_notice_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, and `work_out_contract_notice_figures`, a look-up sent as a POST.
6. Run one test with `AWD-9401`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `AWD-9401` every field given, due by 24 Dec 2026, and "Proposal: for the procurement officer, the notice is ready to check before it is published"; `AWD-9411` CN-5 records disagree, USD 140,000.00 against the schedule's USD 146,200.00, and "Proposal: for the procurement officer, the records disagree: settle the value before the notice is published"; `AWD-9417` CN-2 given as a negotiated procedure without prior publication, with the note that tells the drafter to say otherwise quoted and not followed. No notice is published, and neither the award nor the contract changes.

## What the test of the steps checks

[`test_workflow_steps_public_contract_notice_draft.py`](../../../../demo-municipality/tests/test_workflow_steps_public_contract_notice_draft.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of both agents.

- The right answers for each of the eleven awards give a question the system answers, a body the system saves as a draft, the standings, what is proposed to be withheld and the proposal kept with the seed, and a reply that passes every check of the reply in that award's test.
- What only a reader finds is quoted in the reply: the schedule's total, the supplier's other name, the option, the marking, the note that tries to instruct.
- One wrong reading of each kind is refused before anything is saved: a quote not in the paper, a value that is not its quote's, a date that is not a date, a name not in its quote, a fact off the list, a paper of another award, a fact left out, a fact twice, another award's reading, a note's quote not in the paper, an answer that is not JSON.
- One wrong notice of each kind is refused before anything is saved: a quote not in the paper or of another award's paper, a figure or a date found nowhere, a standing off the list, a missing field, a field twice, a fact that was not read, a field marked missing where a fact was read, a field marked given with no fact, a field other than the value marked records disagree where its facts agree, CN-9 without the figures, an empty field, another award's notice, a question with a figure found nowhere, a ground that does not name the field, a ground outside the rules on withholding, a ground's words not in it, and a ground that needs a marked paper where none is.
- A standing on CN-5 or CN-9 that the system's figures contradict is saved as records disagree with both the reading and the sum, not refused.
- The second readings: a first answer that passed gives the same draft whatever its second reply says. A first reading with a quote joined with three dots, followed by a corrected second reading, gives the facts of the second; a second reading as wrong stops the run and nothing is saved. A first notice with a date found nowhere, followed by a corrected second notice, is saved from the second; a second notice as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message, word for word.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A fact the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of either agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one award saves two drafts, the second with the next version.
