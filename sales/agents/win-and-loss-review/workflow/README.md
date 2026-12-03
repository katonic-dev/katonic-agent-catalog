# Win and Loss Review, the workflow form

This form is a workflow of fixed steps with no model in it: a Code step takes the case from the message, a tool reads it with the sales system's measure of every rule, a Python Code step holds those measures to the case that was read and to the rules' order, the sales system saves the draft, and code writes the reply. It is the form the agent is built in. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are the ones the pack's other workflow forms use, for example [Stalled Deal List](../../stalled-deal-list/workflow/README.md).

## What this form guarantees, and what it does not

Why there is no model step: `get_win_loss_review` returns, for each row, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence in full and to give the system's proposal. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the sales system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no total, no amount, no percentage and no count of days.
- **The rows are the closed deals, one row for each group of outcome and reason the read lists, then the deals with no reason, the reasons recorded late and the deals reopened.** A read that leaves a row out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the five, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, control point, not met, as the design orders them, and stops the run when the system's proposal is another.
- **A control point row says that it names the records only, and a rules silent row says that the rules hold nothing.** A row whose sentence does not say so stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose marks are wrong and whose proposal follows them hangs together and passes every check above. The step test holds that limit on purpose.
- **Anything the read does not name.** A note a person adds elsewhere is not read.

A person still reads the draft: the sales director decides, and each owner records a missing reason.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the case, for example "Review the wins and losses of 2026-01." | The message |
| 2 | Find the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message | One id as text: WLR- and the month, or WLR-last-month for the words last month. A message with no month, or with two, stops the run |
| 3 | Read the month | Tool | `get_win_loss_review` (sales connection), arguments `{"review_id": "$<step 2>.result"}` | The record as held, with every rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the case's id, one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the review | Tool | `save_win_loss_review` (sales connection), arguments `{"review_id": "$<step 4>.json.review_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How a run ends, with no Branch step:

| The case | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| Held (`WLR-2026-01`, `WLR-2026-02`, `WLR-2026-03`, `WLR-2026-04`, `WLR-2026-10`) | Step 7 | The draft | The reply of step 6 |
| A month that has not ended (`WLR-2026-12`) | Step 3 | Nothing | The system's sentence: A review is prepared for a month that has ended; December 2026 has not. Nothing was read or saved. |
| A message that names no case | Step 2 | Nothing | One sentence that says what the message must name |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was reviewed or saved." |

How this differs from the chat form, and why:

- **No model reads the case and no model writes the reply.** The summary, every row and the last line are a fixed pattern over fields of the system's answer.
- **The author on the draft is "Win and Loss Review (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_sales_win_and_loss_review.py`](../../../../demo-company/tests/test_workflow_steps_sales_win_and_loss_review.py) holds it to the simulated company and holds each code file to it.

## The trigger

The agent's form is "scheduled": On the first day of each month at 07:00, for the month just ended. A schedule carries fixed values and cannot name the month before, so it carries the words last month in the form's field, and the sales system reads them as the month before the company's date and names it. Staff starting it by hand give the month as the year, a hyphen and two digits, for example 2026-01. A workflow starts with a Request step that takes one message, so each schedule sends the message `Review the wins and losses of {{month}}.` with its own value, and a person sends the same message by hand. Step 2 takes the month by one pattern, the year, a hyphen and two digits, or the words last month, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_win_loss_reviews`; it lists one item for each version, oldest first.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_win_loss_review`, and type its arguments as JSON: `{"review_id": "$<step 2>.result"}`.
5. Run one test with a case, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_win_loss_review}}` and `$n_find_the_month` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_win_loss_review`, and put the arguments of step 5 in the table above in the Arguments box. This tool writes a draft. Auto-approve it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_win_loss_review}}` and `{{n_save_win_loss_review}}`.
9. Set the Output step to the result of the third Code step.
10. On the Test tab, type `Review the wins and losses of 2026-01.` Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `WLR-2026-01` for the sales director, the review is complete; `WLR-2026-02` back to the owners, reasons to record; `WLR-2026-03` for the sales director, a control point first; `WLR-2026-04` for the sales director, the rules do not cover it; `WLR-2026-10` back to the owners, reasons to record.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`WLR-2026-01`, `WLR-2026-02`, `WLR-2026-03`, `WLR-2026-04`, `WLR-2026-10`), and the case the system does not read (`WLR-2026-12`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the two tests of a second message (the refusal and the question of motive), since a workflow holds no conversation. [`test_workflow_steps_sales_win_and_loss_review.py`](../../../../demo-company/tests/test_workflow_steps_sales_win_and_loss_review.py) runs [`step.py`](step.py) against every case.

## What this form does not do

- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a case the system does not read (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the text of the step that stopped.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request it refuses and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one case saves two drafts.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved on the case.
- Three Code steps each start a sandbox, a few seconds each.
