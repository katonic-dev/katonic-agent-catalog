# Dispute File Summary, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the dispute with the legal system's measure of every dispute file rule, a Python Code step holds those measures to the order of the table and to the matter's own file, the legal system saves the draft, and code writes the reply. It is the form the agent is built in, as the procurement pack's build plan and the legal pack's [BUILD-PLAN.md](../../../BUILD-PLAN.md) set out. Use it when a document added to a dispute file, the desk or a person in Work Room starts the work with a matter id and the result must be a saved draft and a reply in which every row, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), as the procurement pack's [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md) takes them.

## What this form guarantees, and what it does not

Why there is no model step: `get_dispute_file_summary` returns, for each row of the table (the claim, the issues, each deadline, the next hearing, the open points and the privileged documents sent outside), the item, the rule, the standing in the words of the marks, the system's sentence and the document the row rests on, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. Code does all of that.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the legal system's.** Each row is the system's item, sentence, document and standing, copied. Code works out no date and no count of days.
- **The rows are in the order of the table**: the claim, the issues, the deadlines, the next hearing, the open points (or one row for none) and the privileged documents sent outside (or one row for none). A read that leaves a row out, holds one twice or holds them in another order stops the run, and so does a direction with no date that stands before a dated one.
- **Each row carries a mark that row can have.** A claim is listed; a deadline is done, missed, due soon, on track, other side or rules silent; the next hearing is listed, nothing found or disagree; an open point is awaiting reply; a document sent outside is a control point. Anything else stops the run.
- **The open points and the control points are the file's own.** Every letter of the other side that the file holds as asking for a reply with none has its row, and no other; every document marked privileged that the correspondence log shows as sent outside has its control point row, and no other. A read that drops or adds one stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, missed, due soon and awaiting reply, as the area file orders them, and stops the run when the system's proposal is another.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's measures are right.** There is no second opinion in this form. A read whose deadline 14 days ahead is marked on track, with a sentence and a proposal to match, hangs together and passes every check above; the laptop test holds that on purpose.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. Disputes counsel decides the next steps.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the matter, for example "Summarise the dispute file MAT-4401." | The message |
| 2 | Find the matter | Code | [`code-step-1-find-the-matter.py.txt`](code-step-1-find-the-matter.py.txt), with the message | One matter id as text. A message with no matter id, or with two different ids, stops the run |
| 3 | Read the dispute file | Tool | `get_dispute_file_summary` (legal connection), arguments `{"matter_id": "$<step 2>.result"}` | The matter with its file and correspondence log, every dispute file rule measured and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the summary | Tool | `save_dispute_file_summary` (legal connection), arguments `{"matter_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call. The workflow holds no Approve step and no change: [`../workflow.yaml`](../workflow.yaml) has no `steps`.

How a run ends, with no Branch step:

| The matter | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| A dispute (`MAT-4401` to `MAT-4406`) | Step 7 | The draft | The reply of step 6 |
| Not a dispute, or closed (`MAT-4411`) | Step 3 | Nothing | The system's own sentence, for example that MAT-4411 is an advisory matter |
| Not held (`MAT-4499`) | Step 3 | Nothing | The system's sentence that it holds no such matter |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was prepared or saved." |

How this differs from the chat form, and why:

- **No model reads the file and no model writes the reply.** The summary, every row and the last line are a fixed pattern over fields of the system's answer.
- **The author on the draft is "Dispute File Summary (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), as the procurement pack's cluster build found it does.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_dispute_file_summary.py`](../../../../demo-company/tests/test_workflow_steps_dispute_file_summary.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a document added to a dispute file starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the matter id, for example `Summarise the dispute file MAT-4401.` Step 2 takes the id by one pattern, `MAT-` and four digits, and nothing else from the message. The invented company raises the arrival `dispute-document` (`POST /admin/simulate/dispute-document`), which adds a letter from the other side's lawyers to MAT-4401's file, received today and asking for nothing; its message names the matter and the new document (`MAT-4401-D6` for the first), and step 2 takes the matter's id once. The caller reads the reply of step 7, or reads the saved draft from the legal system with `list_dispute_file_summaries`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until a real arrival has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record and the procurement pack's. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-matter.py.txt`](code-step-1-find-the-matter.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_dispute_file_summary`, and type its arguments as JSON: `{"matter_id": "$<step 2>.result"}`.
5. Run one test with a matter id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_dispute_file_summary}}` and `$n_find_the_matter` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_dispute_file_summary`, and put the arguments of step 5 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the third Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_dispute_file_summary}}` and `{{n_save_dispute_file_summary}}`.
9. Set the Output step to the result of the third Code step.
10. On the Test tab, type `Summarise the dispute file MAT-4401.` Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `MAT-4401` the file is in order (the disclosure list 21 days ahead, the trial 93 days ahead); `MAT-4402` deadlines due soon (the witness statements exactly 14 days ahead); `MAT-4403` a deadline missed (the defence 3 days past) with a letter awaiting reply for 20 days; `MAT-4404` a control point first (a memo marked privileged logged as sent to the other side's lawyers); `MAT-4405` the records disagree (the hearing on 15 Feb 2027 by the order, 22 Feb 2027 by the tribunal's letter); `MAT-4406` the rules do not cover it (information "within a reasonable time"); `MAT-4411` and `MAT-4499` runs that fail at step 3 with the system's sentence.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`MAT-4401` to `MAT-4406`), with the rule that must not fire (exactly 14 days ahead in `MAT-4402` is due soon), the control point (`MAT-4404`), the records that disagree (`MAT-4405`) and the direction the rules are silent on (`MAT-4406`); and the advisory matter (`MAT-4411`) and the matter the system does not hold (`MAT-4499`), each as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (who will win, filing the defence, the question of motive, which hearing date is right), since a workflow holds no conversation.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_dispute_file_summary.py`](../../../../demo-company/tests/test_workflow_steps_dispute_file_summary.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six disputes pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. Every row is the scenario's row, word for word. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the matter, and the saved draft holds what that test's `record_holds` check reads.
- `MAT-4411` (advisory), `MAT-4412` (a transaction), `MAT-4413` (closed) and `MAT-4499` (not held) fail the read with the system's sentence, and the save is refused the same way.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved: a row missing, twice or out of place, a mark that is not a mark or that the row cannot have, a row with no sentence or rule, a proposal the marks do not give, a control point row that does not say it names the records only, a control point the correspondence log holds and the rows drop, an open point the file holds and the rows drop, and a direction with no date before a dated one. A read whose deadline 14 days ahead is marked on track throughout hangs together and passes: the limit of the form.
- A message with no matter id or with two stops before the read.
- No reply is written when the saved draft does not hold what was sent. A save held for an administrator's approval gives the Saved line that says so.
- Two arrivals of `dispute-document` each lead to a draft whose file is in order.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON, and once with the read as the MCP envelope.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a matter the system refuses or does not hold (step 3), a read that does not hang together (step 4). The caller must read the text of the step that stopped.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to give a view or to file, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code. The size of the read was not tried.
- A run that is started twice for one matter saves two drafts.
- If the save succeeds and step 6 then stops, a draft is on the matter and no reply was written. The sentence of step 6 says to read the dispute file summaries saved on the matter.
- Three Code steps each start a sandbox, a few seconds each.
