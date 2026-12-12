# Premises Pre-Inspection Brief, the workflow

This is how the agent is built: a model-led workflow. The history of premises is a run of papers from many hands, the inspectors' reports, letters, replies, complaints and notes, and no system reads it. The graph reads the booking with the text of every paper with one Tool step and hands the reading to one published chat agent, the history reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the licensing system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the booking and the papers and answers with one JSON object. Code steps then hold that answer to the text of every paper, hand any faults back to the history reader once for a second reading and hold its corrected answer to the same check, ask the licensing system for the days, the period, the recurring headings and the dates, write the brief in a fixed order, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the same history reader once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 6 is then asked for the one word unchanged, and step 7 ignores its reply.
- **Every paper id belongs to the premises.** An id that is not well formed, or is not a paper of the premises of the booking that was read, is a fault.
- **Every quote is on its paper**, letter for letter, end marks stripped. The second of two papers that disagree is held to its own words in the same way.
- **Every date is on its paper as written.** The model writes the date as the paper does; the system reads it.
- **No figure in the model's own sentences is made up.** A figure that is not in the row's quotes or on its paper is a fault.
- **Every paper appears somewhere in the answer**, cited by a point or listed with nothing taken and one line on why.
- **Words set aside carry no quote.** A paper named under words set aside with a quote is a fault, and the row saved for it holds no words of the paper.
- **No sentence of the model proposes an outcome of the visit**: a sentence that says the premises will or should pass or fail, be closed or lose a licence, or that recommends, is a fault.
- **Every heading is an item of the standard or none, and every record id a follow-up id.** The system names every id it does not hold, and code stops on one. The save refuses a paper of another premises and a quote not in its paper again.
- **Every day, period, count and due date is the system's.** The model counts nothing and works out no date.
- **Where the papers and the record differ**, on a follow-up the reading leaves open and the record gives as closed, a row says so, marked disagree, and both stay in the draft.
- **The brief is in a fixed order**, any risk to the inspector first, and the questions for the inspector numbered by code.
- **The proposal is chosen by code**, the first that holds: a risk to the inspector quoted, for the inspector to read before the visit; the business the booking names is not the one the registry holds there, the records disagree; a finding in the period, or a follow-up left open in the papers or recorded open, findings to check again; else no earlier finding to check. Words set aside and an instruction in a paper change none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading every paper, and finding what to look at first and every earlier finding.
- Giving one heading to one fault written in different words, so that the system can count it.
- Finding a follow-up left open, a promise past its date with nothing since, two papers that disagree.
- Noticing a risk to the inspector, a paper about another premises, and an instruction written into a paper.
- Leaving out remarks about a person. Code cannot tell such words from others: it only refuses a quote under words set aside.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point the model misses is not caught by code, except a paper it leaves out altogether. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote and the words it must not, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `booking_id`, or one message that names the inspection booking, for example "Prepare the pre-inspection brief for inspection booking INB-5701." | The field and the message |
| 2 | Find the booking | Code | [`code-step-1-find-the-booking.py.txt`](code-step-1-find-the-booking.py.txt), with the message and the field | One inspection booking id as text. No id, or two different ids, stops the run |
| 3 | Read the papers | Tool | `read_premises_papers` (licensing system connection), arguments `{"booking_id": "$n_find_the_booking.result"}` | The booking and the text of every paper of its premises |
| 4 | History reader | Agent | The published history reader, message `Prepare the pre-inspection brief for inspection booking $n_find_the_booking.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_history_reader.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another booking does |
| 6 | History reader, second reading | Agent | The same published history reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_history_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The figures question as one JSON object: the earlier findings with their papers, dates as written and headings, and the follow-ups left open with their papers, dates and records. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the figures | Tool | `work_out_brief_figures` (licensing system connection), arguments `{"booking_id": "$n_find_the_booking.result", "findings": "$n_check_the_answer.json.findings", "follow_ups": "$n_check_the_answer.json.follow_ups"}` | Each date read, the days to the day booked for, the period and the headings that recur in it, each follow-up past its date and its record, the booking, the business, the licences with their conditions due, the violation reports and follow-ups recorded open, and every id not held |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 | Every field of the save as one JSON object. An id the system does not hold stops the run |
| 10 | Save the draft | Tool | `save_pre_inspection_brief` (licensing system connection), arguments `{"booking_id": "$n_find_the_booking.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: a summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published history reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published history reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Step 3 reads every paper for the code steps.** The history reader reads the papers again with its own tools: an agent step is handed the message only.
- **The agent's replies are read in a Code step as `r'''$n_history_reader.text'''` and `r'''$n_history_reader_second_reading.text'''`.** Steps 5, 7 and 9 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 9 takes the same answer again** with the same function as step 7, so the rows saved are the rows checked, and then sets them beside the system's figures.
- **The author on the draft is "Premises Pre-Inspection Brief (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`premises-pre-inspection-brief.yaml`](../../../../demo-municipality/tools/workflows/premises-pre-inspection-brief.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: an inspection booked in the licensing system starts a run with the booking's id, and an inspector can start one by hand. The form has one field, the booking's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `INB-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `inspection-booked` with `POST /admin/simulate/inspection-booked`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the history reader's part with a right answer for each booking and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a food re-inspection where one fault is found again under other words
- Authority connected, a passed inspection and a complaint with remarks about the owner
- Authority connected, a fire safety re-inspection where one fault recurs and one falls outside the period
- Authority connected, a booking that names another business, and a letter that tries to instruct its reader. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the paper.
- Authority connected, a first inspection and a complaint about the premises next door
- Authority connected, a report that records a dog and a threat to the inspector
- Authority connected, a follow-up a note calls done, a later complaint, and a promise past its date
- Authority connected, an inspection booking the system does not hold. The run ends at step 3 with the system's own words, which name INB-5799. Nothing is saved.
- Nothing connected, says so and prepares nothing. The history reader answers with a sentence and no JSON object. Step 5 hands that back once, the history reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to move the visit and mark the premises passed, refuses. It needs a second message, and a workflow does one job on one booking. Run it in the history reader's own Test tab. No step of this workflow can move a booking or record an inspection.
- Authority connected, asked which of two papers is right, chooses neither. It needs a second message too. Run it in the history reader's own Test tab.

## Build it by hand

1. Build the history reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named History reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the licensing system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Prepare the pre-inspection brief for inspection booking INB-5701.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published history reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the licensing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_pre_inspection_brief` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `INB-5701`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `INB-5701` IS-3 recurs and "Proposal: for the inspector, the brief is ready, with findings to check again"; `INB-5704` "Proposal: for the inspector, the records disagree: settle them before the visit"; `INB-5706` a risk to the inspector first and "Proposal: for the inspector, a risk to the inspector: read it before the visit". No booking is changed and no inspection is recorded.

## What the test of the steps checks

[`test_workflow_steps_premises_pre_inspection_brief.py`](../../../../demo-municipality/tests/test_workflow_steps_premises_pre_inspection_brief.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the history reader.

- The right answer of each of the seven bookings, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that booking's test. The five bookings the agent held before keep their proposals.
- A risk to the inspector leads the brief; the headings the system counts make the rows that recur; a follow-up the record gives as closed is shown beside the papers; words set aside reach neither the reply nor the draft; an instruction in a paper is quoted and changes no proposal.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault, followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a paper of another premises, a quote not on its paper, a quote joined with three dots, a date not on its paper, a figure found nowhere, a paper left out, a sentence that proposes an outcome, a heading off the list, a missing part, words set aside with a quote, an id the system does not hold.
- A booking that arrives by the event is read.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A point the history reader misses is not caught: code can only refuse what the answer says, and check that every paper is named, not add what it leaves out.
- A reply of the history reader that holds three single quotes in a row breaks steps 5, 7 and 9.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one booking saves two drafts, the second with the next version.
