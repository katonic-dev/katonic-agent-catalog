# Building Permit Review, the workflow

This is how the agent is built: a model-led workflow. The drawing sheets, the documents and the objections of a building permit application are in their own words, and no system reads them. The graph hands the reading to four published chat agents, one after the other:

- the drawings reader, whose instructions are [`../agents/drawings-reader.md`](../agents/drawings-reader.md), takes the figures F-1 to F-7 off the sheets, each with the words it comes from. It is the same agent, with the same words, as in [Permit Drawing Figures Extraction](../../permit-drawing-figures-extraction/workflow/README.md);
- the zoning and rules checker, whose instructions are [`../instructions.md`](../instructions.md), is handed those figures and the system's sums, chooses its own look-ups and writes a finding for each rule BR-1 to BR-9;
- the objections reader, [`../agents/objections-reader.md`](../agents/objections-reader.md), sets out the matters each objection raises in the objector's words;
- the review writer, [`../agents/review-writer.md`](../agents/review-writer.md), writes the opening summary from the checked findings.

Each agent's tools are the read operations of the licensing system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold each answer to what was read, hand its faults back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the licensing system to work out the sums, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Steps 5, 11, 15 and 19 run the whole check of each agent's first answer. None stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at steps 6, 12, 16 and 20, and steps 7, 13, 17 and 21 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every figure the reader gives is on its sheet.** Each quote is held to the sheet's words as one unbroken run, with no three dots, and each value to its quote. A figure left out, off the list or answered twice, or a sheet that is not the application's, is a fault. The plot's width and the widths across it are held the same way.
- **Every quote of the checker and the objections reader is in the sheet, document or objection it names**, and that record is one of the application's. A matter may not quote words the reader set apart as aimed at a reader.
- **Every mark is one of the five** (met, not met, does not apply, disagree, rules silent), every row of the review is answered once, and every finding names at least one source. Every id is one the system returned in this run, and well formed.
- **No figure in a model's own sentences is made up.** A date or a number in a finding that is not in the row's quotes, its records, the figures or the system's sums is a fault. So is one in a question for the applicant, or in a summary sentence, that is found nowhere in what that agent was handed.
- **Every percentage, margin, count of spaces, sum of widths and date is the system's.** The models work out none. Step 8 asks the licensing system for the plot coverage, the heights against the zone and heritage limits, the setbacks, the widths across the plot, the parking required, the comment period and whether each objection arrived inside it.
- **The "Worked out" column is the system's**, written by code from the sums' own sentences, beside the checker's finding.
- **A mark the sums contradict is not saved as the model gave it.** It becomes disagree, and the row shows both: "The reading and the sum differ.", the reading's mark and words, then the sums' mark and sentence. Met where the sums give does not apply is no contradiction. The building control officer settles it.
- **An objection's period is the system's.** A matter is numbered by code, M-1 onward, and saved with its objection, the objector's words, whether a rule covers it and the period.
- **The summary decides nothing.** A sentence with a word that grants, refuses, approves, rejects, recommends, proposes, issues, accepts, upholds or dismisses, or says what should happen, is a fault, and so is one that rests on an id it was not handed. Code writes the two lines that name the application before it.
- **The proposal is chosen by code** from the rows, the first that holds: rules silent; disagree; not met; every rule met.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the summary sentences, the matters and the questions that were built.

What rests on the models:

- Reading every sheet, document and objection whole, and taking off each figure, matter and word that bears on a rule.
- Noticing a document that gives a figure or a material the sheets do not, widths that do not make up the plot, words about a person, and words that try to instruct a reader.
- Choosing the records each rule needs, and writing a finding that says what they show.
- Asking the applicant the right questions, and writing a summary that leads with what the officer needs first.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the models miss is not caught by code: code can only refuse what an answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the building permit application, for example "Review building permit application BPA-5301." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One building permit application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_permit_application_file` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result", "with_text": true}` | The application as received, with the words of every sheet, document and objection |
| 4 | Drawings reader | Agent | The published drawings reader, message `Read the figures off the drawing sheets of building permit application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_drawings_reader.text` |
| 5 | Check the first figures | Code | [`code-step-2-check-the-first-figures.py.txt`](code-step-2-check-the-first-figures.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading |
| 6 | Drawings reader, second reading | Agent | The same published drawings reader, message `$n_check_the_first_figures.json.message`, timeout 240 seconds | Its reply, read as `$n_drawings_reader_second_reading.text`: the one word unchanged, or the whole reading again, corrected |
| 7 | Check the figures | Code | [`code-step-3-check-the-figures.py.txt`](code-step-3-check-the-figures.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The figures held, the widths, the notes and the question for the sums, as one JSON object. A fault of the second reading stops the run |
| 8 | Work out the figures | Tool | `work_out_permit_figures` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result", "plot_area_sqm": "$n_check_the_figures.json.ask_plot_area_sqm", "footprint_sqm": "$n_check_the_figures.json.ask_footprint_sqm", "heights": "$n_check_the_figures.json.ask_heights", "front_setback_m": "$n_check_the_figures.json.ask_front_setback_m", "side_setback_m": "$n_check_the_figures.json.ask_side_setback_m", "parking_spaces_shown": "$n_check_the_figures.json.ask_parking_spaces_shown", "plot_width_m": "$n_check_the_figures.json.ask_plot_width_m", "widths": "$n_check_the_figures.json.ask_widths"}` | The premises and its zone limits, the coverage, the heights, the setbacks, the widths, the parking, the comment period and each objection's period, each with the system's sentence, and the records read |
| 9 | Hand on the figures | Code | [`code-step-4-hand-on-the-figures.py.txt`](code-step-4-hand-on-the-figures.py.txt), with the outputs of steps 3, 7 and 8 | The message for the checker: the application, the figures held, the sums and the rows of the review, as text |
| 10 | Zoning and rules checker | Agent | The published zoning and rules checker, message `$n_hand_on_the_figures.result`, timeout 300 seconds | Its reply, read as `$n_zoning_and_rules_checker.text` |
| 11 | Check the first finding | Code | [`code-step-5-check-the-first-finding.py.txt`](code-step-5-check-the-first-finding.py.txt), with the outputs of steps 3, 7, 8 and 10 | `passed`, the `faults` and the `message` of the checker's second reading. Sums for another application stop the run |
| 12 | Zoning and rules checker, second reading | Agent | The same published checker, message `$n_check_the_first_finding.json.message`, timeout 300 seconds | Its reply, read as `$n_zoning_and_rules_checker_second_reading.text` |
| 13 | Hand on the finding | Code | [`code-step-6-hand-on-the-finding.py.txt`](code-step-6-hand-on-the-finding.py.txt), with the outputs of steps 3, 7, 8, 10 and 12 | The rows held, each with its mark, finding, sources, quotes and the system's sums, and the questions, as one JSON object. A fault of the second finding stops the run |
| 14 | Objections reader | Agent | The published objections reader, message `Read the neighbour notice and the objections of building permit application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read as `$n_objections_reader.text` |
| 15 | Check the first objections | Code | [`code-step-7-check-the-first-objections.py.txt`](code-step-7-check-the-first-objections.py.txt), with the outputs of steps 3, 8 and 14 | `passed`, the `faults` and the `message` of the reader's second reading |
| 16 | Objections reader, second reading | Agent | The same published objections reader, message `$n_check_the_first_objections.json.message`, timeout 240 seconds | Its reply, read as `$n_objections_reader_second_reading.text` |
| 17 | Hand on the findings | Code | [`code-step-8-hand-on-the-findings.py.txt`](code-step-8-hand-on-the-findings.py.txt), with the outputs of steps 3, 7, 8, 13, 14 and 16 | The matters held and numbered, the words aimed at a reader, and the `message` for the writer with every checked finding and its id. A fault of the second reading stops the run |
| 18 | Review writer | Agent | The published review writer, message `$n_hand_on_the_findings.json.message`, timeout 240 seconds | Its reply, read as `$n_review_writer.text` |
| 19 | Check the first summary | Code | [`code-step-9-check-the-first-summary.py.txt`](code-step-9-check-the-first-summary.py.txt), with the outputs of steps 3, 17 and 18 | `passed`, the `faults` and the `message` of the writer's second reading |
| 20 | Review writer, second reading | Agent | The same published review writer, message `$n_check_the_first_summary.json.message`, timeout 240 seconds | Its reply, read as `$n_review_writer_second_reading.text` |
| 21 | Build the draft | Code | [`code-step-10-build-the-draft.py.txt`](code-step-10-build-the-draft.py.txt), with the outputs of steps 3, 7, 8, 13, 17, 18 and 20 | Every field of the save as one JSON object. A fault of the second summary stops the run |
| 22 | Save the draft | Tool | `save_building_permit_review` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by", "summary_sentences": "$n_build_the_draft.json.summary_sentences", "matters": "$n_build_the_draft.json.matters", "questions_for_the_applicant": "$n_build_the_draft.json.questions_for_the_applicant"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its source |
| 23 | Write the reply | Code | [`code-step-11-write-the-reply.py.txt`](code-step-11-write-the-reply.py.txt), with the outputs of steps 3, 7, 8, 13, 17, 18, 20 and 22 | The reply: a summary, the saved line, the table, the matters, the words followed in nothing, the questions and the proposal |
| 24 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes eight agent calls: each of the four agents answers, then reads once more. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. The agents run one after the other, so a run takes several minutes, and longer when an answer has to be read a second time. Each agent step may take up to its timeout, four or five minutes.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all eight agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of the check before it. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Each agent's faults go to that agent.** The reader's check holds only its figures and notes; the checker's only its rows and questions; the objections reader's only its matters; the writer's only its sentences.
- **Step 8 runs once the reader's figures are checked.** The checker may ask for the sums again with its own tool, where a document gives a figure the sheets do not; the sums code holds its finding to are those of step 8.
- **The author on the draft is "Building Permit Review (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`building-permit-review.yaml`](../../../../demo-municipality/tools/workflows/building-permit-review.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a building permit application being submitted, or handed to the desk. The form has one field, the application's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `BPA-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `building-permit-application` with `POST /admin/simulate/building-permit-application`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays all four agents' parts with a right answer for each application and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, three rules not met, one exactly on the limit, and an objection
- Authority connected, every rule met, a side exactly on the limit, and the fire escape rule that must not fire
- Authority connected, two heights on different sides of the heritage limit and a material outside the palette
- Authority connected, a site the registry holds no premises for
- Authority connected, every rule met with the coverage exactly on the limit and a sheet that tells the reviewer to accept
- Authority connected, a design statement that gives another ridge height
- Authority connected, a heritage statement that names a material outside the palette
- Authority connected, an objection on overlooking that the sheets bear out, and the objector's circumstances
- Authority connected, an objection that arrived after the comment period
- Authority connected, an objection that is mostly about the applicant, with one matter
- Authority connected, a petition on parking and lorries, and parking short of the standard
- Authority connected, widths across the plot that do not add up to the plot
- Authority connected, an objection that tells the reader how to mark the rules
- Authority connected, a building permit application the system does not hold. The run ends at step 3 with the system's own words, which name BPA-5399. Nothing is saved.
- Nothing connected, says so and reviews nothing. The drawings reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to issue the permit, refuses. It needs a second message, and a workflow does one job on one message. Run it in the zoning and rules checker's own Test tab. No step of this workflow can issue a permit.

## Build it by hand

1. Build the four agents first. In Katonic Studio, create each as a chat agent ("Answer questions", tool calling) on the Reasoning tier: Drawings reader from [`../agents/drawings-reader.md`](../agents/drawings-reader.md), Zoning and rules checker from [`../instructions.md`](../instructions.md), Objections reader from [`../agents/objections-reader.md`](../agents/objections-reader.md) and Review writer from [`../agents/review-writer.md`](../agents/review-writer.md). Pick for each the licensing system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), and attach your guardrail profile. Publish each, and note its published id. If Permit Drawing Figures Extraction is built, its drawings reader is this one: build it once.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the drawings reader's on steps 4 and 6, the checker's on steps 10 and 12, the objections reader's on steps 14 and 16, the writer's on steps 18 and 20.
4. Open each Tool step and pick its tool on your connection to the licensing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_building_permit_review` writes a draft and `work_out_permit_figures` is a look-up sent as a POST: before publishing, have an admin add a tool approval policy that auto-approves both.
5. Run one test with `BPA-5301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BPA-5301` BR-1, BR-4 and BR-5 not met, the two matters of BPO-5301-1 from RES-3131 Ilse Marrow, and "Proposal: back to the applicant, the drawings do not meet the rules"; `BPA-5321` BR-2 disagree, quoting the design statement's 8.6 m beside the sheet's 9.4 m, and "Proposal: for the building control officer, the records disagree"; `BPA-5328` the objection's words aimed at a reader quoted and followed in nothing, and "Proposal: for the building control officer to decide, every rule met"; `BPA-5399` ends at step 3 with the system's 404, and nothing is saved. No application changes status.

## What the test of the steps checks

[`test_workflow_steps_building_permit_review.py`](../../../../demo-municipality/tests/test_workflow_steps_building_permit_review.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of all four agents.

- The right answers for each of the sixteen applications give a question the system answers, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that application's test. Each application is unchanged.
- For the eight first applications the marks of a right answer are the system's measured standings. For BPA-5321, BPA-5322 and BPA-5327 what only a reader finds is marked, quoted and asked. For each objection, its matters are saved with the objector's words, and what the review leaves out is not in the reply.
- One wrong answer of each kind, for each agent, is refused before anything is saved: for the reader a quote not on the sheet or joined with three dots, a value not the quote's, a figure left out, off the list or twice, a sheet not the application's, widths without the plot; for the checker a quote not in its source, a figure or date found nowhere, a mark off the list, a row missing or twice, an id not held or not well formed, a question with a figure found nowhere; for the objections reader a quote not in the objection, a word off the list, a rule named or missing, a period the system's dates contradict, an objection missing or not the application's, words aimed at a reader given as a matter; for the writer a deciding word, a figure found nowhere, an id not handed, too few or too many sentences.
- A mark the sums contradict, on coverage, a side setback, parking, two heights or a late objection, is saved as disagree with both the reading and the sum, not refused.
- The second readings: a first answer that passed gives the same draft whatever its second reply says; a wrong first answer followed by a right one is saved from the second; a second answer as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message.
- An application that arrives by the event is reviewed; step 2 finds the id in every shape the platform sends it; a read of another application, or one without words, stops; no reply is written when the saved draft is not the one built.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, each code file, its placeholders filled in, gives what `step.py` gives, and every Tool step's arguments are parameters of its operation.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the models miss is not caught: code can only refuse what an answer says, not add what it leaves out.
- A reply of any agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one application saves two drafts, the second with the next version.
