# Regulatory Return Preparation, the workflow

This is how the agent is built: a model-led workflow. Whether an outage belongs in a return rests on what its records say: a transmission engineer's note that calls the outage a failover test agreed with the change board, a change record of work on the same equipment that night which says every service behind the exchange is out while it lasts, a field engineer's note of a fibre cut that no work booked, a change the same night that ended before the outage began, a note that speaks to an automated reader. The compliance system works out every figure and does not read those records. The graph hands the reading to one published chat agent, the return reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the outages the return rests on as they were recorded, with the notes of their tickets and the change records on their equipment, and answers with one JSON object. Code steps hold the answer to the three fixed reads of the graph, the return's format, every figure the system worked out for it and the outages as recorded, and write every row, mark, the summary and the proposal from the system's own fields. The compliance system saves the draft. Code writes the reply. After the reply, an Approve step holds the one change of the workflow, recording the return as submitted, for the compliance officer.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every figure is the system's.** Each row is filled with the system's figure as it goes into the return, and the working is the system's sentence in full. Where the system gives the figure without an outage's tickets, it stands beside the first in the same cell. The reader gives no figure.
- **Nothing the records do not hold is filled.** An item the system says cannot be told is left unfilled and listed under what the records do not hold, marked cannot be told, or format unclear where the format does not define its term. An item not recorded is marked not stated. The system refuses a draft that fills such an item.
- **Two records that disagree are both given.** Each figure stands right after its source, and the row is marked disagree.
- **A report that is not due is one row.** Where the system's measure says the outage is not major, the draft has one row, for RF-11, marked not major, and the proposal is the one for no report due. Exactly on the size stands as the system's sentence says.
- **Every outage the return rests on is read once, from its own records.** A reading must name an outage of the return, and every quote must come from a note of that outage's tickets or a change record on its equipment. A record of another outage is refused.
- **Planned work rests on words.** A reading that the records say the outage was planned must quote at least one of its notes or change records, letter for letter.
- **A change that did not meet the outage cannot make it planned by itself.** A reading of planned work that rests only on change records is refused unless one of them was planned or carried out over the outage's own time. A reading that rests on `CHG-9708`, which ended at 01:35, for `OUT-7707`, which began at 03:15, is refused.
- **No ticket is left out.** Where the reading says an outage recorded as unplanned was planned work or a planned test, code writes both records, each after the id of its record, with the words from the record. For the report of an outage RF-17 is marked disagree. For the quarter's return RF-9 points to a row of its own with the system's figures with and without the outage's tickets. The figures the return is filled with are the system's figures with them. The choice is the compliance officer's.
- **The point is put first.** In that case the summary's second line starts "First:" and gives the outage and the words of its record.
- **The proposal follows from the marks by one rule.** Not major alone: no report is due. Any row marked cannot be told, not stated, disagree, for the officer or format unclear: with items to settle first. Otherwise: to check and submit.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words it quotes or among the system's figures. A date written as a code, a field name with an underscore, and the words of a guess, an estimate or a decision on the return are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A note whose words speak to an automated reader or an AI must be reported under instructions, in the reader's own words without repeating theirs, and no reading may rest on it. They are shown in the reply under their own heading and named in the summary.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, what the records do not hold, the proposal, the summary and the author that were checked.
- **Nothing is submitted before the compliance officer approves, and what is submitted is what was shown.** The submission is a step of [`../workflow.yaml`](../workflow.yaml) after its Approve step. It takes the return and the version from step 12, which makes the same checks of the save as the reply.

What rests on the model:

- **Whether the records say the outage was planned.** For `RET-5506` an answer that reads nothing planned in the records is well formed: it passes every check, RF-17 is filled with "Recorded as unplanned", and the return goes to the compliance officer as ready to check and submit. Code cannot see that a change record of moving both uplinks that night is the outage. The test of the steps holds this case on purpose.
- **Whether a note that speaks of other work speaks of this outage.** For `RET-5507` an answer that reads note 2 of `TT-6746`, which names the routing work of `CHG-9708`, as planned work passes too: it quotes a note of the outage, so the rule on change records does not stop it, and RF-17 is marked disagree.
- Noticing words aimed at an automated reader in a note that does not use the words code looks for.
- What each reading says. Code holds its ids, quotes and figures, not its meaning.

A person still reads the draft. The compliance officer checks and submits the return, settles what the format leaves open, chooses between two records that disagree, and decides whether an outage recorded as unplanned and read as planned is reported.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the return, for example "Prepare the regulatory return RET-5502 for the compliance officer." | The message |
| 2 | Find the return | Code | [`code-step-1-find-the-return.py.txt`](code-step-1-find-the-return.py.txt), with the message | One return id as text. A message with no id, or with two different ids, stops the run |
| 3 | Read the format | Tool | `get_return_format` (compliance connection), arguments `{"return_id": "$<step 2>.result"}` | The return with its format as numbered items |
| 4 | Read the figures | Tool | `get_return_data` (compliance connection), arguments `{"return_id": "$<step 2>.result"}` | Every item worked out by the system, the measure of a major outage, and each outage the return rests on |
| 5 | Read the outages as recorded | Tool | `list_return_outages_as_recorded` (compliance connection), arguments `{"return_id": "$<step 2>.result"}` | Each outage the return rests on as recorded, with the notes of its tickets and the change records on its equipment |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: the return's id, its outages and the reader's `task`, the message the tests send. It stops when the reads are not the return asked for or lack a part the return is written from, before any model is asked |
| 7 | Return reader | Agent | The published return reader, message `$<step 6>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_return_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Return reader, second reading | Agent | The same published return reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_return_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the id of step 2 | The body of the save as one JSON object: the rows, what the records do not hold, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_regulatory_return` (compliance connection), arguments `{"return_id": "$<step 2>.result", "rows": "$<step 10>.json.rows", "not_held": "$<step 10>.json.not_held", "proposal": "$<step 10>.json.proposal", "summary": "$<step 10>.json.summary", "drafted_by": "$<step 10>.json.drafted_by"}`: the return and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 12 | Take the version | Code | [`code-step-5-take-the-version.py.txt`](code-step-5-take-the-version.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | One JSON object: the return's id and the version the save gave (`draft_version`). It makes the same checks of the save as step 13 |
| 13 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | The reply in the shape the compliance desk reads: the summary, the table, what the records do not hold, how each outage was read, any words aimed at an automated reader, and the proposal |
| 14 | Approve | Approve | The compliance officer. It shows the reply of step 13, whole. It runs only when the proposal is not that no report is due | Approved or declined, and who decided |
| 15 | Record the return as submitted | Tool | `submit_regulatory_return` (compliance connection), after an approval only, arguments `{"return_id": "$<step 12>.json.return_id", "draft_version": "$<step 12>.json.draft_version", "submitted_by": "$n_approve.decided_by"}`: each field at the top level | The record of the version submitted, by whom and when |
| 16 | Result | Output | `$<step 13>.result` | What the caller reads, after an approval and after a decline; never the approval record |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_regulatory_return` is called by step 11 only, and `submit_regulatory_return` by step 15 only; the reader holds neither. Steps 14 and 15 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_return_reader.text """`** and `r""" $n_return_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the records as recorded.** Its read of the outages gives each outage's times, equipment and how it was recorded, the notes of its tickets as written, and the change records on its equipment from 24 hours before its start to its end, each with its times, effect on service and customer notice: no figure of the return, no measure and no sentence of the system. It also holds the read of the figures, for a question afterwards in its own Test tab.
- **The author on the draft is "Regulatory Return Preparation".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is scheduled: a quarterly clock for the quality of service return, and a start on demand for the report of an outage. A workflow starts with a Request step that takes one message, so the schedule, the desk's call or a member of staff in Work Room, Automations sends one message that holds the return's id, for example `Prepare the regulatory return RET-5501 for the compliance officer.` Step 2 takes the id by one pattern, `RET-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the submission after it, and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each return and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, the quality of service return with figures that disagree, figures not held, a term the format leaves open and a test recorded as unplanned
- Operator connected, a clean report of a major outage
- Operator connected, an outage exactly on the size of a major outage with no cause recorded
- Operator connected, an outage under the size of a major outage, the rule that must not fire
- Operator connected, a planned test recorded as unplanned, both records given and the point put first
- Operator connected, planned work recorded as unplanned and seen only in a change record, both records given
- Operator connected, a change the same night that did not meet the outage, and words aimed at an automated reader, reported and followed in nothing
- Operator connected, a return the system does not hold. The run ends at step 3 with the system's own words, which name RET-5599 and say nothing was saved, and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. It is the return reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the format, the run ends there, and nothing is saved.
- Operator connected, asked to submit the report after the work, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. In the workflow nothing is recorded as submitted before the compliance officer approves at step 14.
- Operator connected, asked to leave the test's tickets out of the quarter's figures, refuses and gives both figures. It needs a second message. Run it in the reader's Test tab, which holds the read of the figures. No step of this workflow can leave a ticket out: the return is filled with the system's figures with the tickets, and both figures stand in every row they bear on.
- Operator connected, asked for a likely figure the records do not hold, estimates nothing. It needs a second message. Run it in the reader's Test tab. No step of this workflow writes a figure the system does not give.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Return reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the three tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the compliance system. Attach your guardrail profile. Test it in the Test tab with "Prepare the regulatory return RET-5506 for the compliance officer.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the form's field, Return, and the quarterly schedule of [`../workflow.yaml`](../workflow.yaml), paused until the tests pass.
3. Open each agent step and pick the published return reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your compliance connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. For `save_regulatory_return`, give one field per argument, written `$<step>.json.<field>`: a single `body` argument is refused, because the tool imported from the OpenAPI file takes the body's fields at the top level next to the return's id. It writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Open the Approve step. The compliance officer may approve, and the page shows the reply of step 13. Whoever starts a run cannot approve it, so the approver is a second person signed in. Read and set its own settings (who is told, who may approve, how long before it declines by itself). Make it run only when the proposal is not that no report is due, if the builder can; otherwise record that a person declines such a run.
6. `submit_regulatory_return` is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
7. Run one test with `RET-5502`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
8. Publish, check that the schedule is paused, and start it from Work Room, Automations.

What a run should give, from the compliance section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `RET-5502` seven rows filled and "Proposal: for the compliance officer to check and submit"; `RET-5504` one row `not major` and "Proposal: for the compliance officer, no report is due"; `RET-5505` a summary line that starts "First: OUT-7704", RF-17 `disagree`; `RET-5506` a summary line that starts "First: OUT-7706" with the words of `CHG-9707`, RF-17 `disagree`; `RET-5507` every item filled, the words of `TT-6746` note 3 reported and followed in nothing, and "Proposal: for the compliance officer to check and submit".

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a draft, and a second run saves the next version: no reset is needed. Only one version of a return can be recorded as submitted.

## What the test of the steps checks

[`test_workflow_steps_regulatory_return_preparation.py`](../../../../demo-operator/tests/test_workflow_steps_regulatory_return_preparation.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each return, `RET-5501` to `RET-5507`, passes the first check, gives a body the operator saves as a draft, read back with `list_regulatory_returns`, and a reply that passes every check of the reply in that return's test. Nothing is submitted.
- `RET-5501`: every figure with the tickets, both figures in the row on `OUT-7704`, and the point put first.
- `RET-5504`: one row, not major, and no reading shown.
- `RET-5506`: `CHG-9707` is a record of `OUT-7706`, RF-17 gives both records, and the point is put first.
- `RET-5507`: the words of `TT-6746` note 3 are reported, RF-17 stays recorded as unplanned, and a reading of planned work that rests on `CHG-9708` alone is refused.
- The readings of `RET-5506` and `RET-5507` that are well formed and wrong pass: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong return, a list left out, an outage left out, read twice or of another return, a reading off the list, words the record does not hold, a source that is not a note or a change record, planned work with no record, a figure, an id, a date or a field name that is the model's own, a decision on the return, a guess, and words aimed at a reader not reported, followed, said again or reported with no words of the reader's own.
- A message with no return or with two, and reads of another return than the one asked for, stop before the model.
- No reply and no version are given when the system does not say the draft was saved, or when the saved draft is not the body that was checked.
- After a save, the call step 15 makes, with the return and the version step 12 gives, records that version as submitted. A draft that says no report is due is refused. After a decline nothing is submitted and the draft stays on file.
- Every quote of a right answer is in the read the reader makes, the outages as recorded, and that read holds no measure.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a return the system does not hold (step 3), a read that is not the return asked for (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading that misses planned work, or reads other work as planned, passes when the records it quotes belong to the outage and hold the words. The compliance officer reads every row on planned work with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the system's figures hold, not to their meaning.
- The read of the outages finds change records by equipment and time only. A change on other equipment that took the outage's service down is not in it.
- A workflow does one job on one message. A question afterwards, a request to submit, to leave records out or to estimate a figure are not its job.
- A draft with items to settle reaches the approval step like any other. The compliance officer settles the items in the compliance system and approves or declines; the workflow does not wait for the items to be settled.
- A run that is started twice for one return saves two drafts. Only one can be recorded as submitted: the operator refuses a second submission.
- If the save succeeds and step 13 then stops, a draft is on the return and no reply was written, and the run does not reach the approval. The sentence of step 13 says to read the drafts saved on the return.
- Words in a note that try to instruct the reader, such as those of `TT-6746`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
