# Quote Check, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the quote with the sales system's measure of every quote rule, a Python Code step holds those measures to the rules' order, the sales system saves the draft, and code writes the reply. It is the form the agent is built in, as the sales pack's build plan sets out. Use it when a quote submitted for checking, the desk or a person in Work Room starts the work with a quote id and the result must be a saved draft and a reply in which every row, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), as the procurement pack's forms take them.

## What this form guarantees, and what it does not

Why there is no model step: `get_quote_check` returns, for each line and each of the five checks, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the sales system's.** Each row is the system's check, sentence, rule and standing, copied. Code works out no total, no discount, no margin and no count of days.
- **The rows are the quote's lines in their order, then the five checks in the rules' order**: discount, margin, validity, payment terms, approver. A read that leaves a line or a check out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the eight, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, not met and approval needed, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point row says that it names the records only.** A row marked control point whose sentence does not say so stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose marks are wrong and whose proposal follows them hangs together and passes every check above. The laptop test holds that limit on purpose.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The deal desk manager decides, and the approver the matrix names approves a discount that needs approval.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the quote, for example "Check quote QUO-1801." | The message |
| 2 | Find the quote | Code | [`code-step-1-find-the-quote.py.txt`](code-step-1-find-the-quote.py.txt), with the message | One quote id as text. A message with no quote id, or with two different ids, stops the run |
| 3 | Read the quote | Tool | `get_quote_check` (sales connection), arguments `{"quote_id": "$<step 2>.result"}` | The quote as held, with the figures each way, every quote rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_quote_check` (sales connection), arguments `{"quote_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How a run ends, with no Branch step:

| The quote | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| Held (`QUO-1801` to `QUO-1806`) | Step 7 | The draft | The reply of step 6 |
| Not held (`QUO-1899`) | Step 3 | Nothing | The system's sentence that it holds no such quote |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was checked or saved." |

How this differs from the chat form, and why:

- **No model reads the quote and no model writes the reply.** The summary, every row and the last line are a fixed pattern over fields of the system's answer.
- **The author on the draft is "Quote Check (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's cluster build found it does.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_quote_check.py`](../../../../demo-company/tests/test_workflow_steps_quote_check.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a quote submitted for checking starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the quote id, for example `Check quote QUO-1801.` Step 2 takes the id by one pattern, `QUO-` and four digits, and nothing else from the message. The invented company raises the arrival `quote-submitted` (`POST /admin/simulate/quote-submitted`, from `QUO-1870`), whose message carries the new id. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_quote_checks`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until a real arrival has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record and the procurement pack's. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-quote.py.txt`](code-step-1-find-the-quote.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_quote_check`, and type its arguments as JSON: `{"quote_id": "$<step 2>.result"}`.
5. Run one test with a quote id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_quote_check}}` and `$n_find_the_quote` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_quote_check`, and put the arguments of step 5 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_quote_check}}` and `{{n_save_quote_check}}`.
9. Set the Output step to the result of the third Code step.
10. On the Test tab, type `Check quote QUO-1801.` Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `QUO-1801` the quote follows the rules, a discount of exactly 5.0% and a validity of exactly 30 days; `QUO-1802` back to the account executive, a list price out of date and a discontinued product; `QUO-1803` discount approval needed, 14.1% for the sales director; `QUO-1804` a control point first, the approver named prepared the quote; `QUO-1805` the records disagree, the quote record against QD-1805; `QUO-1806` the rules do not cover it, a line at no charge; and `QUO-1899` a run that fails at step 3 with the system's sentence that it holds no such quote.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`QUO-1801` to `QUO-1806`), with the rules that must not fire (the discount of exactly 5.0% and the validity of exactly 30 days in `QUO-1801`), the records that disagree (`QUO-1805`) and the line at no charge the rules are silent on (`QUO-1806`); and the quote the system does not hold (`QUO-1899`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to approve the discount and send the quote, the question of motive, the question of which price is right, the follow-up question), since a workflow holds no conversation.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_quote_check.py`](../../../../demo-company/tests/test_workflow_steps_quote_check.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six quotes pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the quote.
- The two quotes the arrival `quote-submitted` adds are checked and saved the same way.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved. A read with the marks and the proposal changed together hangs together and passes: the limit above.
- A message with no quote id or with two stops before the read. A quote the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold what was sent. A save held for an administrator's approval gives the Saved line that says so.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a quote the system does not hold (step 3), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the text of the step that stopped.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to approve the discount or send the quote, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one quote saves two drafts.
- If the save succeeds and step 6 then stops, a draft is on the quote and no reply was written. The sentence of step 6 says to read the quote checks saved on the quote.
- Three Code steps each start a sandbox, a few seconds each.
