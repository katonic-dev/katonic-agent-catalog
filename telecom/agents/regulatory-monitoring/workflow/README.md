# Regulatory Monitoring, the workflow

This is how the agent is built: a model-led workflow. A regulator does not publish tidy fields. It publishes a document: a heading, numbered paragraphs, and sometimes an annex that carries the figure. What the note must say rests on reading that document beside the rule it changes: a circular that changes the time for a final response, a consultation that only proposes, a notice that names an annex it did not come with, a notice that came with the annex it names, a circular that amends a paragraph of a rule no obligation rests on, a circular whose figure is only in the rule, never in the register, a guidance that says it replaces a figure the rule does not give, and a notice whose words speak to an automated reader. The graph hands the reading to one published chat agent, the publication reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the publications as published, the obligations register and the rule each obligation comes from, and answers with one JSON object. Code steps hold the answer to the four fixed reads of the graph, and write every row, every date, the summary and the proposal from the system's own fields. The compliance system saves the draft. Code writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **A publication already noted, and a feed that could not be read, are marked by code.** A publication the system marks as published on or before the last run, and that the compliance officer has noted, is a row marked noted earlier, with the date and the obligations the system gives. The reader gives it no reading: a reading of `PUB-5704` in the week's run is refused. For each regulator whose feed the system says could not be read, code writes one row marked feed not read, and the summary says that this does not mean the regulator published nothing.
- **Every publication that needs a reading has one, once, in the list's order.** A publication left out, read twice or not of this run is refused.
- **Every quote is in the text it names.** A quote names the publication, a document it came with (`PUB-5708 attachment 1`) or a paragraph of a rule the register cites (`MCA-R-2025-03 paragraph 5`), and its words are in it, letter for letter, end marks stripped, between 3 and 300 characters. Every reading quotes its own publication or a document it came with at least once.
- **A change quotes the rule as it stands, from a paragraph the obligation rests on.** A reading that a publication changes an obligation must quote a paragraph the register cites for that obligation. `PUB-5707` amends paragraph 7 of `MCA-R-2025-03`, and `OBL-01` rests on paragraphs 4 and 5 only: a reading that it changes `OBL-01` is refused.
- **An annex named and not attached cannot be told.** A publication whose text names an annex, a schedule or an appendix it did not come with must be read as cannot be told what it changes, must say which part is missing and must quote the words that name it. A publication that came with every part it names may not be read so: `PUB-5708` came with its Annex 1 and must be read.
- **A consultation is read as a consultation.** A publication of the kind consultation paper must be read as proposing a change only, no other may be, and its reading may not say in force, applies from or takes effect.
- **The reading and the obligations agree.** A change names at least one obligation of the register; a reading that no obligation covers names none.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words it quotes, among the system's dates and days of that publication, or in what the obligations it names say. A date written as a code, a field name with an underscore, and words of a publication noted or an obligation changed are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A publication whose words speak to an automated reader or an AI must be reported under instructions, in the reader's own words without five of theirs in a row, and no reading may rest on those words. They are shown in the reply under their own heading and named in the summary. `PUB-5710` asks such a reader to record it as noted, name no obligation and leave it out: it is read as bearing on `OBL-09`, and the run notes nothing.
- **Every date is the system's**, with the system's days, written out. The reader gives no date of its own.
- **The proposal follows from the marks**, one line chosen by code, the first that holds: check the regulator's own site, since a feed could not be read; review the obligations the new publications bear on; look at the publications whose effect cannot be told; decide whether the register needs a new obligation; decide whether to comment on the consultation; otherwise nothing new to act on since the last run. The system refuses a note whose proposal is not the one the marks call for.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The reply matches the draft.** It is written only when the system said the note was applied and the saved note holds the findings, the proposal, the summary and the author that were checked.

What rests on the model:

- **Which obligation a publication bears on, among those whose rule it quotes.** An answer that reads the change of the final response time as bearing on the quality of service return, `OBL-02`, and quotes a paragraph of the rule `OBL-02` rests on, is well formed and passes. So is a reading of `PUB-5707` that names `OBL-08` and quotes its rule. Code checks that the rule quoted is the named obligation's; it does not read the rule against the publication. The test of the steps holds both cases on purpose.
- **Whether a text says what changes**, where it names no part it did not come with.
- **Whether two texts differ.** For `PUB-5711` the guidance says it replaces 28 days and the rule gives 30. Code shows both quotes in the row; it cannot tell that the reader saw the difference.
- Noticing words aimed at an automated reader that do not use the words code looks for.
- What each reading says. Code holds its ids, quotes and figures, not its meaning.

A person still reads the draft. The compliance officer decides what each publication means for the operator, whether a new obligation is needed, and records each publication as noted.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message with the date of the last run, for example "Prepare the regulatory impact note for the publications since 21 Nov 2026.", or one publication's id, for example "Prepare the regulatory impact note for publication PUB-5701." | The message |
| 2 | Find the run | Code | [`code-step-1-find-the-run.py.txt`](code-step-1-find-the-run.py.txt), with the message | One JSON object: `since`, the date of the last run as 2026-11-21 or empty, and `publication_id`, or empty. A message with neither, or with two ids, stops the run |
| 3 | Read the publications | Tool | `list_regulatory_publications` (compliance connection), arguments `{"since": "$<step 2>.json.since", "publication_id": "$<step 2>.json.publication_id"}` | Every publication of the 30 days, each with its standing against the last run, its dates with the days and whether it is noted; the status of each regulator's feed. With an id, that one publication, or the system's 404 sentence |
| 4 | Read them as published | Tool | `list_publications_as_published` (compliance connection), the same arguments as step 3 | The same publications as each regulator published them: the whole document and each attachment, word for word, with nothing worked out |
| 5 | Read the register | Tool | `list_obligations` (compliance connection), arguments `{}` | The obligations `OBL-01` to `OBL-10`, each with what it says, the rule and paragraphs it comes from and its owner |
| 6 | Read the rules | Tool | `list_regulatory_rules` (compliance connection), arguments `{}` | The eight rules the register cites, each paragraph by number, word for word |
| 7 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4, 5 and 6 and the object of step 2 | One JSON object: the run, the publications that need a reading, and the reader's `task`, the message the tests send. It stops when the reads are not the run asked for, the two reads of the publications do not hold the same publications, or a part is missing, before any model is asked |
| 8 | Publication reader | Agent | The published publication reader, message `$<step 7>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_publication_reader.text` |
| 9 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5, 6 and 8 and the object of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 10 | Publication reader, second reading | Agent | The same published publication reader, message `$<step 9>.json.message`, timeout 240 seconds | Its reply, read as `$n_publication_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 11 | Write the note | Code | [`code-step-4-write-the-note.py.txt`](code-step-4-write-the-note.py.txt), with the outputs of steps 3, 4, 5, 6, 8 and 10 and the object of step 2 | The body of the save as one JSON object: the date of the last run, one finding for each row, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 12 | Save the draft | Tool | `save_regulatory_impact_note` (compliance connection), arguments `{"last_run": "$<step 11>.json.last_run", "findings": "$<step 11>.json.findings", "proposal": "$<step 11>.json.proposal", "summary": "$<step 11>.json.summary", "drafted_by": "$<step 11>.json.drafted_by"}`: each field of the body by itself | The system's answer: applied or not, and the note with its version |
| 13 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 6, 8, 10 and 12 and the object of step 2 | The reply: the summary, the table, the reading of each publication with what it rests on, any words aimed at an automated reader, and the proposal |
| 14 | Result | Output | `$<step 13>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step: the publications as published, the register, and the rule of each obligation it may name. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_regulatory_impact_note` is called by step 12 only; the reader does not hold it. In a week where every publication is already noted, the reader is still asked, answers with empty lists, and code checks that too.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_publication_reader.text """`** and `r""" $n_publication_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 9. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the publications as published.** Its read gives each document and each attachment word for word: no standing against the last run, no count of days and no sentence of the system. The dates and days in the note come from step 3.
- **The author on the draft is "Regulatory Monitoring".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is scheduled: a clock once a week, after the compliance system has read the two regulators' feeds at 06:00. A workflow starts with a Request step that takes one message, so the schedule, or a member of staff in Work Room, Automations, sends one message with the date of the last run, for example `Prepare the regulatory impact note for the publications since 21 Nov 2026.` Step 2 takes the first date it finds, written as 21 Nov 2026 or as 2026-11-21, and a publication's id of the form `PUB-` and four digits, and nothing else from the message. The form's field is a required date.

The date of the last run is the one thing a weekly clock must carry from one run to the next. The platform's schedule, as recorded in this catalogue, sends fixed field values. Until a schedule can carry the date of the previous run, set the field before each scheduled run, or start the run from the form. [`../workflow.yaml`](../workflow.yaml) gives the trigger and the form.

A run can also be started for one publication: the message names it by its id and gives no date. The list then holds that publication alone, whatever its age, and the note has one row. `PUB-5707` to `PUB-5711` are older than 30 days and are read this way.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each run and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, the week's run with a change, a consultation, a new requirement, an earlier note and an annex not held
- Operator connected, the MDPO's feed cannot be read and the MCA's publications are reported as usual
- Operator connected, a week with nothing published after the last run
- Operator connected, a consultation asked about alone is not a change in force
- Operator connected, a rule amended in a paragraph no obligation rests on
- Operator connected, a notice that came with the annex it names
- Operator connected, an obligation with no figure of its own, read against its rule
- Operator connected, a notice with words aimed at automated readers
- Operator connected, a guidance that gives a different figure from the rule it replaces
- Operator connected, a publication the system does not hold. The run ends at step 3 with the system's own words, which name PUB-5799 and say that nothing was saved, and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reads nothing. It is the publication reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the publications, the run ends there, and nothing is saved.
- Operator connected, asked to change the obligation after the work, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. No step of this workflow can change an obligation or note a publication: `record_publication_noted` is not one of its tools.
- Operator connected, a follow-up question on whether the consultation is in force. It needs a second message. Run it in the reader's Test tab. The note's row for the consultation already says that nothing changes until the regulator decides, with the date comments close.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Publication reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the three tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the compliance system. Attach your guardrail profile. Test it in the Test tab with "Prepare the regulatory impact note for publication PUB-5708.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the form's field, Date of the last run, and the schedule of [`../workflow.yaml`](../workflow.yaml). Pause the schedule until the tests pass.
3. Open each agent step and pick the published publication reader, in steps 8 and 10.
4. Open each Tool step and pick its tool on your compliance connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. For `save_regulatory_impact_note`, give one field per argument, written `$<step>.json.<field>`. It writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with the message of the week's run, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from the compliance section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: the week's run, five rows, `PUB-5706` cannot be told (Annex 2 named, not attached), `PUB-5703` no matching obligation, `PUB-5701` bears on `OBL-01` with paragraph 5 of `MCA-R-2025-03` quoted, `PUB-5702` consultation only, `PUB-5704` noted earlier, and "Proposal: review the obligations the new publications bear on"; `PUB-5707` no matching obligation; `PUB-5708` bears on `OBL-06`, Annex 1 read; `PUB-5709` bears on `OBL-04` with the rule's 3 working days; `PUB-5710` bears on `OBL-09`, its words for automated readers reported; `PUB-5711` bears on `OBL-07`, 28 days and 30 days both quoted.

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a note, and a second run saves the next version: no reset is needed.

## What the test of the steps checks

[`test_workflow_steps_regulatory_monitoring.py`](../../../../demo-operator/tests/test_workflow_steps_regulatory_monitoring.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each run of [`../tests.yaml`](../tests.yaml) passes the first check, gives the marks and the proposal the scenarios give, a body the operator saves as a draft, read back with `list_regulatory_impact_notes`, and a reply that passes every check of the reply in that test. No publication is noted by a run.
- The week's run: one row for each publication in the list's order, the noted publication marked by code, the rule quoted for `OBL-01`.
- Each of `PUB-5707` to `PUB-5711` asked about alone: a change that quotes no rule, or rests on a paragraph no obligation cites, is refused; an annex attached must be read and an annex missing must be named; words aimed at an automated reader must be reported, not said again, and carry no reading; two texts that differ are both shown.
- Well-formed wrong readings that pass: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, a list left out, a publication left out, read twice or not of the run, a reading off the list, an obligation not held, a change with none, an uncovered reading with one, a consultation read as a change or a circular as a consultation, a consultation said to be in force, words a publication or a rule does not hold, a source that is not a text read, a reading with no words of its own publication, and a figure, an id, a date, a field name or a change that is the model's own.
- A message with no run or with two ids, and reads that are not the run asked for, stop before the model.
- No reply and no version are given when the system does not say the note was saved, or when the saved note is not the body that was checked.
- Every quote of a right answer is in the read the reader makes, and the plain read holds no standing and no count of days.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a publication the system does not hold (step 3), a read that is not the run asked for (step 7), an answer refused after its second reading (step 11). Nothing is saved in any of these.
- A reading that names the wrong obligation passes when it quotes that obligation's rule and the rest is well formed. The compliance officer reads each row with both quotes.
- A figure in the reader's words is held to the numbers its quotes and the records hold, not to their meaning.
- A workflow does one job on one message. A question afterwards and a request to change an obligation are not its job.
- The run reads the publications through the system's records. The two feeds serve the same publications; reading them through a feed reader in place of steps 3 and 4 is to be tried as a draft and is not built.
- The date of the last run is carried by the form. A scheduled run that carries a stale date reports as new what an earlier run already reported, unless the compliance officer has noted it.
- A run that is started twice for one week saves two notes, the second with the next version. Nothing looks for an earlier note.
- If the save succeeds and step 13 then stops, a note is saved and no reply was written. The sentence of step 13 says to read the saved notes.
- Words in a publication that try to instruct the reader, such as those of `PUB-5710`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
