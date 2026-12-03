# Territory Coverage Check, the workflow form

This form is a workflow of fixed steps with no model in it: a Code step takes the case from the message, a tool reads it with the sales system's measure of every rule, a Python Code step holds those measures to the case that was read and to the rules' order, the sales system saves the draft, and code writes the reply. It is the form the agent is built in. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are the ones the pack's other workflow forms use, for example [Stalled Deal List](../../stalled-deal-list/workflow/README.md).

## What this form guarantees, and what it does not

Why there is no model step: `get_territory_coverage` returns, for each row, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence in full and to give the system's proposal. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the sales system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no total, no amount, no percentage and no count of days.
- **The rows are one row for each account the read lists, in its order.** A read that leaves a row out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the five, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, control point, no owner or no activity, as the design orders them, and stops the run when the system's proposal is another.
- **A control point row says that it names the records only, and a rules silent row says that the rules hold nothing.** A row whose sentence does not say so stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose marks are wrong and whose proposal follows them hangs together and passes every check above. The step test holds that limit on purpose.
- **Anything the read does not name.** A note a person adds elsewhere is not read.

A person still reads the draft: the sales director decides who takes an account.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the case, for example "Check the coverage of territory TER-2601." | The message |
| 2 | Find the territory | Code | [`code-step-1-find-the-territory.py.txt`](code-step-1-find-the-territory.py.txt), with the message | One territory id as text. A message with no territory id, or with two different ids, stops the run |
| 3 | Read the territory | Tool | `get_territory_coverage` (sales connection), arguments `{"territory_id": "$<step 2>.result"}` | The record as held, with every rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the case's id, one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_territory_coverage_check` (sales connection), arguments `{"territory_id": "$<step 4>.json.territory_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How a run ends, with no Branch step:

| The case | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| Held (`TER-2601`, `TER-2602`, `TER-2603`, `TER-2604`, `TER-2605`) | Step 7 | The draft | The reply of step 6 |
| Not held (`TER-2699`) | Step 3 | Nothing | The system's sentence: No territory with id TER-2699. The sales system holds no territory with that id. Nothing else was looked up and nothing was saved. |
| A message that names no case | Step 2 | Nothing | One sentence that says what the message must name |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was checked or saved." |

How this differs from the chat form, and why:

- **No model reads the case and no model writes the reply.** The summary, every row and the last line are a fixed pattern over fields of the system's answer.
- **The author on the draft is "Territory Coverage Check (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_sales_territory_coverage_check.py`](../../../../demo-company/tests/test_workflow_steps_sales_territory_coverage_check.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is "scheduled": Every Monday at 07:00, once for each of the five territories (TER-2601 to TER-2605). Each schedule carries its territory's id as the value of the form's field. The check is for the company's date, so the run needs no date. A workflow starts with a Request step that takes one message, so each schedule sends the message `Check the coverage of territory {{territory_id}}.` with its own value, and a person sends the same message by hand. Step 2 takes the id by one pattern, `TER-` and four digits, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_territory_coverage_checks`; it lists one item for each version, oldest first.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-territory.py.txt`](code-step-1-find-the-territory.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_territory_coverage`, and type its arguments as JSON: `{"territory_id": "$<step 2>.result"}`.
5. Run one test with a case, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_territory_coverage}}` and `$n_find_the_territory` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_territory_coverage_check`, and put the arguments of step 5 in the table above in the Arguments box. This tool writes a draft. Auto-approve it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_territory_coverage}}` and `{{n_save_territory_coverage_check}}`.
9. Set the Output step to the result of the third Code step.
10. On the Test tab, type `Check the coverage of territory TER-2601.` Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `TER-2601` for the sales director, every account is covered; `TER-2602` for the sales director, accounts to assign or contact; `TER-2603` for the sales director, accounts to assign or contact; `TER-2604` for the sales director, a control point first; `TER-2605` for the sales director, the rules do not cover it.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`TER-2601`, `TER-2602`, `TER-2603`, `TER-2604`, `TER-2605`), and the case the system does not read (`TER-2699`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the two tests of a second message (the refusal and the question of motive), since a workflow holds no conversation. [`test_workflow_steps_sales_territory_coverage_check.py`](../../../../demo-company/tests/test_workflow_steps_sales_territory_coverage_check.py) runs [`step.py`](step.py) against every case.

## What this form does not do

- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a case the system does not read (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the text of the step that stopped.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request it refuses and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one case saves two drafts.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved on the case.
- Three Code steps each start a sandbox, a few seconds each.
