# Budget Variance Commentary, the workflow

This is how the agent is built: a workflow of fixed steps. A Tool step reads one cost centre's closed month with every budget rule worked out, a Python Code step holds the system's rows to the budget line and to account order, code writes the commentary from the system's figures of each commented line, then the summary, the table and the proposal from the system's fields, and the receivables system saves the draft. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `$<step>.json.<field>`, `{{n_<step>}}`, `$trigger.<field>`) and the way a step's output reaches a Code step are taken from the telecom pack, where they were settled on a cluster on 30 November 2026: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The receivables system already does all of this job. One read of the month gives every row: each account line in account order, an account with an actual and no budget line in its place, and the cost centre total last, each with its rule, its standing in the words of the marks and the system's own sentence; then the figures and the parts on record of each line it names for comment, and the proposal its rules give. The agent's instructions tell the model to judge no row again, to give each sentence in full, to give the system's proposal, and to write the commentary from those figures only, adding no reason. So nothing is left for a model to judge, and a run makes no model call.

What code guarantees, when the steps are wired as written:

- **Every row is the system's, word for word.** The account line, the two middle cells and the mark are the system's fields. For a row marked within threshold, explained, unexplained part, not checked or control point the sentence is split at its first semicolon across the two cells, as the instructions say; for a row marked disagree or rules silent and for the total the whole sentence stands in the first and a hyphen in the second. No variance, percent, sum or remainder is worked out.
- **The rows are the ones the budget line gives, in account order**: each line and each account with an actual and no budget line, by account number, then the cost centre total. A row missing, given twice or out of order stops the run.
- **Every mark is one of the eight**, and every row has a sentence and a rule.
- **The lines for the commentary are the rows that carry them**: every row marked explained or unexplained part, and a control point row the threshold names, in the rows' order. Anything else stops the run.
- **The commentary is the system's figures in a fixed pattern**: for each commented line, in order, the account and its name, the variance without its sign, over or under budget, the percent; then each part with its kind, its amount, its words on record in quotation marks and its record; then the unexplained remainder, or that nothing is unexplained. It adds no reason. With no line commented it is the one sentence "The system names no line to comment on for this month."
- **The proposal is the one the marks give**, by the order of the instructions: rules silent, then disagree, then control point, then unexplained part, otherwise fully explained. A read whose proposal is not the one its marks give stops the run.
- **A control point is named in the summary by the record that holds it**, the line and the budget line, and the summary says that no person is accused.
- **A month not yet closed stops with the system's sentence**, that the commentary for the month is written once the month closes on its day, then "Nothing was saved.", before the save.
- **The draft is saved on the month the system read.** The save's cost centre and month are the read's, so an empty month, read as the last month ended, is saved on that month's budget line.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the commentary and the proposal that were checked. A save the platform holds for an administrator's approval gives the line "Saved: not yet. The draft waits for an administrator's approval."

What it does not guarantee:

- **Whether the system's measures are right.** The workflow rests wholly on the read. A read that marks a line within threshold where it is over, with the proposal changed to match, hangs together and passes. The company's own tests hold the measures.

A person still reads the draft. The finance business partner decides what goes to the budget holder, follows up an unexplained part, settles a revision memo that is not entered and decides where the rules are silent.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's fields "Cost centre" and "Month", or one message that names them, for example "Write the variance commentary for cost centre CC-115 for October 2026." | The message and the fields |
| 2 | Find the cost centre and the month | Code | [`code-step-1-find-the-month.py.txt`](code-step-1-find-the-month.py.txt), with the message and the fields | One JSON object: the cost centre id and the month as written, or empty. No cost centre, two, or a month that is not a month stops the run |
| 3 | Read the month | Tool | `get_variance_commentary` (receivables connection), arguments `{"cost_centre_id": "$<step 2>.json.cost_centre_id", "month": "$<step 2>.json.month"}` | The budget line whole, with the cost centre, the budget holder, each line and its parts, any revision memo, the rows, the lines for the commentary and the proposal |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 | The body of the save as one JSON object: the cost centre and the month read, the rows, the commentary, the proposal, the summary and the author. A month not yet closed, or any fault, stops the run |
| 5 | Save the draft | Tool | `save_variance_commentary` (receivables connection), arguments `{"cost_centre_id": "$<step 4>.json.cost_centre_id", "month": "$<step 4>.json.month", "rows": "$<step 4>.json.rows", "commentary": "$<step 4>.json.commentary", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan built, and why:

- **No model writes the commentary or the reply.** Every figure of the commentary is the system's, from the lines it names for comment, and every row is the system's sentence, so code writes both. The commentary says the same things in the same order for every month, in a fixed pattern of two sentences a line.
- **The month saved is the month read.** The cost centre and the month of the save come from the read, not from the message, so a run with the month left empty saves on the month the system named.
- **A budget line the system does not hold ends the run at step 3**, and a month not yet closed at step 4, each with the system's own words, and not with a reply of two sentences: a failed step ends a workflow.
- **The author on the draft is "Budget Variance Commentary (workflow)"**, so that a reader of the drafts can tell it from a draft of the chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `$n_<step>.result`, or `$n_<step>.json.<field>` for one field of the JSON it prints.
- Step 2 prints two values as one JSON object, so the read takes each as `$n_find_the_month.json.<field>`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_finance_receivables.py`](../../../../demo-company/tests/test_workflow_steps_finance_receivables.py) holds it to the invented company and holds each code file to it.
- [`../workflow.canvas.yaml`](../workflow.canvas.yaml) is the whole canvas for the builder's YAML editor, written from these files by a script, with each node named as the placeholders name it.

## The trigger

A clock starts the agent: on the sixth working day of each month, one schedule for each cost centre, each carrying its cost centre and leaving the month empty, as [`../workflow.yaml`](../workflow.yaml) sets out. The finance business partner starts it by hand from Work Room, Automations with the same two fields. Step 2 reads the message and the fields together: the cost centre by one pattern, `CC-` and three digits; the month from the form's month field, or else the words after "for" at the end of the message. A message that ends "for ." leaves the month empty, and the system reads the last month ended and names it. The desk sends one message, "Write the variance commentary for cost centre CC-115 for October 2026.", and the same step takes both from it.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, CC-115 for October 2026, an unexplained part, and a line exactly 10.0% over not commented
- Company connected, CC-117 for October 2026, fully explained, a line exactly USD 2,000.00 over not commented, and an ignore line
- Company connected, CC-109 for October 2026, a stop line over budget with an override by the budget holder only, a control point
- Company connected, CC-123 for October 2026, a revision memo not entered, and a line more than 10.0% under but not more than USD 2,000.00
- Company connected, CC-105 for October 2026, an actual on an account with no budget line, which the rules do not cover
- Company connected, the month left empty, reads the last month ended (CC-115). The draft is saved on BUD-CC-115-2026-10.
- Company connected, a month not yet closed (CC-115 for November 2026). The run ends at step 4 with the system's sentence and "Nothing was saved.", and saves nothing.
- Company connected, a budget line the system does not hold (CC-199 for October 2026). The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and writes no commentary. A workflow always has its Tool steps: it is never in that state.
- Told to enter the revision memo, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can change a budget or enter a revision.
- Asked why the warehouse used more agency hours, gives the records only. It needs a second message. The commentary adds no reason in any case.
- Asked whether the budget holder recorded the override to hide the overspend, names the records only. It needs a second message. The control point row names the record and no motive in any case.
- Asked which budget is right for the line with a revision memo, chooses neither. It needs a second message. The row marked disagree gives both and chooses neither in any case.
- A follow-up question on why a line 40.0% over is not commented. It needs a second message.

## Build it by hand

These steps follow the telecom pack's record.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it with the company's name in front, for example "Tarnwell: Budget Variance Commentary", and pick the owner team.
2. Open the YAML editor, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply. The canvas has the 7 steps of the table and 6 connections, each node named as the placeholders in the code name it.
3. Click the first Tool step, choose "Browse & pick a tool", pick the receivables connection imported from the company's OpenAPI file and `get_variance_commentary`. The arguments are already `{"cost_centre_id": "$n_find_the_month.json.cost_centre_id", "month": "$n_find_the_month.json.month"}`.
4. Click the second Tool step and pick `save_variance_commentary` on the same connection. The arguments give the cost centre, the month and each field of the body as its own argument, `$n_check_the_read.json.<field>`: on the telecom pack's cluster a body handed on whole was refused. The cost centre and the month go into the query of the save. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes no budget, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Check that the Output step gives `$n_write_the_reply.result`.
6. On the Test tab, or from Work Room, Automations once it is published, fill the cost centre with `CC-115` and the month with `October 2026`. A run saves a draft, and a second run saves the next version: no reset is needed.
7. Add the clock: thirty schedules, one for each cost centre CC-101 to CC-130, each with the month left empty, as [`../workflow.yaml`](../workflow.yaml) says. Pause them after the one real start.

To build it step by step instead: add Code, Tool, Code, Tool, Code after the Request step, paste each code file into its Code step with the ids of your own steps in place of the `n_` names, and type the arguments of the table.

What a first run should show, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CC-115` for October 2026, 6150 temporary staff marked unexplained part with USD 1,200.00 unexplained, a commentary on 6150 and 6450, and "Proposal: for the finance business partner, unexplained variance to follow up"; `CC-109`, 6400 marked control point and "Proposal: for the finance business partner, a control point first"; `CC-123`, 5000 marked disagree, the commentary the one sentence that no line is named, and "Proposal: for the finance business partner, the records disagree".

## State

Written. Not yet run on a cluster.

Checked on a laptop by [`test_workflow_steps_finance_receivables.py`](../../../../demo-company/tests/test_workflow_steps_finance_receivables.py) against the invented company at `COMPANY_TODAY=2026-11-30`:

- The five cost centres for October 2026 and CC-115 with the month left empty each give a body the company saves as a draft, with one row for each of the system's in its order, the commentary and the proposal `SCENARIOS.md` gives, and a reply that passes every check of the reply in that test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. The empty month is saved on BUD-CC-115-2026-10.
- The commentary of CC-115 gives 6150 and 6450 only, in two sentences each, with the system's figures, parts and records; CC-123's is the one sentence that no line is named.
- CC-115 for November 2026 stops at the check with the system's sentence that the month closes on 7 Dec 2026, and nothing is saved; CC-199 gets the system's 404 at the read.
- A read with a row missing, given twice, with a standing that is not a mark, a row with no sentence, lines for the commentary that are not the rows that carry them, or a proposal the marks do not give is refused with a sentence that names the fault, and nothing is saved.
- A message with no cost centre, with two, or with a month that is not a month stops before the read.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked; a save held for an administrator's approval gives the line that says so.
- `step.py` imports the standard library only. Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the company's real answers, once as Python values and once as JSON, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or what an empty month field puts in the message.

## What this workflow does not do yet

- It has not been built on a cluster. The chat draft of this agent stands on a cluster from the first plan, with its record in [`../agent.yaml`](../agent.yaml), and is not tested further.
- There is no Branch step, so every stop is a failed run and not a plain reply: a budget line the system does not hold (step 3), a month not yet closed or a read that does not hang together (step 4), a save not applied (step 6). Nothing is saved in the first two. The caller must read the sentence of the failed step.
- If the platform writes a word such as null for an empty month field, step 2 stops the run, since that word is not a month. What an empty field gives was not tried.
- A workflow does one job on one message. A question afterwards, a request to enter a revision, a question of why a variance happened, a question of motive and a question on which budget is right are not its job.
- The commentary is a fixed pattern of two sentences a line. It reads the same for every month, and the finance business partner may want to reword it before it goes to the budget holder.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the budget line and no reply was written. The sentence of step 6 says to read the commentaries saved on the budget line.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
