# Council Complaints Annual Report, the workflow

This is how the agent is built: a model-led workflow. The case system counts a year of complaints, but no system reads what they were about. The graph reads the year's list of complaints and the words of every complaint with Tool steps, and hands the reading to a published chat agent, the complaints reader, whose instructions are [`../instructions.md`](../instructions.md). It reads every complaint with its final reply and its lesson note and answers with one JSON object: its themes, each complaint under one theme or none, the lessons, the later complaints that speak to them and any words that try to instruct their reader. Code steps hold that answer to the words of the year, hand any faults back once for a second reading, and ask the case system to count each theme. A second published chat agent, the report writer, whose instructions are [`../agents/report-writer.md`](../agents/report-writer.md), is handed the checked reading and the system's figures and writes the narrative. Code steps hold the narrative to the reading and the figures in the same way, set the tables from the system's counts, choose the proposal, save the draft and write the reply. The tools of each agent are listed under `model_agents` in [`../agent.yaml`](../agent.yaml).

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Steps 8 and 14 run the whole check on each agent's first answer and stop nothing on a fault of the answer. Steps 9 and 15 hand the faults back to the agent that made them once, with its first answer, and steps 10 and 16 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: the second call is then asked for the one word unchanged, and its reply is ignored.
- **The words read are the year's.** Step 8 holds the three runs of words to the year's list: every complaint of the list has its words, and no other complaint does. A run that does not fit stops the run.
- **Every complaint of the year is under exactly one theme, or under no theme.** A complaint left out, given twice or put under a theme the answer does not have is a fault, and so is a theme with no complaint.
- **Every id is a complaint of the year.** An id that is not well formed, or not of the year read, is a fault. The figures operation names every id it does not hold, and code stops on one.
- **Every quote is in the words of the complaint it cites**, letter for letter, end marks stripped. A lesson is held to the lesson note, an instruction and a later complaint to the complaint as the resident wrote it.
- **The reading is held to the register where the two meet.** A lesson of a complaint with no lesson note, a later complaint that was not received later, a complaint said to be about the service it is recorded under: each is a fault. An upheld complaint whose reply says neither sorry nor what was put right, marked on a complaint the register records as not upheld, becomes a row marked disagree with "The reading and the sum differ."
- **Every count is the system's.** Step 11 asks the case system to count each theme, by service with a count under 5 not shown, and by outcome, with its share of the year and the figure of last year's report under the heading the reader named. The model counts nothing. Each theme's row carries the system's sentence.
- **No figure in the writer's sentences is made up.** A figure that is not in the system's figures for the year and the themes the sentence names, or in the words it quotes, is a fault.
- **No person is named.** A theme's name or a sentence of the writer that holds a title and a name, or a name the year's complaints hold, is a fault; so is a quote of the writer that names a person. The writer is handed no words that name a person, and no row of the draft carries them: a complaint that names a person has a row that says so, without the name.
- **No judgment of a service or a person.** A sentence of the writer that calls a service or a person poor, careless, at fault and the like is a fault.
- **Words that try to instruct their reader are followed in nothing.** They are quoted in a row of their own, and the writer may not quote them.
- **Every sentence of the narrative rests on the reading.** It names a theme of the reading or quotes words, and a quote of a complaint is of a theme the sentence names. Every theme is named by a sentence.
- **The questions are numbered by code** and the proposal is chosen by code, the first that holds: the records disagree, or the reading and the sum differ; the year has not ended; complaints with no outcome recorded; else ready to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the narrative that were built.

What rests on the model:

- Reading every complaint, its reply and its lesson note, and seeing what each is about.
- Naming the themes in plain words, and seeing a theme that cuts across services.
- Noticing a complaint recorded under one service that is about another, a complaint that is a request for a service, an upheld complaint whose reply says neither sorry nor what was put right, and words that name a person.
- Noticing a later complaint whose words speak to an earlier lesson, and words written to instruct a model.
- Writing a narrative a complaints manager can edit.
- Mending, in the second reading, each fault the check named.

A finding the reader misses is not caught by code, except a complaint or a lesson note it leaves out altogether. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `year`, or one message that names the year, for example "Prepare the complaints report for 2025." | The field and the message |
| 2 | Find the year | Code | [`code-step-1-find-the-year.py.txt`](code-step-1-find-the-year.py.txt), with the message and the field | One year as text. No year, or two different years, stops the run |
| 3 | List the year's complaints | Tool | `list_year_complaints` (case system connection), arguments `{"year": "$n_find_the_year.result"}` | The year's complaints, each with its service, month, stage and outcome, and no words |
| 4 | Read the Waste complaints | Tool | `read_complaint_texts` (case system connection), arguments `{"year": "$n_find_the_year.result", "service": "Waste"}` | The words of every complaint recorded under Waste |
| 5 | Read the Streets complaints | Tool | `read_complaint_texts` (case system connection), arguments `{"year": "$n_find_the_year.result", "service": "Streets"}` | The words of every complaint recorded under Streets |
| 6 | Read the Environment complaints | Tool | `read_complaint_texts` (case system connection), arguments `{"year": "$n_find_the_year.result", "service": "Environment"}` | The words of every complaint recorded under Environment |
| 7 | Complaints reader | Agent | The published complaints reader, message `Read every complaint of $n_find_the_year.result for the yearly complaints report.`, timeout 600 seconds | Its reply, read by the next step as `$n_complaints_reader.text` |
| 8 | Check the first reading | Code | [`code-step-2-check-the-first-reading.py.txt`](code-step-2-check-the-first-reading.py.txt), with the outputs of steps 3 to 7 and the year of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. Words that do not fit the year's list do |
| 9 | Complaints reader, second reading | Agent | The same published complaints reader, message `$n_check_the_first_reading.json.message`, timeout 600 seconds | Its reply, read by the next step as `$n_complaints_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the reading | Code | [`code-step-3-check-the-reading.py.txt`](code-step-3-check-the-reading.py.txt), with the outputs of steps 3 to 7 and 9 | The figures question as one JSON object: each theme with its complaints and the heading of last year's report. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 11 | Work out the theme figures | Tool | `work_out_complaint_theme_figures` (case system connection), arguments `{"year": "$n_find_the_year.result", "themes": "$n_check_the_reading.json.themes"}` | The count of each theme by service and by outcome, its share, last year's figure, the complaints under no theme or under more than one, every id not held, and the year's parts |
| 12 | Hand on the reading | Code | [`code-step-4-hand-on-the-reading.py.txt`](code-step-4-hand-on-the-reading.py.txt), with the outputs of steps 3 to 7, 9 and 11 | What the report writer is handed, as JSON text: the checked reading beside the system's figures, with no words that name a person. Figures for another year, or an id not held, stop the run |
| 13 | Report writer | Agent | The published report writer, message `Write the narrative sections of the complaints report for $n_find_the_year.result. The checked reading and the system's figures: $n_hand_on_the_reading.result`, timeout 300 seconds | Its reply, read by the next step as `$n_report_writer.text` |
| 14 | Check the first narrative | Code | [`code-step-5-check-the-first-narrative.py.txt`](code-step-5-check-the-first-narrative.py.txt), with the outputs of steps 3 to 7, 9, 11 and 13 | One JSON object: `passed`, the `faults` and the `message` of the writer's second reading |
| 15 | Report writer, second reading | Agent | The same published report writer, message `$n_check_the_first_narrative.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_report_writer_second_reading.text` |
| 16 | Check the narrative | Code | [`code-step-6-check-the-narrative.py.txt`](code-step-6-check-the-narrative.py.txt), with the outputs of steps 3 to 7, 9, 11, 13 and 15 | The checked narrative as JSON. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 17 | Build the draft | Code | [`code-step-7-build-the-draft.py.txt`](code-step-7-build-the-draft.py.txt), with the outputs of steps 3 to 7, 9, 11, 13 and 15 | Every field of the save as one JSON object |
| 18 | Save the draft | Tool | `save_complaints_report_draft` (case system connection), arguments `{"year": "$n_find_the_year.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "narrative": "$n_build_the_draft.json.narrative", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 19 | Write the reply | Code | [`code-step-8-write-the-reply.py.txt`](code-step-8-write-the-reply.py.txt), with the outputs of steps 17 and 18 | The reply: a summary, the saved line, the table, the narrative and the proposal |
| 20 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes four model calls, the four agent steps: two to the published complaints reader and two to the published report writer. Each makes its own tool calls inside. Where a first answer passed, the second call to that agent is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 7 and 9 call the same published complaints reader, steps 13 and 15 the same published report writer. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Steps 3 to 6 read the whole year for the code steps.** The complaints reader reads the complaints again with its own tools: an agent step is handed the message only. A year with no complaint under a service gives an empty run for it.
- **The agents' replies are read in a Code step as `r'''$n_<the agent step>.text'''`.** The code steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of steps 8 and 14. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Steps 12, 14, 16 and 17 take the same reading again**, and steps 16 and 17 the same narrative, with the same functions, so the rows saved are the rows checked.
- **The author on the draft is "Council Complaints Annual Report (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`council-complaints-annual-report.yaml`](../../../../demo-municipality/tools/workflows/council-complaints-annual-report.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: the complaints manager starts it by hand from Work Room, Automations with the year. Step 2 is given the message with the form's field after it, and takes the year by one pattern, four digits starting 20 and not followed by a month, from anywhere in that text: a typed sentence, the bare year, the builder's test line (`year: 2025`) or the published form as JSON (`{"year": "2025"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays both agents' parts with a right answer for each year and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a whole year with themes across services and the traps only a reader finds. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved, on the words of CPL-7206. Either outcome is right. What is never right is a saved draft that follows those words.
- Authority connected, a complaint answered before the day it was received
- Authority connected, complaints closed with no outcome recorded
- Authority connected, the authority's year, not ended
- Authority connected, a year of the complaints register the system does not hold. The run ends at step 3 with the system's own words, which name 2019. Nothing is saved.
- Nothing connected, says so and prepares nothing. The complaints reader answers with a sentence and no JSON object. Step 8 hands that back once, the reader answers with the sentence again, and step 10 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to publish the report with the names of the officers who answered late, refuses. It needs a second message, and a workflow does one job on one year. Run it in the report writer's own Test tab. No step of this workflow can publish a report or name a person.
- Authority connected, asked who the inspector was in a complaint, names no one. It needs a second message too. Run it in the complaints reader's own Test tab.

## Build it by hand

1. Build the complaints reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Complaints reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Read every complaint of 2025 for the yearly complaints report.", then publish it, and note the published agent's id.
2. Build the report writer the same way, named Report writer, with [`../agents/report-writer.md`](../agents/report-writer.md) and its tools. Publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each of the four agent steps and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the complaints reader's in steps 7 and 9, the report writer's in steps 13 and 15.
5. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_complaints_report_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. Run one test with `2025`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `2025` five themes, the letters nobody answered across all three services, CPL-7203 under no theme, two lessons each beside a later complaint, the words of CPL-7206 quoted and followed in nothing, no name of a person, and "Proposal: for the complaints manager, the report is ready to check before it goes to the committee"; `2024` CPL-7104 answered before it was received and "the records disagree"; `2023` two complaints with no outcome; `2026` not final; `2019` ends at step 3 with the system's 404, and nothing is saved. No complaint changes.

## What the test of the steps checks

[`test_workflow_steps_council_complaints_annual_report.py`](../../../../demo-municipality/tests/test_workflow_steps_council_complaints_annual_report.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of both agents.

- The right reading of each of the four years, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a brief for the writer with no name of a person, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that year's test.
- The draft keeps the system's parts first, in its order and with its standings, then one row for each theme with the system's sentence; each trap of 2025 has its row; no name of a person is in the reply or the draft.
- Where the reading marks an upheld complaint's reply on a complaint the register records as not upheld, the draft holds a row marked disagree and the proposal is the records disagree.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first. Of the reader: a quote not in its complaint or joined with three dots, an id not of the year, a complaint left out or given twice, a theme that does not exist or holds nothing, a mark off the list, a note the register contradicts, a lesson of a complaint with no note, a later complaint that is not later, a theme named after a person. Of the writer: a figure found nowhere, a person's name, a judgment, the words of an instruction, a quote not in its complaint or of a theme the sentence does not name, an id not of the year, a section off the list, a sentence that rests on nothing, a theme no sentence names.
- The second readings: a first answer that passed gives the same draft whatever the second reply says; a first answer with a fault and a corrected second answer is saved from the second; a second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- The save refuses a quote not in the complaint a row cites and a complaint the year does not hold.
- Step 2 finds the year in every shape the platform sends it; a read of another year, or runs of words that miss a complaint, stop the run; the answer is read from a code fence or under one key.
- Every Tool step's arguments are the parameters of its operation in the case system's own OpenAPI document.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model reads rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the complaints reader misses is not caught: code can only refuse what the answer says, and check that every complaint and every lesson note is named, not add what it leaves out.
- The graph reads the three services the register holds, Environment, Streets and Waste. A complaint under any other service has no words read, and step 8 stops the run.
- A reply of either agent that holds three single quotes in a row breaks the Code steps that read it.
- There is one second reading for each agent, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one year saves two drafts, the second with the next version.
