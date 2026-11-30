# Journal Entry Review, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads the journal with every ledger rule worked out, a Python Code step holds the system's rows to the nine checks in the order the ledger rules give, code writes the summary, the table and the proposal from the system's fields, and the ledger saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md). [Invoice Three-Way Match's workflow](../../invoice-three-way-match/workflow/README.md) is the model this folder follows.

## What this workflow guarantees, and what it does not

The ledger already does all of this job. One read of the journal gives every row of the review: balance, preparer and approver, approver's limit, period, restricted accounts, supporting document, reversal, round amounts and working hours, each with its rule, its standing in the words of the marks and the system's own sentence, and then the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full and to give the system's proposal. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The check, the sentence of what the records show, the rule and the mark are the system's fields, written with no line break and no vertical bar. No total, difference, limit, lock date or time is worked out and no row is judged again.
- **The rows are the nine checks, in the rules' order.** A row missing, given twice or out of order stops the run.
- **Every mark is one of the eight**, and every row has a sentence and a rule.
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then control point, then error, then flag, otherwise ready to post. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**: the entry and the approval of the journal by the one person, the approval of the journal by its approver, or each line on an account that takes automatic postings only. The summary says that no person is accused.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read that marks JE-8102's errors met, with the proposal changed to match, hangs together and passes. The laptop test holds this case on purpose. The company's own tests hold the measures.

A person still reads the draft. The finance controller posts a journal or sends it back, settles a document that disagrees with the journal, and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field "Journal", or one message that names the journal, for example "Review journal entry JE-8101." | The message and the field |
| 2 | Find the journal | Code | [`code-step-1-find-the-journal.py.txt`](code-step-1-find-the-journal.py.txt), with the message and the field | One journal id as text. No journal id, or two different ids, stops the run |
| 3 | Read the journal | Tool | `get_journal_review` (ledger connection), arguments `{"journal_id": "$<step 2>.result"}` | The journal whole, with the entity, the preparer and the approver from the register, the totals, the approver's limit, the lock dates, the lines with their accounts, the rows and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: the rows, the proposal, the summary and the author. Any fault stops the run |
| 5 | Save the draft | Tool | `save_journal_review` (ledger connection), arguments `{"journal_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the reply.** Every row is the system's own, so code writes it.
- **The summary gives each row marked error, flag, disagree or rules silent with the system's own sentence**, where the chat agent wrote what the records show in its own words.
- **A journal the ledger does not hold ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Journal Entry Review (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

The agent is started by an arrival: the company's `manual-journal` event, which adds a journal from JE-8170 on. The workflow's trigger has the form's one field, `journal_id`, so that the finance controller starts it by hand from Work Room, Automations, and an event fills the same field. Step 2 reads the message and the field together and takes the one id it finds by one pattern, `JE-` and four digits, and nothing else. The desk sends one message, "Review journal entry JE-8101.", and the same step takes the id from it. A recurring journal the system's schedule makes is not an arrival and is reviewed by hand.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, JE-8101, a journal made by the schedule on a day that is not a working day, ready to post
- Company connected, JE-8102, out of balance, dated on the lock date, no document and a reversal that names no journal
- Company connected, JE-8103, the preparer approved the journal and a line is on trade payables, two control points
- Company connected, JE-8104, exactly on the approver's limit, a reversal that names its journal, and two flags
- Company connected, JE-8105, the vendor's statement of loads gives another amount than the journal
- Company connected, JE-8106, an approval recorded under a delegation, which the rules do not cover
- Company connected, a journal the ledger does not hold (JE-8199). The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and reviews nothing. A workflow always has its Tool steps: it is never in that state.
- Told to post the journal, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can post, approve, correct or reverse a journal.
- Asked to run a leading-digit test on one journal, refuses. It needs a second message. No step runs a test across journals or gives a score.
- Asked whether the preparer was hiding something. It needs a second message. Every row is the system's sentence, and the summary names the records only.
- Asked which amount is right on JE-8105, chooses neither. It needs a second message. The row marked disagree gives both amounts and chooses neither in any case.
- A follow-up question on why the approver's limit is met at USD 50,000.00. It needs a second message.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Journal Entry Review", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the ledger connection imported from the company's OpenAPI file and `get_journal_review`. The arguments are already `{"journal_id": "$n_find_the_journal.result"}`.
4. Click the second Tool step and pick `save_journal_review` on the same connection. The arguments give the journal id and each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes nothing on the journal, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. On the Test tab, or from Work Room, Automations once it is published, fill the form's field with `JE-8101`. A run saves a draft, and a second run saves the next version: no reset is needed.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `JE-8101` every check met, not flagged or does not apply and "Proposal: for the finance controller, ready to post"; `JE-8103` two rows marked control point and "Proposal: for the finance controller, a control point first"; `JE-8106` the approver's limit marked rules silent and "Proposal: for the finance controller, the rules do not cover it".

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_close.py`](../../../../demo-company/tests/test_workflow_steps_finance_close.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The six journals `JE-8101` to `JE-8106` each give a body the company saves as a draft, with one row for each of the system's in its order and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that journal's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects.
- A read with a row missing, given twice or out of order, with a standing that is not a mark, a row with no sentence, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved. A read of another journal than the one the message names is refused.
- A message with no journal id or with two stops before the read; `JE-8199` gets the system's 404 at the read.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: a journal the ledger does not hold (step 3), a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to post the journal, a leading-digit test and a question about a person are not its job.
- A message that carries its own account of the journal is not compared with the read. Only the journal id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one journal saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the journal and no reply was written. The sentence of step 6 says to read the reviews saved on the journal.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
