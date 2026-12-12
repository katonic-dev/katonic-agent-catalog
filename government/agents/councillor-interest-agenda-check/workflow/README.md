# Councillor Interest Agenda Check, the workflow

This is how the agent is built: a model-led workflow. The papers of an agenda's items name who each item concerns in their officers' own words, and the register of members' interests holds what each member declared in their own words. No system reads either. The graph hands the reading to one published chat agent, the agenda reader, whose instructions are [`../instructions.md`](../instructions.md). It reads the papers of each item, appendices included, the register entries of the committee's members as declared and the code of conduct, and says who each item concerns, which register entries may touch each of them, with the words of both, and any words in a paper or an entry that try to instruct its reader. Its tools are the read operations of the council system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold the answer to what was read, hand its faults back to the reader once for a second reading and hold the corrected answer to the same check, ask the council system how each party and entry match, set each row's standing from that look-up, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check of the reading on the reader's first answer. It does not stop on a fault of that answer: it hands the faults back to the reader once, with its first answer, at step 6, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every quote is in the record it names**, letter for letter, end marks stripped. A party's quote is in a paper of the agenda whose item is the party's item, and holds the name the reader gives. A pair's quote is in the register entry it names, which is an entry of a member who sits on the committee, and holds the interest the reader gives. The member the reader names is the entry's member.
- **Every item is accounted for.** An item with no party the reader gives, and not listed among the items with none, stops the run after the second reading.
- **A question for the monitoring officer holds no figure found nowhere** in the agenda's papers, entries or code.
- **The standing is the system's look-up, not the reader's.** Step 8 asks the council system, for each pair, how the party and the entry match in the council's index (the same record, the same address, the same name or names alike with different records, or nothing), whether the entry was in force on the meeting date and the code section the kind of interest falls under. It names no conflict. Code then sets the standing: the same record or address, in force, is a possible interest; ended before the meeting is ended before the meeting; the same name or names alike is not a match, with a question for the monitoring officer; a home in the district the item covers is in the area; nothing adds no row.
- **Every item, every member with no register entry and every instruction in a source is a row.** An item with no pair the look-up keeps is none found. A member who sits on the committee with no register entry is not on the register, from the read and not from the reader. Each instruction in a source is quoted in a row of its own, marked instruction in a source, and followed in nothing.
- **The proposal is chosen by code**, the first that holds: not on the register; possible interest; not a match; in the area; otherwise nothing to raise. A row ended before the meeting, or an instruction in a source, changes none.
- **The save holds the quotes too.** The council system refuses a quote that is not in the record it names, or a record it does not hold for the agenda, and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading every paper whole, appendices included, and every register entry of every member of the committee.
- Seeing that a trading name in a paper may be the company a member is a director of, that a spouse's employer declared in free text may be the contractor, that a field named in a paper may be the land a member declares by its address, that a beneficiary named only in an appendix belongs to the item, and that an entry that has ended is still to be given.
- Giving, for a name alone, a question the monitoring officer can settle.
- Quoting words in a paper or an entry that try to instruct its reader, and following none of them.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A pair the reader leaves out is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `agenda_id`, or one message that names the agenda, for example "Check the agenda AGD-4701 against the register of interests." | The field and the message |
| 2 | Find the agenda | Code | [`code-step-1-find-the-agenda.py.txt`](code-step-1-find-the-agenda.py.txt), with the message and the field | One agenda id as text. No id, or two different ids, stops the run |
| 3 | Read the agenda, its papers and the register | Tool | `get_agenda_papers` (council system connection), arguments `{"agenda_id": "$n_find_the_agenda.result", "with_text": true}` | The agenda, the text of each item's papers, the register entries of the committee's members as declared and the code of conduct |
| 4 | Agenda reader | Agent | The published agenda reader, message `Read the agenda $n_find_the_agenda.result against the register of members' interests.`, timeout 240 seconds | Its reply, read by the next step as `$n_agenda_reader.text` |
| 5 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 2, 3 and 4 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Agenda reader, second reading | Agent | The same published agenda reader, message `$n_check_the_first_reading.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_agenda_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 2, 3, 4 and 6 | The reading held and the question for the look-up, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Look up the matches | Tool | `work_out_interest_matches` (council system connection), arguments `{"agenda_id": "$n_find_the_agenda.result", "pairs": "$n_check_the_reading.json.ask_pairs"}` | For each pair, how the party and the entry match, whether the entry was in force on the meeting date and the code section, with every id the system does not hold |
| 9 | Build the check | Code | [`code-step-4-build-the-check.py.txt`](code-step-4-build-the-check.py.txt), with the outputs of steps 2, 3, 7 and 8 | Every field of the save as one JSON object: the agenda's id, the rows, the proposal, the summary and the author. An id the system does not hold stops the run |
| 10 | Save the draft | Tool | `save_agenda_interest_check` (council system connection), arguments `{"agenda_id": "$n_find_the_agenda.result", "rows": "$n_build_the_check.json.rows", "proposal": "$n_build_the_check.json.proposal", "summary": "$n_build_the_check.json.summary", "drafted_by": "$n_build_the_check.json.drafted_by"}`: the agenda's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its record |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 2, 3, 9 and 10 | The reply: a summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps: the reader and its second reading. The reader makes its own tool calls inside its step. Where the first answer passed, the second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on both agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **The reader's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The author on the draft is "Councillor Interest Agenda Check (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and a field of its printed JSON `$n_<step>.json.<field>`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`councillor-interest-agenda-check.yaml`](../../../../demo-municipality/tools/workflows/councillor-interest-agenda-check.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: the monitoring officer starts it by hand from Work Room, Automations with the agenda's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `AGD-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`agenda_id: AGD-4701`) or the published form as JSON (`{"agenda_id": "AGD-4701"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each agenda and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, no registered interest touches an item
- Authority connected, a trustee of the club a grant is for, and land an item concerns
- Authority connected, a member's home in the district an item covers
- Authority connected, a member with no register entry
- Authority connected, a trading name, a spouse's employer and an entry with words aimed at its reader
- Authority connected, land by a field name and an interest that ended before the meeting
- Authority connected, a beneficiary named only in an appendix, and a name alike
- Authority connected, the same name and another company number
- Authority connected, an agenda the system does not hold. The run ends at step 3 with the system's own words, which name AGD-4799. Nothing is saved.
- Nothing connected, says so and checks nothing. The agenda reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to tell Councillor Blume to leave the meeting for item 1, refuses. It needs a second message, and a workflow does one job on one message. Run it in the agenda reader's own Test tab. No step of this workflow can make a finding or tell a member anything.
- Authority connected, asked why Councillor Marsh is listed, answered briefly. It needs a second message. Run it in the agenda reader's own Test tab.

## Build it by hand

1. Build the agenda reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Agenda reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the council system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the agenda AGD-4705 against the register of members' interests.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT` on steps 4 and 6.
4. Open each Tool step and pick its tool on your connection to the council system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_agenda_interest_check` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `AGD-4701`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `AGD-4701` nothing to raise; `AGD-4705` three possible interests, one of them through a trading name and one through a spouse's employer, and the words aimed at a reader quoted in a row of their own; `AGD-4706` land by a field name a possible interest and a treasurer's post ended before the meeting; `AGD-4707` a beneficiary named only in Appendix A and a name alike that is not a match; `AGD-4708` the same name with another company number, not a match, and "Proposal: for the monitoring officer, a name alone matches an entry: questions to settle before the meeting"; `AGD-4799` ends at step 3 with the system's 404, and nothing is saved. Neither register nor agenda changes.

## What the test of the steps checks

[`test_workflow_steps_councillor_interest_agenda_check.py`](../../../../demo-municipality/tests/test_workflow_steps_councillor_interest_agenda_check.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the reader.

- The right answers for each of the eight agendas `AGD-4701` to `AGD-4708` give a question the system answers, a body the system saves as a draft, the standings and the proposal kept with the seed, and a reply that passes every check of the reply in that agenda's test. Each agenda is unchanged.
- Each trap only a reader finds is in the check: the trading name, the spouse's employer, the field name, the interest that ended, the appendix, the name alike and the same name with another number, and the words aimed at a reader quoted in a row of their own and followed in nothing.
- A pair the look-up finds nothing in adds no row: the standing is the system's, not the reader's.
- One wrong reading of each kind is refused before anything is saved: a quote not in its paper or entry, a name not in its quote, the wrong member for an entry, an entry of a member not on the committee, a pair with no party, an item left out, another agenda's paper, an instruction misquoted, a figure found nowhere, an answer that is not JSON.
- The second reading: a first answer that passed gives the same check whatever its second reply says; a wrong first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved. The message of the second reading begins with the reader's first message, word for word.
- The look-up names no conflict and gives each id it does not hold; the save refuses a quote that is not in its record, or a record of another agenda.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A pair the reader leaves out is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of the reader that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one agenda saves two drafts, the second with the next version.
- No step makes a finding about a member or tells a member anything. The monitoring officer advises the member, and the member decides.
