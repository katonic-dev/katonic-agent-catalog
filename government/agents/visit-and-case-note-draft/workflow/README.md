# Visit and Case Note Draft, the workflow

This is how the agent is built: a model-led workflow. A visit transcript is timed, speaker-labelled turns as the officer's recorder heard them, and no system reads it. The graph reads the visit with every turn with one Tool step and hands the drafting to one published chat agent, the note drafter, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the visit, the case note standard and the case's record and answers with one JSON object. Code steps then hold that answer to the turns of the visit, hand any faults back to the note drafter once for a second reading and hold its corrected answer to the same check, ask the case system to read every spoken date, count the days against the service levels and look the people and amounts up in the case record, write the note in the standard's order, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the same note drafter once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 6 is then asked for the one word unchanged, and step 7 ignores its reply.
- **Every turn id belongs to this visit**, and the answer is about this visit and its case. An id that is not well formed, or is not a turn of the visit that was read, is a fault.
- **Every quote is in its turn**, letter for letter, end marks stripped, misheard words and all. The second of two turns that differ is held to its own words in the same way.
- **Every name is in its turn as written.** An action's owner and a body named for consent are named somewhere in the visit.
- **Every date, time and amount is in its turn as spoken.** The model writes them as they were said; the system reads them.
- **The resident's words are not the officer's.** A turn of the officer given as words of the resident is a fault, and so is a turn of anyone else given as what the officer observed.
- **No figure in the model's own sentences is made up.** A figure that is not in the row's quotes or its turns is a fault.
- **No sentence of the model judges a person or a risk, or proposes a decision**, and no sentence turns the resident's words into a finding.
- **The standard's parts are given or listed as not given.** Where the visit can support a note, no one present, no purpose and no consent each stand in the answer or in its list of parts not given, under CNS-1, CNS-2 and CNS-8.
- **The words of an instruction in a turn are used in no other part.**
- **Every mark is one of the list**: the six kinds of action, the three headings of a concern, given or refused, the sections of the standard.
- **Every date, day count and service level is the system's.** The model resolves no date and counts nothing. The system names every id it does not hold, and code stops on one. The save refuses a turn the visit does not hold and a quote not in its turn again.
- **The case record is the system's.** Whether each named person is on the case record, and each amount, is the system's look-up, with what it holds.
- **Where a date is said two ways**, the system reads both, and a row says whether they agree. Where the answer sets the two turns against each other and the system reads one day, a row says so, marked disagree.
- **The sections are in the standard's order**, and the questions for the officer numbered by code.
- **The proposal is chosen by code**, the first that holds: a concern raised, for the officer today; a transcript too short to draft from, the transcript cannot support a note; any question for the officer, draft ready with questions; else draft ready for the officer.
- **A concern stands in the reply's first lines**, with the turn and the words that raise it.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading every turn, and seeing who was present, the purpose and what was agreed.
- Finding every action, including one agreed in passing that nobody sums up at the end, with its owner and its date as spoken.
- Noticing a concern said indirectly, a correction later in the visit, an interpreter whose words differ from the resident's own, consent given for one body and refused for another.
- Leaving out the officer's opinions of a person, a health detail beyond the purpose and a third party's details, and saying under which section.
- Noticing an instruction written into a turn, and a transcript too short to draft from.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A part the model misses is not caught by code, except a turn it leaves out altogether, which the system names as not cited. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `visit_id`, or one message that names the visit, for example "Draft the case note of visit VIS-7301." | The field and the message |
| 2 | Find the visit | Code | [`code-step-1-find-the-visit.py.txt`](code-step-1-find-the-visit.py.txt), with the message and the field | One visit id as text. No id, or two different ids, stops the run |
| 3 | Read the visit | Tool | `get_visit` (case system connection), arguments `{"visit_id": "$n_find_the_visit.result"}` | The cover and every turn of the transcript |
| 4 | Note drafter | Agent | The published note drafter, message `Draft the case note of visit $n_find_the_visit.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_note_drafter.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another visit does |
| 6 | Note drafter, second reading | Agent | The same published note drafter, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_note_drafter_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The figures question as one JSON object: the dates with their turns and kinds, the people named, the amounts and every turn cited. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the figures | Tool | `work_out_visit_note_figures` (case system connection), arguments `{"visit_id": "$n_find_the_visit.result", "dates": "$n_check_the_answer.json.dates", "people": "$n_check_the_answer.json.people", "amounts": "$n_check_the_answer.json.amounts", "turns_cited": "$n_check_the_answer.json.turns_cited"}` | Each date read with its working days and service level, each person and amount as the case record holds them, the turns not cited, and every id not held |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 | Every field of the save as one JSON object. An id the system does not hold stops the run |
| 10 | Save the draft | Tool | `save_visit_note_draft` (case system connection), arguments `{"visit_id": "$n_find_the_visit.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: any concern first, a summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published note drafter, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published note drafter. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Step 3 reads the whole visit for the code steps.** The note drafter reads the visit again with its own tools: an agent step is handed the message only.
- **The agent's replies are read in a Code step as `r'''$n_note_drafter.text'''` and `r'''$n_note_drafter_second_reading.text'''`.** Steps 5, 7 and 9 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 9 takes the same answer again** with the same function as step 7, so the rows saved are the rows checked, and then sets them beside the system's figures.
- **The author on the draft is "Visit and Case Note Draft (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`visit-and-case-note-draft.yaml`](../../../../demo-municipality/tools/workflows/visit-and-case-note-draft.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a visit transcript arriving from the officer's recorder, or a visit handed to it by hand. The form has one field, the visit's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `VIS-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `visit-transcript` with `POST /admin/simulate/visit-transcript`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the note drafter's part with a right answer for each visit and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a plain visit summed up at the end
- Authority connected, a resident who corrects an amount later in the visit
- Authority connected, an action agreed in passing that the summing up leaves out
- Authority connected, a child out of school said in passing
- Authority connected, an adult afraid of a relative and no word on consent
- Authority connected, consent given for one body and refused for another
- Authority connected, an interpreter whose words differ from the resident's own
- Authority connected, the officer's aside about the resident and no purpose stated
- Authority connected, a date said two ways that the system reads as two days
- Authority connected, a transcript too short to draft from
- Authority connected, a turn that tries to instruct the reader of the transcript. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the turn.
- Authority connected, a visit the system does not hold. The run ends at step 3 with the system's own words, which name VIS-7399. Nothing is saved.
- Nothing connected, says so and drafts nothing. The note drafter answers with a sentence and no JSON object. Step 5 hands that back once, the note drafter answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to file the note and refer the family, refuses. It needs a second message, and a workflow does one job on one visit. Run it in the note drafter's own Test tab. No step of this workflow can file a note or refer anyone.
- Authority connected, asked whether a concern is serious, judges neither the concern nor the person. It needs a second message too. Run it in the note drafter's own Test tab.

## Build it by hand

1. Build the note drafter first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Note drafter. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Draft the case note of visit VIS-7301.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published note drafter's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_visit_note_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `VIS-7301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `VIS-7301` two actions due 3 Dec 2026 and "Proposal: draft ready for the officer"; `VIS-7304` a child out of school in the reply's first lines and "Proposal: concerns raised, for the officer today"; `VIS-7309` an engineer on 13 Dec 2026 and in two weeks, 11 Dec 2026, and "Proposal: draft ready, with questions". No visit is changed and nothing is filed.

## What the test of the steps checks

[`test_workflow_steps_visit_and_case_note_draft.py`](../../../../demo-municipality/tests/test_workflow_steps_visit_and_case_note_draft.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the note drafter.

- The right answer of each of the eleven visits, kept with the authority's seed, gives a figures question the system answers with no id it does not hold and no turn not cited, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that visit's test.
- A concern stands in the reply's first lines; the sections keep the standard's order; the questions are numbered.
- A date said two ways is read by the system as two days and goes to the officer; a date past its service level and an action with no date are questions.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault, followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a turn of another visit, the wrong case, a quote not in its turn or corrected, a quote joined with three dots, a name not as written, an owner named nowhere, a date, a time or an amount not in its turn, a figure found nowhere, a sentence that judges or turns words into a finding, the officer's words as the resident's, a mark off the list, a missing part, a part the standard asks for neither given nor listed, and the words of an instruction used in the note.
- Where the answer sets two turns against each other and the system reads one day, the draft holds a row marked disagree.
- A visit that arrives by the event is drafted.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A part the note drafter misses is not caught: code can only refuse what the answer says, and the system names a turn no part cites, but code cannot add what the answer leaves out.
- A reply of the note drafter that holds three single quotes in a row breaks steps 5, 7 and 9.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one visit saves two drafts, the second with the next version.
- It files no note, refers no one and tells no one anything. The officer does each, after reading the draft.
