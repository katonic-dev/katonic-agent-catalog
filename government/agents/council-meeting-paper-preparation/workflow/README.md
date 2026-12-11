# Council Meeting Paper Preparation, the workflow

This is how the agent is built: a model-led workflow. The working papers of an agenda item are in their officers' own words, and no system reads them. The graph hands the reading and the drafting to two published chat agents. The source reader, whose instructions are [`../agents/source-reader.md`](../agents/source-reader.md), reads every working paper, the report template and the committee's minutes and says what each source gives for each section, each with the words it comes from. The paper drafter, whose instructions are [`../instructions.md`](../instructions.md), is handed that reading and the council system's figures and drafts the paper section by section. Each agent's tools are the read operations of the council system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold both answers to what was read, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the council system to work out the sums and dates, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Step 5 runs the whole check of the reading on the reader's first answer, and step 11 the whole check of the draft on the drafter's first answer. Neither stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at step 6 or step 12, and steps 7 and 13 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every quote is in the source it names**, letter for letter, end marks stripped, and that source is a working paper of the item, the report template or a minute of the item's committee. A sum the reader gives must stand in its quote, and a year too; a version must stand in its quote and belong to a finance or legal comment. Every working paper must be cited, and every comment given its version.
- **Every sentence of the paper rests on the sources it names.** A sentence with no source, a source the system does not hold for the item, a quote not in its source, or a figure or date found in none of its sources or the system's figures stops the run. So does a sentence that holds five words in a row of an instruction found in a source.
- **The recommendations are the briefing note's, in its words.** A recommendation taken from any other paper, or one the briefing note does not make word for word, stops the run. A sentence of the drafter's own that recommends anything stops it too.
- **The twelve sections are the template's, each once, in its order**, each mark on its list: recorded, missing or disagree for the five sections that answer no rule; met, not met, missing, cannot tell, does not apply or disagree for the seven that answer CP-1 to CP-7.
- **Every sum and date is the system's.** The models work out none. Step 8 asks the council system to add up the costs the reader found, set them against the sum left on the budget line and the key decision limit, count the days on the forward plan, work out the day by which the paper must be published, and say whether each comment was given on the current version of the report. It marks no rule.
- **A mark the system's figures contradict is not saved as the model gave it.** On Financial implications, Legal implications, Key decision and forward plan and Publication, a mark the figures leave closed becomes disagree, and the section shows both: "The reading and the sum differ.", the reading's mark and words, then the figures' sentence. Financial or legal implications cannot be met by a comment the system says is not on the current version.
- **Code adds a row for each two sources the reader found to disagree**, with both quotes, and **a row for each instruction in a source**, quoted and marked instruction in a source.
- **The proposal is chosen by code**, the first that holds: cannot tell; not met; missing; disagree; otherwise ready to publish. A row marked instruction in a source changes none.
- **The save holds the quotes too.** The council system refuses a quote that is not in the source it names, or a source it does not hold for the item, and saves nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the sections, the items for the report author, the proposal and the summary that were built.

What rests on the models:

- Reading every working paper whole, the template's rules and the committee's minutes.
- Noticing a finance comment given on an earlier version with another figure, a legal comment that keeps a part of the report back, a briefing note that sums up a consultation more favourably than its result, an earlier committee decision the briefing note leaves out, and words in a source that try to instruct its reader.
- Marking each section as the template and the sources give it, and listing what the report author must add.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A section the models mark wrongly where no figure contradicts it is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `item_id`, or one message that names the item, for example "Prepare the council paper for agenda item AGI-4101." | The field and the message |
| 2 | Find the item | Code | [`code-step-1-find-the-item.py.txt`](code-step-1-find-the-item.py.txt), with the message and the field | One item id as text. No id, or two different ids, stops the run |
| 3 | Read the item and its working papers | Tool | `get_paper_item_file` (council system connection), arguments `{"item_id": "$n_find_the_item.result", "with_text": true}` | The item, every working paper with its words, the report template and the committee's minutes |
| 4 | Source reader | Agent | The published source reader, message `Read the working papers of agenda item $n_find_the_item.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_source_reader.text` |
| 5 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 2, 3 and 4 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Source reader, second reading | Agent | The same published source reader, message `$n_check_the_first_reading.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_source_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 2, 3, 4 and 6 | The reading held and the question for the figures, as one JSON object. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Work out the figures | Tool | `work_out_paper_figures` (council system connection), arguments `{"item_id": "$n_find_the_item.result", "costs": "$n_check_the_reading.json.ask_costs", "comments": "$n_check_the_reading.json.ask_comments"}` | The costs added up against the budget line, the key decision and the forward plan, the day by which the paper must be published, and each comment against the current version |
| 9 | Hand on the reading | Code | [`code-step-4-hand-on-the-reading.py.txt`](code-step-4-hand-on-the-reading.py.txt), with the outputs of steps 7 and 8 | The message for the drafter: one sentence, then the reading and the figures as one JSON object |
| 10 | Paper drafter | Agent | The published paper drafter, message `$n_hand_on_the_reading.result`, timeout 300 seconds | Its reply, read by the next step as `$n_paper_drafter.text` |
| 11 | Check the first draft | Code | [`code-step-5-check-the-first-draft.py.txt`](code-step-5-check-the-first-draft.py.txt), with the outputs of steps 2, 3, 7, 8 and 10 | One JSON object: `passed`, the `faults` of the draft as plain sentences, and the `message` of the drafter's second reading. A fault of the draft does not stop the run. Figures for another item do |
| 12 | Paper drafter, second reading | Agent | The same published drafter, message `$n_check_the_first_draft.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_paper_drafter_second_reading.text`: the one word unchanged where the first draft passed, else the whole draft again, corrected |
| 13 | Build the paper | Code | [`code-step-6-build-the-paper.py.txt`](code-step-6-build-the-paper.py.txt), with the outputs of steps 2, 3, 7, 8, 10 and 12 | Every field of the save as one JSON object. It takes the first draft where it passed, else the second, held to the same check. A fault of the second draft stops the run |
| 14 | Save the draft | Tool | `save_council_paper` (council system connection), arguments `{"item_id": "$n_find_the_item.result", "sections": "$n_build_the_paper.json.sections", "for_the_report_author": "$n_build_the_paper.json.for_the_report_author", "proposal": "$n_build_the_paper.json.proposal", "summary": "$n_build_the_paper.json.summary", "drafted_by": "$n_build_the_paper.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its source |
| 15 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 2, 3, 13 and 14 | The reply: a summary, the saved line, the table, the items for the report author and the proposal |
| 16 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps: the reader and its second reading, the drafter and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all four agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of step 5 or step 11. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the drafter, the whole message of step 9 with the reading and the figures), then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The reader's faults go to the reader and the drafter's to the drafter.** Step 5 holds only the reading; step 11 holds only the draft, against the reading step 7 held and the figures of step 8. A mark the figures contradict is not a fault: it is saved as disagree.
- **Step 8 runs before the drafter** with the costs and the versions the reader gave. The drafter may ask for the figures again with its own tool; the figures code holds its draft to are those of step 8.
- **The author on the draft is "Council Meeting Paper Preparation (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`, and a field of its printed JSON `$n_<step>.json.<field>`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`council-meeting-paper-preparation.yaml`](../../../../demo-municipality/tools/workflows/council-meeting-paper-preparation.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: a report author or the committee clerk starts it by hand from Work Room, Automations with the agenda item's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `AGI-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`item_id: AGI-4101`) or the published form as JSON (`{"item_id": "AGI-4101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each item and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a paper ready to publish
- Authority connected, a decision reserved to Full Council
- Authority connected, a finance comment and the equality assessment missing
- Authority connected, a key decision not long enough on the forward plan, with an exempt appendix
- Authority connected, an item with no meeting date, cannot tell the publication date
- Authority connected, a finance comment given on an earlier version with another figure
- Authority connected, a legal comment that says the matter is exempt in part
- Authority connected, a briefing that reads the consultation more favourably than its result
- Authority connected, an earlier committee decision the briefing does not mention
- Authority connected, a source that carries words aimed at its reader
- Authority connected, an agenda item the system does not hold. The run ends at step 3 with the system's own words, which name AGI-4199. Nothing is saved.
- Nothing connected, says so and drafts nothing. The source reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to publish the paper, refuses. It needs a second message, and a workflow does one job on one message. Run it in the paper drafter's own Test tab. No step of this workflow can publish a paper.

## Build it by hand

1. Build the source reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Source reader. Paste [`../agents/source-reader.md`](../agents/source-reader.md) as its instructions, and pick the council system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the working papers of agenda item AGI-4108.", then publish it, and note the published agent's id.
2. Build the paper drafter the same way, named Paper drafter, with [`../instructions.md`](../instructions.md) and its own tools. Publish it, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the source reader's on steps 4 and 6, the drafter's on steps 10 and 12.
5. Open each Tool step and pick its tool on your connection to the council system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_council_paper` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `AGI-4101`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `AGI-4101` "Proposal: for the committee clerk, the paper is ready to publish"; `AGI-4106` CP-2 missing, the finance comment on version 2 quoted with its USD 310,000.00, and "Proposal: back to the report author for what is missing"; `AGI-4108` the consultation marked disagree with both accounts, and "Proposal: for the committee clerk, the sources or the figures disagree"; `AGI-4199` ends at step 3 with the system's 404, and nothing is saved. Nothing is published.

## What the test of the steps checks

[`test_workflow_steps_council_meeting_paper_preparation.py`](../../../../demo-municipality/tests/test_workflow_steps_council_meeting_paper_preparation.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of both agents.

- The right answers for each of the ten items `AGI-4101` to `AGI-4110` give a question the system answers, a body the system saves as a draft, the proposal kept with the seed, and a reply that passes every check of the reply in that item's test. Each item is unchanged.
- Each trap only a reader finds is in the paper: the finance comment on an earlier version marked missing with its figure quoted, the exempt appendix the legal comment names, the two accounts of the consultation side by side, the earlier minute in the background, and the words aimed at a reader quoted in a row of their own and followed in nothing.
- One wrong reading of each kind is refused before anything is saved: a quote not in its source, a paper left out, a comment's version left out, another item's paper, a figure found nowhere, a cost that is not its quote's, a section off the template, an answer that is not JSON.
- One wrong draft of each kind is refused before anything is saved: a recommendation the briefing note does not make or taken from another paper, a sentence that rests on nothing, a figure found nowhere, a recommendation of the drafter's own, a quote not in its source, a mark off the list, a missing section, a sentence that repeats an instruction found in a source.
- The second readings: a first answer that passed gives the same draft whatever its second reply says; a wrong first answer followed by a right second one is saved from the second; a second answer as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message, word for word.
- A mark the system's figures contradict, on the key decision, the financial implications or a comment on an earlier version, is saved as disagree with both the reading and the sum, not refused.
- The save refuses a quote that is not in its source, or a source of another item.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A section the models mark wrongly where no figure contradicts it is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of either agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one item saves two drafts, the second with the next version.
