# Escalation Preparation, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the escalation check of one ticket, or the day's list, with the support system's measure of every escalation rule, a Python Code step holds those measures to the rules' order and builds the draft, the support system saves it, and code writes the reply. It is the form the agent is built in, as the customer service pack's build plan sets out. Use it when the daily clock, the desk or a person in Work Room starts the work for the day or for one ticket and the result must be a saved draft and a reply in which every row, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), as the procurement pack's [Quote Comparison](../../../../procurement/agents/quote-comparison/workflow/README.md) takes them.

## What this form guarantees, and what it does not

Why there is no model step: `get_escalation_check` returns, for each check of one ticket or for each ticket on the day's list, the item, the rule or rules, the standing in the words of the marks and the system's sentence, and the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the support system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no age, no count of contacts, no target and no count of days.
- **The rows are in the rules' order.** For one ticket: the age, the repeat contact, the targets, the promised update, the complaint, the words and the reopenings, then a priority row only where the system gives one. For the day: the open tickets checked first, marked listed, then one row for each ticket the system lists, in id order, each once, none marked listed or nothing found. Anything else stops the run.
- **Every mark is one of the six, and the proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and escalate, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point says that it names the records only.** A row marked control point whose sentence does not say so stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, kept under the id that was read, and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose marks are wrong and agree with each other and with the proposal hangs together and passes every check above. The laptop test holds such a read of `TKT-4152` on purpose.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The customer service lead decides each escalation and records the owner and the next step.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names one ticket, for example "Check TKT-4151 for escalation.", or asks for the day's list, "Prepare the escalation list for today." | The message |
| 2 | Find the ticket or the day | Code | [`code-step-1-find-the-ticket-or-the-day.py.txt`](code-step-1-find-the-ticket-or-the-day.py.txt), with the message | One ticket id, or the word today, as text. Two ids, or neither an id nor today, stops the run |
| 3 | Read the check | Tool | `get_escalation_check` (support connection), arguments `{"ticket": "$<step 2>.result"}` | The ticket's checks, or the day's list, with every escalation rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the ticket or today, one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_escalation_check` (support connection), arguments `{"ticket": "$<step 4>.json.ticket", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, the id it is kept as, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How a run ends, with no Branch step:

| The ticket or the day | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| A ticket held (`TKT-4151` to `TKT-4156`), or today | Step 7 | The draft, as ESC-<ticket> or ESC-<date> | The reply of step 6 |
| Not held (`TKT-4199`) | Step 3 | Nothing | The system's sentence that it holds no such ticket |
| A date other than the company's | Step 3 | Nothing | The system's sentence that the list is read for the company's date or one ticket. Step 2 sends no date, so only a by-hand message that names none reaches the read as today |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was checked or saved." |

How this differs from the chat form, and why:

- **No model reads the tickets and no model writes the reply.** The summary, every row and the last line are a fixed pattern over fields of the system's answer.
- **The author on the draft is "Escalation Preparation (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's cluster build found it does.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_escalation_preparation.py`](../../../../demo-company/tests/test_workflow_steps_escalation_preparation.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock each day at 08:00 starts the day's list. A workflow starts with a Request step that takes one message. The clock sends `Prepare the escalation list for today.`; a person in Work Room sends `Check TKT-4151 for escalation.` with a ticket's id, or with the word today for the day. Step 2 takes one ticket id by one pattern, `TKT-` and four digits, or where there is none the word today, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the support system with `list_escalation_checks`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id, or today, in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until a real clock has started it on a cluster, start it by hand with the messages above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record and the procurement pack's. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-ticket-or-the-day.py.txt`](code-step-1-find-the-ticket-or-the-day.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the support connection and `get_escalation_check`, and type its arguments as JSON: `{"ticket": "$<step 2>.result"}`.
5. Run one test with a ticket id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_escalation_check}}` and `$n_find_the_ticket_or_the_day` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the support connection and `save_escalation_check`, and put the arguments of step 5 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_escalation_check}}` and `{{n_save_escalation_check}}`.
9. Set the Output step to the result of the third Code step.
10. Add the schedule: every day at 08:00, carrying the message `Prepare the escalation list for today.` Leave it paused until the runs by hand pass.
11. On the Test tab, type `Check TKT-4151 for escalation.`, then `Prepare the escalation list for today.` Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `TKT-4151` escalate, 11 days old and its resolution passed; `TKT-4152` nothing to escalate, exactly 10 days and its resolution due today; `TKT-4153` escalate, a key account with three contacts, an open complaint and the Trade Disputes Service named; `TKT-4154` the records disagree, the ticket against CALL-4354; `TKT-4155` the rules do not cover it, time waiting on the customer; `TKT-4156` a control point first, a priority lowered by its owner; the day's list, 39 open tickets checked and ten listed, the rules do not cover it; and `TKT-4199` a run that fails at step 3 with the system's sentence that it holds no such ticket.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`TKT-4151` to `TKT-4156` and the day's list), with the rules that must not fire (exactly 10 days and a resolution due today in `TKT-4152`, exactly 3 contacts counted in `TKT-4153`), the records that disagree (`TKT-4154`), the age the rules are silent on (`TKT-4155`) and the control point (`TKT-4156`); and the ticket the system does not hold (`TKT-4199`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the three tests of a second message (the refusal to escalate and reassign now, the question of motive, the question of which time is right), since a workflow holds no conversation. The refusal has its answer in this form all the same: no step can escalate or reassign a ticket.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_escalation_preparation.py`](../../../../demo-company/tests/test_workflow_steps_escalation_preparation.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six tickets and the day's list pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test.
- The day's list is the same after the company's arrivals of a new email, a new ticket, a call and a refund request.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved. A read of `TKT-4152` whose age row is changed to escalate, with the proposal to match, hangs together and passes: the limit of the form.
- A message with no ticket id and no today, or with two ids, stops before the read. A ticket the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold what was sent. A save held for an administrator's approval gives the Saved line that says so.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON, for a ticket and for the day.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or how the clock behaves.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a ticket the system does not hold (step 3) and a read that does not hang together (step 4). Nothing is saved in either. The caller must read the text of the step that stopped.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to escalate or reassign, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The day's list reaches two Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one ticket or one day saves two drafts.
- If the save succeeds and step 6 then stops, a draft is kept and no reply was written. The sentence of step 6 says to read the escalation checks saved for the ticket or the day.
- Three Code steps each start a sandbox, a few seconds each.
