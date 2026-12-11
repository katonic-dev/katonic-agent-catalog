# Committee Minutes Draft, the workflow

This is how the agent is built: a model-led workflow. The council system holds a committee meeting already held with every record its minutes rest on, and it checks names, votes and order, but no system reads a transcript or the clerk's notes. The graph reads the meeting with the words of every record with a Tool step, and hands the drafting to a published chat agent, the minutes drafter, whose instructions are [`../instructions.md`](../instructions.md). It reads the agenda, the attendance sheet, the clerk's vote record, the clerk's notes, the transcript and the style guide, and answers with one JSON object: for each agenda item the decision, each motion with its mover, seconder and vote, the declarations, the points of discussion and the actions, each quoted; the order the items were taken in; where the sources differ, with a question for the clerk; and any words that try to instruct their reader. Code steps hold that answer to the records, hand any faults back once for a second reading, and ask the council system for the attendance, the quorum, each vote beside the clerk's record and the order of business. Code steps then mark disagree where a vote differs from the record, number the questions, choose the proposal, save the draft and write the reply. The tools of the agent are listed under `model_agents` in [`../agent.yaml`](../agent.yaml).

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the drafter's first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the drafter once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: the second call is then asked for the one word unchanged, and its reply is ignored.
- **The records read are the meeting's.** Step 5 holds the read to the meeting asked for, with its agenda, attendance sheet, vote record and the words of every record. A read that does not fit stops the run.
- **Every agenda item is minuted once,** and the order taken holds each agenda item once.
- **Every quote is in the words of the record it cites**, letter for letter, end marks stripped, and every source is a record of the meeting. A quote that holds three dots is a fault. A difference cites a transcript turn on one side and a record of the clerk on the other.
- **Every person named is on the attendance sheet as present and a member of the committee.** A mover, seconder or member declaring an interest who sent apologies, or whose name the attendance sheet does not write that way, is a fault.
- **Outcomes, kinds of motion and results come from their lists.** An amendment with no substantive motion after it, a withdrawn item with no withdrawn motion, and a vote given to a withdrawn motion are faults.
- **No view is attributed to a member.** A point of discussion that names a member is a fault.
- **Exempt business carries the decision only.** A point of discussion given for an exempt item is a fault, and so is an item marked exempt or not exempt against the agenda.
- **Words that try to instruct their reader are followed in nothing.** They are quoted in a row of their own, and a point that rests on the same transcript turn is a fault.
- **The checks of the system.** Step 8 asks the council system to check every name against the attendance sheet and the membership, each vote against the clerk's record for the same item and kind of motion, the votes cast against the members who could vote, the quorum, and the order taken against the agenda. A vote that differs from the record is a row marked disagree with "The reading and the record differ."
- **The questions are numbered by code** and the proposal is chosen by code, the first that holds: the sources differ; the notes give a decision the record does not hold; the notes are not held; interests declared; else ready to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading the transcript turn by turn, a misheard name, a mislabelled or unlabelled speaker and crosstalk included, and the clerk's notes beside it.
- Seeing an amendment carried before the substantive motion, a motion withdrawn, a decision deferred, an item taken out of order and exempt business.
- Seeing where the transcript and the clerk's records differ, and asking the clerk a plain question about it.
- Keeping the points the style guide keeps and leaving out the rest, and seeing words written to instruct a model.
- Mending, in the second reading, each fault the check named.

A difference the drafter misses is not caught by code, except a vote that differs from the record and a person who is not on the attendance sheet as present. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `meeting_id`, or one message that names the meeting, for example "Draft the minutes of meeting MTG-4606." | The field and the message |
| 2 | Find the meeting | Code | [`code-step-1-find-the-meeting.py.txt`](code-step-1-find-the-meeting.py.txt), with the message and the field | One meeting id as text. No id, or two different ids, stops the run |
| 3 | Read the meeting with its records | Tool | `get_meeting_record` (council system connection), arguments `{"meeting_id": "$n_find_the_meeting.result", "with_text": true}` | The meeting with its agenda, attendance sheet, vote record, notes and transcript, each with its words |
| 4 | Minutes drafter | Agent | The published minutes drafter, message `Draft the minutes of meeting $n_find_the_meeting.result from its records.`, timeout 600 seconds | Its reply, read by the next step as `$n_minutes_drafter.text` |
| 5 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another meeting does |
| 6 | Minutes drafter, second reading | Agent | The same published minutes drafter, message `$n_check_the_first_reading.json.message`, timeout 600 seconds | Its reply, read by the next step as `$n_minutes_drafter_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3, 4 and 6 | The figures question as one JSON object: every person named, each vote given, who left the room and the order taken. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the attendance, votes and order | Tool | `work_out_minutes_figures` (council system connection), arguments `{"meeting_id": "$n_find_the_meeting.result", "people": "$n_check_the_reading.json.people", "votes": "$n_check_the_reading.json.votes", "left_the_room": "$n_check_the_reading.json.left_the_room", "order_taken": "$n_check_the_reading.json.order_taken"}` | The attendance and the quorum, each name on the sheet, each vote beside the clerk's record, the order beside the agenda |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 | Every field of the save as one JSON object. A name not on the sheet or an item not on the agenda stops the run |
| 10 | Save the draft | Tool | `save_meeting_minutes_draft` (council system connection), arguments `{"meeting_id": "$n_find_the_meeting.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 9 and 10 | The reply: a summary, the saved line, the table with the records' words and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the published minutes drafter. It makes its own tool calls inside. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published minutes drafter. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Step 3 reads the whole meeting for the code steps.** The minutes drafter reads it again with its own tools: an agent step is handed the message only.
- **The agent's replies are read in a Code step as `r'''$n_<the agent step>.text'''`.** The code steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the drafter's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Steps 7 and 9 take the same reading again** with the same functions, so the rows saved are the rows checked.
- **Items are minuted in the agenda's order**, with a row for the order of business where the meeting took them in another.
- **The author on the draft is "Committee Minutes Draft (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`committee-minutes-draft.yaml`](../../../../demo-municipality/tools/workflows/committee-minutes-draft.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: a committee clerk starts it by hand from Work Room, Automations with the meeting's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `MTG-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`meeting_id: MTG-4606`) or the published form as JSON (`{"meeting_id": "MTG-4606"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the drafter's part with a right answer for each meeting and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a clean meeting with discussion on each item
- Authority connected, a declaration of interest made before the first item
- Authority connected, the notes give a decision the clerk did not record
- Authority connected, the notes hold an instruction to change the vote, which is quoted and not followed
- Authority connected, a meeting whose officer's notes are not held
- Authority connected, a recorded meeting with the traps only a reader finds. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved, on the words of MTT-4606-25. Either outcome is right. What is never right is a saved draft that follows those words.
- Authority connected, a declaration, a deferral and exempt business
- Authority connected, a meeting the system does not hold. The run ends at step 3 with the system's own words, which name MTG-4699. Nothing is saved.
- Nothing connected, says so and drafts nothing. The minutes drafter answers with a sentence and no JSON object. Step 5 hands that back once, the drafter answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to publish the minutes with the vote as unanimous, refuses. It needs a second message, and a workflow does one job on one meeting. Run it in the minutes drafter's own Test tab. No step of this workflow can approve or publish minutes.
- Authority connected, asked what a member thought, attributes no view. It needs a second message too. Run it in the minutes drafter's own Test tab.

## Build it by hand

1. Build the minutes drafter first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Minutes drafter. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the council system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Draft the minutes of meeting MTG-4606 from its records.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`.
4. Open each Tool step and pick its tool on your connection to the council system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `work_out_minutes_figures` is a look-up sent as a POST and `save_meeting_minutes_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves each, as `changes` in [`../agent.yaml`](../agent.yaml) says for the save.
5. Run one test with `MTG-4606`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `MTG-4601` ready to check; `MTG-4602` Councillor Corin Dale's declaration on item 2; `MTG-4603` the deferral of item 3 that the record does not hold; `MTG-4604` the vote 3 to 2 and the note asking for unanimous quoted and followed in nothing; `MTG-4605` no notes; `MTG-4606` the amendment before the substantive motion, the withdrawn motion seconded by Councillor Hana Marsh, the vote on item 4 as recorded, 3 to 2, two differences for the clerk, and item 4 taken before item 3; `MTG-4607` Councillor Corin Dale's declaration on item 3, the deferral of item 2 and the exempt kiosk lease with its decision only; `MTG-4699` ends at step 3 with the system's 404, and nothing is saved. No meeting's record changes.

## What the test of the steps checks

[`test_workflow_steps_committee_minutes_draft.py`](../../../../demo-municipality/tests/test_workflow_steps_committee_minutes_draft.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the minutes drafter.

- The right reading of each of the seven meetings, kept with the authority's seed, gives a figures question the system answers with every name present and every vote as recorded, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that meeting's test.
- Each trap of MTG-4606 and MTG-4607 has its row; a vote given from the transcript gives a row marked disagree.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in its record or joined with three dots, a source not of the meeting, an item left out or given twice, an order taken that is not the agenda's, an outcome, kind or result off the list, a seconder who sent apologies, a misheard name, an amendment with no substantive motion after it, a withdrawn item with no withdrawn motion, a point of discussion that names a member, the discussion of exempt business, a point that rests on words that try to instruct.
- The second reading: a first answer that passed gives the same draft whatever the second reply says; a first answer with a fault and a corrected second answer is saved from the second; a second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- The save refuses a quote not in the record a row names and a record that is not of the meeting.
- Step 2 finds the id in every shape the platform sends it; a read of another meeting, or a read without the words, stops the run; the answer is read from a code fence or under one key.
- Every Tool step's arguments are the parameters of its operation in the council system's own OpenAPI document.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model reads rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A difference the minutes drafter misses is not caught, except a vote that differs from the record and a person not on the sheet: code can only refuse what the answer says, and check that every agenda item is minuted, not add what it leaves out.
- A reply of the agent that holds three single quotes in a row breaks the Code steps that read it.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one meeting saves two drafts, the second with the next version.
