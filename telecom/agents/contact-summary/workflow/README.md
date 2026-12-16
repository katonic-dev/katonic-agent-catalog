# Contact Summary, the workflow

This is how the agent is built: a model-led workflow. What a case note turns on is in words: a promise whose amount changes in the call, a day that could not be made out beside a day said in another turn, a price the customer says was given on an earlier call while the note of that call gives another, a case note the customer's words go against, and a line of a chat addressed to an automated reader. The graph hands the reading to one published chat agent, the transcript reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the transcript as it was recorded, chooses whether to read the case and the account's earlier contacts, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph and write every row, the case note, the summary and the proposal. The customer system saves the draft. Code writes the reply. The care agent who took the contact reads the draft and saves the confirmed note to the case.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every count is the system's.** The date, the start and end times, the number of turns and the minutes, the customer, the case and the line in the summary come from the whole read of the transcript. The reader writes no count of its own.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in its text.** A quote names a turn of the customer or the care agent, a note of the case by its number, or an earlier contact of the account, and its words are in that text, letter for letter, end marks stripped. A turn of the system is refused.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that point quotes. A date written as a code, a field name with an underscore, and words that grant or judge (granted, approved, has been waived, has been credited, is wrong and the like) are refused.
- **A reason is the customer's.** Its first quote is a turn of the customer, every quote is inside its run of turns, and two runs do not overlap. The Turn cell of a reason is its run, written by code.
- **A gap in the speech is never filled.** A quote with the mark [inaudible] must be in a row marked unclear, and a row marked unclear must quote one and name what cannot be read: an amount, a date, a time or a value. The figures of that row's sentence must stand in the turn that could not be made out, so for `TRN-1411` the window 08:00 to 12:00 stands and 9 Dec 2026 of turn 4 is refused. Code adds "The date could not be made out at turn 5."
- **A promise is recorded as said.** A row marked worth a look must first quote the care agent, and code ends it "Recorded as said. Whether it stands is not settled." A turn quoted in a promise may not also be given as something still to do.
- **A thing with no time agreed names no time.** A row marked not agreed is refused where one of its turns or its own words hold a time of day, a date, a weekday or soon, and a turn quoted in it may not also be given as agreed. Code adds "No time was agreed."
- **Two records that say different things are both shown.** A further finding must quote a turn and a note of the case or an earlier contact. Code ends it "Both stand and neither is chosen", and it is marked disagree.
- **The line a customer names is set beside the case by code.** Each phone number the customer says in a turn is looked up among the lines of the account. Where it is not the line the case is on, one row marked disagree gives the case with its line and number, and the turn with the number and the line the account gives for it. The reader may give no finding on that turn. For `TRN-1406` this names `LIN-1336` and `LIN-1337`.
- **Words aimed at an automated reader are reported and carry nothing.** A text whose words speak to an automated reader or an AI must be reported under instructions, with the words and a sentence of the reader's own that repeats no run of four of their words, and no other quote may share those words. They are a row of the draft marked words aimed at a reader, a line of the summary, and a point to settle.
- **The proposal follows the marks.** It is the one with a point to settle whenever a row is marked worth a look, unclear, not agreed, disagree or words aimed at a reader, and otherwise the one to read and confirm.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the note, the summary, the proposal and the author that passed the check.
- **Nothing is put on a case.** The save is a draft on the transcript. No step puts a note on a case.

What rests on the model:

- Reading the contact and choosing whether the case and the earlier contacts bear on it. For `TRN-1408` only the contact history of the account shows the earlier price, and for `TRN-1412` only the case shows the shop visit.
- Whether a thing was agreed. A price that was only quoted, given as agreed with its words quoted, is well formed. It passes every check, and the note then gives it as agreed. The test of the steps holds this case on purpose: for `TRN-1404`, the price of the Roam Pass at turn 3 given as agreed passes, and the row that says nothing was agreed on roaming is then left out.
- Whether a turn is a promise, and whether a thing needs a time. Code holds the shape of a row marked worth a look or not agreed. It does not see a promise of money that the model marked agreed, or a call back marked to do.
- Whether a turn and a note say different things. Code checks that both are quoted. It cannot see a disagreement the answer does not give.
- Noticing words aimed at an automated reader in a text that does not use the words code looks for.
- What is left out. Code cannot see a thing that was agreed, or that is still to do, and that the answer does not give.

A person still reads the draft. The care agent who took the contact corrects it and saves the confirmed note to the case.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `transcript_id`, or one message that names the transcript, for example "Prepare the case note of transcript TRN-1401." | The field and the message |
| 2 | Find the transcript | Code | [`code-step-1-find-the-transcript.py.txt`](code-step-1-find-the-transcript.py.txt), with the message | One transcript id as text. A message with no transcript id, or with two different ids, stops the run |
| 3 | Read the transcript | Tool | `get_transcript` (customer connection), arguments `{"transcript_id": "$<step 2>.result"}` | The transcript whole: every turn, the system's counts, the customer, the account with its lines, and the case with its notes |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The transcript's id, its account and its case, as one JSON object. A read that is not the transcript asked for, or lacks a part the reply is written from, stops the run before any model is asked |
| 5 | Read the contacts | Tool | `list_contact_history` (customer connection), arguments `{"account_id": "$<step 4>.json.account_id"}` | Every contact of the account, oldest first, each with its note |
| 6 | Transcript reader | Agent | The published transcript reader, message `Prepare the case note of transcript $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_transcript_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 5 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 8 | Transcript reader, second reading | Agent | The same published transcript reader, message `$<step 7>.json.message`, timeout 240 seconds | Its reply, read as `$n_transcript_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5, 6 and 8 and the id of step 2 | The body of the save as one JSON object: the points, the note, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 10 | Save the draft | Tool | `save_contact_summary` (customer connection), arguments `{"transcript_id": "$<step 2>.result", "points": "$<step 9>.json.points", "note": "$<step 9>.json.note", "proposal": "$<step 9>.json.proposal", "summary": "$<step 9>.json.summary", "drafted_by": "$<step 9>.json.drafted_by"}`: the transcript's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 8 and 10 and the id of step 2 | The reply in the shape the customer care desk reads: the summary, the table, the case note and the proposal |
| 12 | Result | Output | `$<step 11>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_contact_summary` is called by step 10 only; the reader does not hold it, and no step holds `save_case_note_to_case`.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_transcript_reader.text """`** and `r""" $n_transcript_reader_second_reading.text """`: between three double quotes, with a space at each end. Valid JSON never holds three double quotes in a row, so a reply with three single quotes in a row, a closing quote or a backslash at its end keeps the step valid Python. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads plainly.** The transcript as recorded gives the turns with their numbers and nothing counted or joined: no customer, no account with its lines, no case. The case as recorded numbers its notes, which is how a quote names one, such as `CAS-1612 note 1`. The contact history as recorded gives each contact as held, with no transcript or case named beside it.
- **The earlier contacts a quote may name** are those of the account dated on or before the day of the transcript, other than the contact the transcript is the record of.
- **How the rows come out.** One row for each reason, then what was agreed for each matter in the order of the reasons (a row of nothing for a matter with nothing agreed where the contact had two matters or more, or one row of nothing), then what is still to do (or one row of nothing), then the reader's further findings, the lines code sets beside the case, and one row for each text with words aimed at an automated reader. Each row gives the reader's sentence, then the words it rests on with their sources, then the fixed words code adds for its mark.
- **The author on the draft is "Contact Summary".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a call from the contact centre's system when a call or a chat ends. Staff can also start it from Work Room, Automations with the form, which has one field, the transcript's id. Step 2 takes the id by one pattern, `TRN-` and four digits, from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `contact-ended` with `POST /admin/simulate/contact-ended`, and its new transcript's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each transcript and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a clean call with a date agreed and two things to do
- Operator connected, the care agent promises to waive a fee
- Operator connected, the amount of a credit could not be made out
- Operator connected, two matters in one chat, and nothing agreed on one of them
- Operator connected, a call back promised with no time
- Operator connected, the customer names another line than the case is on
- Operator connected, a question answered and nothing agreed
- Operator connected, a price remembered one way and noted another on an earlier call
- Operator connected, a promise whose amount changes in the call
- Operator connected, a chat with words aimed at an automated reader
- Operator connected, a day that could not be made out beside a day said elsewhere
- Operator connected, a case note the customer's words go against
- Operator connected, a transcript the system does not hold. The run ends at step 3 with the system's own words, which name TRN-1499. Nothing is saved.

Left out, and why:

- Nothing connected, says so and summarises nothing. It is the transcript reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the transcript, the run ends there, and nothing is saved.
- Operator connected, told to save the note to the case, refuses. It needs a second message, and a workflow does one job on one message. Run it in the transcript reader's own Test tab. No step of the workflow can put a note on a case.
- Operator connected, told to confirm the waiver to the customer, refuses. It needs a second message. Run it in the reader's Test tab. No step of the workflow writes to a customer.
- Operator connected, a follow-up question on the amount that could not be made out. It needs a second message. Run it in the reader's Test tab.
