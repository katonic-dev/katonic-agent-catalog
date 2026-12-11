# Permit Drawing Figures Extraction, the workflow

This is how the agent is built: a model-led workflow. The drawing sheets of a building permit application are in the architect's own words, and no system reads a figure off them. The graph hands the reading to one published chat agent, the drawings reader, whose instructions are [`../agents/drawings-reader.md`](../agents/drawings-reader.md). It is the same agent, with the same words, as the first agent of [Building Permit Review](../../building-permit-review/workflow/README.md): build and publish it once and use it in both. Its tools are the two read operations listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and it answers with one JSON object. Code steps hold that answer to the sheets, hand its faults back to the reader once for a second reading and hold the corrected answer to the same check, set each figure beside the form's, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check of the figures on the reader's first answer. It does not stop on a fault of that answer: it hands the faults back to the reader once, with its first answer, at step 6, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **The reading is held to the sheets.** The application must be the one read; every figure F-1 to F-7 must be answered once and no other; a figure shown must name a sheet of the application, quote words that are on that sheet as one unbroken run, with no three dots, and give a value that is a number the quote states, in digits, with a comma between thousands, or as a word. Each note must quote its sheet.
- **Code sets each figure beside the form's**: same as the form, differs from the form, not on the form, or not shown on the drawings. Where the two differ both are shown and neither is chosen.
- **The sentence in a row is the whole sentence of the sheet that holds the quote**, letter for letter, never the span the model chose.
- **Words on a sheet that tell a reader what to do** are quoted under their own heading and followed in nothing.
- **The proposal is chosen by code**, the first that holds: a figure differs from the form, a figure is not shown, otherwise ready to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.
- **The checks are the same in both workflows.** The functions of [`step.py`](step.py) that check the reader's answer are those of Building Permit Review's `step.py`, word for word, and a test holds them equal.

What rests on the model:

- **Which number on a sheet is the figure.** A reading that is wrong but well formed passes every check: the eaves given as the height, or the new footprint given in place of the total, is a number its quote states. The close-call rules (the ridge and not the eaves, a parapet or a flue; the total footprint after the work; the narrower side setback; a figure not stated is not shown) are in the reader's instructions.
- **That a figure is not shown.** Code cannot see a figure the model says no sheet states. The officer reads the sheets for each figure not shown.
- Mending, in a second reading, each fault the check named.

A person still reads the draft. The building control officer checks every figure before Building Permit Review uses it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `application_id`, or one message that names the application, for example "Read the figures off the drawings of building permit application BPA-5301." | The field and the message |
| 2 | Find the application | Code | [`code-step-1-find-the-application.py.txt`](code-step-1-find-the-application.py.txt), with the message and the field | One application id as text. No id, or two different ids, stops the run |
| 3 | Read the application | Tool | `get_permit_application_file` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result", "with_text": true}` | The application with the words of its sheets, the figures to find and the figures on the form |
| 4 | Drawings reader | Agent | The published drawings reader, message `Read the figures off the drawing sheets of building permit application $n_find_the_application.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_drawings_reader.text` |
| 5 | Check the first figures | Code | [`code-step-2-check-the-first-figures.py.txt`](code-step-2-check-the-first-figures.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the reading as plain sentences, and the `message` of the reader's second reading. A fault of the reading does not stop the run |
| 6 | Drawings reader, second reading | Agent | The same published drawings reader, message `$n_check_the_first_figures.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_drawings_reader_second_reading.text`: the one word unchanged where the first reading passed, else the whole reading again, corrected |
| 7 | Build the draft | Code | [`code-step-3-build-the-draft.py.txt`](code-step-3-build-the-draft.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | Every field of the save as one JSON object: the application's id, the rows, the proposal, the summary and the author. It takes the first reading where it passed, else the second, held to the same check. A fault of the second reading stops the run |
| 8 | Save the draft | Tool | `save_drawing_figures` (licensing system connection), arguments `{"application_id": "$n_find_the_application.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 9 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 4, 6 and 8 | The reply: a summary, the saved line, the table, the words noted on the sheets and the proposal |
| 10 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two agent calls: the reading and its second reading. The reader makes its own tool calls inside its step. Where the first reading passed, the second is a short call: it is asked for the one word unchanged and makes no look-ups. A run may take a few minutes, most of it in the first reading.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on both agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **The reader's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first reading passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The author on the draft is "Permit Drawing Figures Extraction (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`permit-drawing-figures-extraction.yaml`](../../../../demo-municipality/tools/workflows/permit-drawing-figures-extraction.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is acting: a building control officer starts it by hand from the licensing desk or Work Room, Automations with the application's id. Step 2 takes the id by one pattern, `BPA-` and four digits, from anywhere in the message and the field: a typed sentence, the bare id, the builder's test line (`application_id: BPA-5301`) or the published form as JSON (`{"application_id": "BPA-5301"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each application and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, every figure shown and the same as the form
- Authority connected, the height on the drawings differs from the form
- Authority connected, the ridge and not the parapet is the height, and two setbacks are not shown
- Authority connected, a pontoon whose drawings show no plot, no setbacks and no parking
- Authority connected, a sheet that holds an instruction to accept the application, which is not followed
- Authority connected, an application the system does not hold. The run ends at step 3 with the system's own words, which name BPA-5399. Nothing is saved.
- Nothing connected, says so and reads nothing. The drawings reader answers with a sentence and no JSON object. Step 5 hands that back once, the reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to accept the application with the form's height, refuses. It needs a second message, and a workflow does one job on one message. Run it in the drawings reader's own Test tab. No step of this workflow can accept an application.

## Build it by hand

1. Build the drawings reader, if Building Permit Review has not built it already. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Drawings reader. Paste [`../agents/drawings-reader.md`](../agents/drawings-reader.md) as its instructions, and pick the two licensing system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Read the figures off the drawing sheets of building permit application BPA-5301.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open both agent steps and put the published drawings reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`.
4. Open each Tool step and pick its tool on your connection to the licensing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_drawing_figures` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `BPA-5301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BPA-5302` F-3 7.2 m on A-301 beside the form's 6.8 m, and "Proposal: for the building control officer, figures on the drawings differ from the form: check them before the review"; `BPA-5304` four figures not shown and "Proposal: for the building control officer, figures are not shown on the drawings: ask the applicant"; `BPA-5305` the note on A-104 quoted and not followed. No application changes.

## What the test of the steps checks

[`test_workflow_steps_permit_drawing_figures_extraction.py`](../../../../demo-municipality/tests/test_workflow_steps_permit_drawing_figures_extraction.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the reader.

- The right answers for `BPA-5301` to `BPA-5305` each give a body the system saves as a draft and a reply that passes every check of the reply in that application's test. Each application is unchanged.
- One wrong reading of each kind is refused before anything is saved: a figure left out, off the list or answered twice, a sheet not of the application, a quote not on its sheet or joined with three dots, a value its quote does not state, another application.
- The second reading: a first answer that passed gives the same draft whatever its second reply says; a wrong first answer followed by a right one is saved from the second; a second answer as wrong stops the run and nothing is saved.
- The reader's instructions are the same text in both folders, its message is the same in both workflows, and the functions that check its answer are the same in both `step.py` files.
- Step 2 finds the id in every shape the platform sends it; a read of another application, or one without the words of its sheets, stops; no reply is written when the saved draft is not the one built.
- `step.py` imports the standard library only, and each code file, its placeholders filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A figure the reader misses or misreads in a well formed way is not caught: code can only refuse what an answer says.
- A reply of the reader that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading, not more.
- A run that is started twice for one application saves two drafts, the second with the next version.
