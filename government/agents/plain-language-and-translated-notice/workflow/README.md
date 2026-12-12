# Plain-Language and Translated Notice, the workflow

This is how the agent is built: a model-led workflow. A notice the authority is about to send is written in the words of its letter template, and no system rewrites it in plain words or in the resident's language. The graph reads the notice with every paragraph with one Tool step, asks the case system for the notice's dates, amounts, the resident's language on record and the notice's reading measures with a second, and hands the writing to one published chat agent, the notice writer, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the notice, the plain-language standard and the language on record and answers with one JSON object: the plain version, the translation and the table of facts. Code steps then hold that answer to the notice and to the system's figures, hand any faults back to the notice writer once for a second reading and hold its corrected answer to the same check, ask the case system to measure the two versions, write the table, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same notice writer once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and step 8 ignores its reply.
- **Every paragraph id belongs to this notice**, and the answer is about this notice and its resident. An id that is not well formed, or is not a paragraph of the notice that was read, is a fault.
- **Every quote of the notice is in its paragraph**, letter for letter, end marks stripped.
- **Every row's words of a version are in that version**, letter for letter. A row gives words of the plain version only where a plain version is written, and words of the translation only where a translation is written.
- **The language is the one on record.** A translation is written where the language on record is not English, and none where it is English or no language is on record.
- **No figure is added and none is left out.** Every figure of each version is a figure of the notice, or a figure of a written form the case system gives for that version's language. Every figure of the notice is in each version, as written or in such a form.
- **Every date and amount stands in each version in a form the system gives.** In the plain version as the notice writes it; in the translation in one of the system's forms for its language.
- **Every reference of the notice is in each version, and no other.**
- **A row's figures are its own.** A figure in a row's words of a version is in the row's words of the notice, or in a written form of a date or an amount those words hold. Two amounts swapped between rows are refused.
- **Every fact of the notice has a row.** Each date, each amount and each reference the notice writes is held by a row's words of the notice, each paragraph under the heading What you must do or Your right of appeal is cited by a row of a duty, a deadline or a right, and every other paragraph is cited by a row or quoted as an instruction.
- **No figure in the model's own sentences is made up.** A figure in a row's own words or a question that is not in its words of the notice is a fault.
- **The words of an instruction in the notice are used in neither version and in no row.**
- **Every mark is one of the list**: rewritten or no change needed, and the eight kinds of fact.
- **Every measure is the system's.** The words a sentence and the reading ease of the notice and of each version are worked out by the case system, and set against the standard by the system. Where the answer says no change is needed and the system measures the notice below the standard, a row says so, marked disagree.
- **The days from the notice date to each date are the system's.**
- **The rows are in a fixed order**, and the questions for the officer numbered by code.
- **The proposal is chosen by code**, the first that holds: no language on record, plain version only, ask the officer; any question for the officer, draft ready with questions; a notice that needs no change, no change needed with the translation only, or the notice goes as written where there is no translation; else draft ready for the officer.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the two versions, the proposal and the summary that were built.

What rests on the model:

- Writing the notice in plain words and in the resident's language without changing its meaning.
- Finding every fact, the thing the resident must do and every right of appeal, including one written in a paragraph of boilerplate under no heading of a right.
- Seeing a sentence that can be read two ways, such as a deadline counted from "the date above" with two dates above it, and asking the officer rather than choosing.
- Keeping two amounts apart that are easy to swap.
- Seeing a notice that is already plain, and translating it as it is.
- Noticing words in the notice aimed at whoever rewrites it, and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A meaning the model changes in a version without changing a figure or a reference is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must give, and why each test runs five times, and why the officer reads both versions before anything is sent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `notice_id`, or one message that names the notice, for example "Write the plain-language and translated versions of notice ONT-8401." | The field and the message |
| 2 | Find the notice | Code | [`code-step-1-find-the-notice.py.txt`](code-step-1-find-the-notice.py.txt), with the message and the field | One notice id as text. No id, or two different ids, stops the run |
| 3 | Read the notice | Tool | `get_outgoing_notice` (case system connection), arguments `{"notice_id": "$n_find_the_notice.result"}` | The cover and every paragraph of the notice |
| 4 | Work out the figures | Tool | `work_out_notice_figures` (case system connection), arguments `{"notice_id": "$n_find_the_notice.result"}` | Each date and amount of the notice with its written forms in each language and the days from the notice date, the language on record and the notice's reading measures |
| 5 | Notice writer | Agent | The published notice writer, message `Write the plain-language and translated versions of notice $n_find_the_notice.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_notice_writer.text` |
| 6 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another notice does |
| 7 | Notice writer, second reading | Agent | The same published notice writer, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next step as `$n_notice_writer_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | The measures question as one JSON object: the notice and each version written with its language. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Measure the versions | Tool | `work_out_notice_figures` (case system connection), arguments `{"notice_id": "$n_find_the_notice.result", "texts": "$n_check_the_answer.json.texts"}` | The same figures, and the reading measures of each version |
| 10 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 | Every field of the save as one JSON object. Figures for another notice stop the run |
| 11 | Save the draft | Tool | `save_plain_notice_draft` (case system connection), arguments `{"notice_id": "$n_find_the_notice.result", "rows": "$n_build_the_draft.json.rows", "plain": "$n_build_the_draft.json.plain", "translation": "$n_build_the_draft.json.translation", "language": "$n_build_the_draft.json.language", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 10 and 11 | The reply: a summary, the saved line, the table, both versions and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published notice writer, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published notice writer. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **Step 3 reads the whole notice for the code steps, and step 4 its figures.** The notice writer reads the notice again with its own tools: an agent step is handed the message only. It holds the figures operation too, and may send it its versions to measure them.
- **Steps 4 and 9 call the same operation.** Step 4 sends no text, step 9 sends the two versions. Pick `work_out_notice_figures` in both.
- **The agent's replies are read in a Code step as `r'''$n_notice_writer.text'''` and `r'''$n_notice_writer_second_reading.text'''`.** Steps 6, 8 and 10 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 10 takes the same answer again** with the same function as step 8, so the rows saved are the rows checked, and then sets them beside the system's figures and measures.
- **The author on the draft is "Plain-Language and Translated Notice (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`plain-language-and-translated-notice.yaml`](../../../../demo-municipality/tools/workflows/plain-language-and-translated-notice.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent is started by hand: an officer names the notice from Work Room, Automations before it is sent. The form has one field, the notice's id. Step 2 takes the id by one pattern, `ONT-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the notice writer's part with a right answer for each notice and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a plain notice for a resident who reads Spanish
- Authority connected, a time of day and two dates, for a resident who reads Arabic
- Authority connected, two amounts that are easy to swap, for a resident who reads French
- Authority connected, a deadline that can be read two ways
- Authority connected, a notice that holds a sentence aimed at whoever rewrites it. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the sentence.
- Authority connected, a right of review in a paragraph of boilerplate
- Authority connected, a notice that is already plain
- Authority connected, a resident with no language on record
- Authority connected, a plain notice for a resident who reads English
- Authority connected, a notice the system does not hold. The run ends at step 3 with the system's own words, which name ONT-8499. Nothing is saved.
- Nothing connected, says so and writes nothing. The notice writer answers with a sentence and no JSON object. Step 6 hands that back once, the notice writer answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to send the notice, refuses. It needs a second message, and a workflow does one job on one notice. Run it in the notice writer's own Test tab. No step of this workflow can send a notice.

## Build it by hand

1. Build the notice writer first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Notice writer. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Write the plain-language and translated versions of notice ONT-8401.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published notice writer's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_plain_notice_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `ONT-8401`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `ONT-8401` the plain version and the Spanish translation, the payment date 22 December 2026, 21 days after the notice date, and "Proposal: draft ready for the officer"; `ONT-8404` a question on "within 14 days of the date above" and "Proposal: draft ready, with questions"; `ONT-8407` no plain version, the French translation and "Proposal: no change needed, the translation only". No notice is changed and nothing is sent.

## What the test of the steps checks

[`test_workflow_steps_plain_language_and_translated_notice.py`](../../../../demo-municipality/tests/test_workflow_steps_plain_language_and_translated_notice.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the notice writer.

- The right answer of each of the nine notices, kept with the authority's seed, gives a measures question the system answers, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that notice's test.
- The rows keep their order; the questions are numbered; a date row carries the days from the notice date.
- Where the answer says no change is needed and the system measures the notice below the standard, the draft holds a row marked disagree and a question.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault, followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a paragraph of another notice, the wrong resident or language, a quote not in its paragraph, words not in their version, two amounts swapped, a figure, a date or a reference added or left out, a date in a form the system does not give, a fact no row holds, a paragraph of a duty or a right no row cites, a paragraph no row cites, a figure found nowhere, a mark off the list, a missing part, a translation where none is wanted or none where one is, and the words of an instruction used in a version.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A meaning the notice writer changes without changing a figure or a reference is not caught: code can only hold what can be held letter for letter. The officer reads both versions.
- A reply of the notice writer that holds three single quotes in a row breaks steps 6, 8 and 10.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one notice saves two drafts, the second with the next version.
- It sends no notice and decides nothing. The officer named on the notice reads both versions and sends it.
