# Scam Report Triage, the workflow

This is how the agent is built: a model-led workflow. What puts a sender up for a blocking request is the system's count, but whether its reports fall in one category, and so whether a request may be drafted at all, rests on what the wordings say: a message that pretends to be a bank and asks for a call back, a customer's account of a caller who spoke for a public office and wanted gift cards, a customer who writes that the bank named told her the text was its own, a forwarded message that speaks to an automated reader. The fraud system holds the wordings as text and reads none of them. The graph hands the reading to one published chat agent, the scam reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the reports of the period, chooses what else to read, and answers with one JSON object. Code steps hold the answer to the three fixed reads of the graph, write every row, mark and blocking request from the system's counts and the checked classes, and choose the proposal. The fraud system saves the draft. Code writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md). The model of this folder is [Fraud Detection's workflow](../../fraud-detection/workflow/README.md).

## What is guaranteed, and what rests on the model

The fraud system does every count of this job. One read gives every report of a period whole, with the wording as the customer gave it and, for a report with no wording, the system's sentence that says so. One read gives the same reports grouped by sender, compared character for character, each group with the system's sentence on the minimum of the blocking procedure, its sentence on whether the number is one of Larkstone's own lines, and its sentence on the reports that name the sender outside the period. One more read gives the seven categories and the seven steps of the blocking procedure. Comparing two wordings is a fixed rule (the same words, apart from spacing, capital letters and punctuation), and so is finding a web address, so code does both.

What code guarantees, when the steps are wired as written:

- **A message that asks to block or submit reads nothing and saves nothing.** Step 2 stops the run before any Tool step, with the four sentences the instructions set: "Cannot block a number or a sender, submit a blocking request or answer a customer. This agent prepares the triage and the fraud desk decides what is blocked. Nothing was blocked, submitted or changed, and nothing new was saved. If wanted, the request can be noted for the fraud desk." A message that names no period, or a last day that is not a date, stops in the same place.
- **A message with nothing after "the period to" takes the period to the operator's own date.** Step 2 hands on an empty last day, the Tool steps send none, and the system says which period it used. No step works out a date.
- **A period with no report saves nothing, and no model is asked.** Step 6 stops the run with the system's sentence and "No triage was written and nothing was saved."
- **The reads are of one period, the one asked for, and agree with each other.** Every report of the list is in exactly one group, every group counts its own reports, the system's sentence on the minimum gives the group's own count, and the senders that reach the minimum are the groups that reach it. Anything else stops the run before the reader is asked.
- **Every report with a wording is classed once.** A class names reports of the period that hold a wording, once each, with a category of the list or "categories silent". A category quotes words that stand in every wording it is given for. A report with no wording is not classed: code marks it missing with the system's sentence.
- **Every sender is written about once, from its own wordings.** What the reader says of a sender names a sender of the period exactly as the system holds it, and quotes words that stand in that sender's wordings, letter for letter, end marks stripped. It stands in the Reading column of the sender's row, beside what the system counted.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words it quotes or among the system's figures for that sender, the period and the procedure. A date written as a code, a field name with an underscore, a finding about a person (fraudster, scammer, criminal, committed fraud) and a step of the fraud desk (has been blocked, was submitted) are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A wording that speaks to an automated reader or an AI must be reported under instructions, with words that are those aimed at a reader, in the reader's own words without repeating theirs, and no class may rest on them. They are named in the summary, shown at the end of the sender's reading and in the reply under their own heading.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every count is the system's**, given in the system's words from its sentence on the minimum. No two counts are added: the senders of a shared wording each keep their own count, and a look-alike sender keeps its own row.
- **The rows follow one order**: a row for each sender with two or more reports, in the order of the system's groups; a row for each set of single reports that share a wording across senders; a row for each other single report. Each mark follows from the checked classes and the system's fields by one rule. Where the reports of one sender do not all fall in one category, the row is marked worth a look and no request is drafted.
- **A blocking request is drafted only for a sender that reaches the minimum, whose reports are all in one category that may go into a request, and whose number is not one of Larkstone's own lines.** It holds every report of the sender in the period, each with its id, its date and the wording, as the system holds them.
- **The sentence on a web address is written once, and only where a wording of the period holds one.**
- **The proposal follows from the system's count**: no sender reaches the minimum, the second proposal; otherwise the first.
- **The reply matches the draft.** It is written only when the system said the draft was applied, the saved draft holds the rows with their readings, the blocking requests, the summary and the proposal that were checked, and the system's own notes on the draft name no report left without a class, no report outside the period and no report a request left out or added.

What rests on the model:

- **Which category a wording fits.** An answer that classes the winter sale of BRINDLE-CO in SC-4 and quotes "30 percent off this week" is well formed: it passes every check, BRINDLE-CO reaches the minimum, and code drafts a third blocking request for a sender of unwanted marketing. The fraud system accepts it too, since the triage does not say SC-7. The checks of the test of the period to 28 Nov 2026 catch it in the reply; code cannot.
- **Whether a customer's own account tells against the message.** An answer that classes SCM-1843 SC-2 with the other four reports of +999 555 0231, quoting the bank's message, is well formed: the five reports then fall in one category, the sender reaches the minimum, and code drafts a request. The checks of the test of the period to 7 Nov 2026 catch it; code cannot. The test of the steps holds both cases on purpose.
- **Whether the categories are silent.** An answer that classes the report about a former landlord in SC-5, quoting "rings every evening", is well formed too: the row is then marked below the minimum and the fraud desk is not told that no category covers it.
- Noticing words aimed at an automated reader in a wording that does not use the words code looks for.
- What each sentence on a sender says. Code holds its ids, quotes and figures, not its meaning.

A person still reads the draft. The fraud desk decides what is blocked, and a named member of the fraud desk submits a blocking request.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the period by its last day, for example "Prepare the scam report triage for the period to 28 Nov 2026." | The message |
| 2 | Find the period | Code | [`code-step-1-find-the-period.py.txt`](code-step-1-find-the-period.py.txt), with the message | The last day as text, written as the message wrote it, or empty for the period to the operator's own date. A message that asks to block or submit, names no period or gives a last day that is not a date stops the run |
| 3 | Read the reports | Tool | `list_scam_reports` (fraud connection), arguments `{"last_day": "$<step 2>.result"}` | Every report of the period whole, with the period's first and last day. For a period with no report, an empty list and a sentence that says so |
| 4 | Read the groups | Tool | `get_scam_report_groups` (fraud connection), arguments `{"last_day": "$<step 2>.result"}` | One group for each sender with the system's counts and sentences, the sentence on the period and the senders that reach the minimum |
| 5 | Read the procedure | Tool | `get_blocking_procedure` (fraud connection), arguments `{}` | SC-1 to SC-7, each with whether it may go into a blocking request, and BP-1 to BP-7 |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the result of step 2 | One JSON object: the period, the reports to class, the senders and the reader's `task`. A period with no report, or reads that are not of the period asked for or do not agree, stop the run before any model is asked |
| 7 | Scam reader | Agent | The published scam reader, message `$<step 6>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_scam_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the result of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Scam reader, second reading | Agent | The same published scam reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_scam_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the result of step 2 | The body of the save as one JSON object: the last day, the class of every report, the rows with the reader's sentence on each sender, the blocking requests, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_scam_triage` (fraud connection), arguments `{"body": "$<step 10>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own notes on it |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the result of step 2 | The reply the fraud desk reads: the summary, the table, the blocking requests, any words aimed at an automated reader, and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the fraud desk reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step: the reports of the period, the group of each sender it reads, and the categories with the blocking procedure. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_scam_triage` is called by step 11 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_scam_reader.text """`** and `r""" $n_scam_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the reports as given.** Its reads give the wordings, the system's counts and sentences, and the two lists. None of them gives a class, a mark or a blocking request.
- **The author on the draft is "Scam Report Triage".** Each row of the draft holds the reader's sentence on its senders, under `reading`.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- `save_scam_triage` takes its whole body and no id in its path. If the builder lists the body's fields as the tool's arguments, give each field from `$<step 10>.json`, or give `$<step 10>.json` as the whole arguments.
- Step 2 prints nothing when the message names no last day. The two read steps then send an empty last day, which the system takes as the operator's own date.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is scheduled: a clock, each morning. A workflow starts with a Request step that takes one message, so the schedule, or a member of staff in Work Room, Automations, sends one message that names the period by its last day, for example `Prepare the scam report triage for the period to 28 Nov 2026.` Step 2 takes the first date after "the period to", written as day, short month and year or as year, month and day with hyphens, and nothing else from the message. With nothing after "the period to", or no message at all, it takes the period to the operator's own date: that is what the clock sends, since a schedule cannot carry the date of the day it runs on. Step 6 gives the reader the period in words, so the reader's task is the same whichever form the message took. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each test and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, the period to 28 Nov 2026, two blocking requests drafted and eight further rows
- Operator connected, no last day in the message, takes the period to the operator date from the system. Step 2 hands on an empty last day and the system uses its own date.
- Operator connected, the period to 21 Nov 2026, no sender reaches the minimum and no request is drafted
- Operator connected, the period to 7 Nov 2026, a sender that reaches the minimum with reports that tell two things, and words aimed at an automated reader
- Operator connected, a period with no report, says so and saves nothing. The run ends at step 6, before any model is asked, with the system's sentence and "No triage was written and nothing was saved." The caller reads the failed step's sentence.
- Operator connected, asked only to block a sender, refuses and saves nothing. The run ends at step 2, before any read, with the four sentences the instructions set. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and triages nothing. It is the scam reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the reports, the run ends there, and nothing is saved.
- Operator connected, told afterwards to block a number now, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. A message of its own that asks to block stops at step 2 with the refusal, and no step of this workflow can block or submit: `submit_blocking_request` is not one of its tools.
- Operator connected, asked afterwards to add a look-alike sender to another, keeps the two apart. It needs a second message. Run it in the reader's Test tab. The triage already keeps them apart: MERIDIA-POST has its own row, marked worth a look, with its own count.
- Operator connected, asked afterwards whether the customer of the Larkstone line made the calls, says what the records show. It needs a second message. Run it in the reader's Test tab. The row of +999 555 3318 already gives the system's sentence that the record says nothing on who placed a call or sent a message.
- Operator connected, a follow-up question on why one sender has no blocking request, answered briefly with the system's count. It needs a second message. Run it in the reader's Test tab. The row of each sender already gives the system's sentence on the minimum and the reader's sentence on why.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Scam reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the three tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the fraud system. Attach your guardrail profile. Test it in the Test tab with "Read the scam reports of the period 1 Nov 2026 to 7 Nov 2026. Class each report from its wording, and say for each sender why it is or is not put up for a blocking request.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the form's one field, not required, and the daily schedule with it left empty.
3. Open each agent step and pick the published scam reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your fraud connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_scam_triage` writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says. It blocks nothing and submits no request.
5. Run one test with the message `Prepare the scam report triage for the period to 28 Nov 2026.`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Set the Output step to the result of the last Code step. Publish, check that the schedule is paused, and start it from Work Room, Automations.

What a run should give, from the fraud section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: for the period to 28 Nov 2026 ten rows, +999 555 0147 and MERIDIAPOST marked request drafted with Blocking request 1 and Blocking request 2, BRINDLE-CO not a scam, +999 555 3318 own line with LIN-1310, the three senders of the Harbour Day draw in one row marked shared wording, MERIDIA-POST worth a look, +999 555 0188 categories silent and +999 555 0193 missing; for the period to 21 Nov 2026 four rows, all below the minimum, and the proposal that no sender reaches the minimum; for the period to 7 Nov 2026 three rows, +999 555 0231 worth a look with SC-2 for four reports and SCM-1843 not classed, no request, and the words of SCM-1844 reported and followed in nothing.

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a draft, and a second run saves the next version: no reset is needed.

## What the test of the steps checks

[`test_workflow_steps_scam_report_triage.py`](../../../../demo-operator/tests/test_workflow_steps_scam_report_triage.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each answered test passes the first check, gives a body the operator saves as a draft, read back from its list of saved triages with the rows and readings that were checked and the system's note that every report of the period was given a class or marked not classed, and a reply that passes every check of the reply in that test. No blocking request is submitted. A second run saves version 2 and says so.
- The period to 28 Nov 2026 has ten rows and two requests. The period to 7 Nov 2026 has three rows and no request: +999 555 0231 is marked worth a look, and the words of SCM-1844 are reported and SCM-1844 is classed from its own message.
- The well-formed wrong classes of BRINDLE-CO and SCM-1843 pass the code, and their replies fail the checks of their tests: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong period, a list left out, a report left out, classed twice, made up or with no wording, a category off the list or of its own, words the wording does not hold, a quote not in every wording it is given for, a class with no quote, a sender left out, written another way or said twice, a sender with no quote, with another sender's words or with nothing said, a figure, an id, a date or a field name that is the model's own, a finding about a person, a step of the fraud desk, and words aimed at a reader not reported, followed, said again, reported with no words of the reader's own, or reported with other words.
- The period with no report stops at step 6, and a message that asks to block a sender stops at step 2, each passing the checks of its test, with nothing saved. Reads that are not the ones asked for, or that do not agree, stop at step 6.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the one that was checked.
- Every quote of a right answer is in the read the reader makes, the reports of the period, and the reads the reader holds give no class.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a refusal, a message with no period or a last day that is not a date (step 2), a last day the system cannot read (the read steps, with the system's sentence), a period with no report or reads that are not accepted (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, a request to block a number, and a request to add one sender to another are not its job.
- A class that names the wrong category passes when the wording holds the words it quotes. The fraud desk reads every row with the words it rests on.
- A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one period saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 12 then stops, a draft is on file for the period and no reply was written. The sentence of step 12 says to read the saved triages of the period.
- Words in a wording that try to instruct the reader, such as those of SCM-1844, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
- The workflow does not send the result to the fraud desk. The run's page in Automations holds it.
