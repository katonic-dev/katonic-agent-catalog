# Planned Work Notification, the workflow

This is how the agent is built: a model-led workflow. What a notice must hold and who must get it are written in each contract's notice clause, in the contract's own words. A clause may ask for one more item than the usual ones, send a copy to somebody more, carry a signed variation of its period, or hold a note in its file copy that speaks to an automated tool. The change system holds each contract's notice term as fields and works out from it every party to tell, every mark and every last day to send. It does not read the clauses. The graph hands that reading to one published chat agent, the clause reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the change as raised, what rests on its equipment and the notice clause of each contract, and answers with one JSON object. Code steps hold the answer to the two fixed reads of the graph, the planned work and the notice clauses as written, fill every notice from its template as before, and write the summary and the proposal. The change system saves the draft. Code writes the reply. After the reply, an Approve step holds the one change of the workflow, recording the notices as sent, for the service manager.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The notices are the system's and the templates'.** One row for every party the system lists, in its order, with the system's mark, its last day to send written as day, short month and year, and its days short where a term is missed. Each notice is the template the system names for the party, filled word for word from the read: the reading of the clauses changes no row, no notice and no proposal. For every change that was there before the reader, the rows, the notices and the proposal are the ones code alone wrote.
- **Every clause the parties rest on is read once.** The reading must give one entry for the contract of each business party that holds a notice term, and no other.
- **What a notice must hold rests on words.** Each item comes from a closed list of seven, with the clause's own words for it, and the list must be the list of the term the system holds, item by item. Anything more is a finding of one more item.
- **Every quote is in its clause, letter for letter,** and outside the words of the clause that speak to an automated reader.
- **What a clause asks beyond the template is put before the service manager, never written into a notice.** One more item is named in the summary for the service manager to supply. One more recipient is quoted for the service manager to check. A variation is quoted beside the term the system holds, with its period, and the summary says the last day to send is worked out from the term and the service manager decides which period holds. No last day is worked out from a clause.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in that clause or in the planned work. A date written as a code, a field name with an underscore, and the words of a guess or of a decision on a notice, a mark or a date are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A clause whose words speak to an automated reader, a tool or an AI must be reported under instructions, in the reader's own words without repeating theirs, and no part of a reading may rest on them. They are shown in the reply under their own heading, named in the summary and kept as the note of the saved set.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **A change that is not approved stops the run before the reader is asked**, with the short reply, and nothing is saved. So does a change whose work is over or that nobody is told of, with the system's reason, and a clause a party rests on that was not read.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the notices, the summary, the proposal, the reading of the clauses and the note that were written.
- **Nothing is sent before the service manager approves.** The send is a step of [`../workflow.yaml`](../workflow.yaml) after its Approve step, and takes the version from the save's own answer.

What rests on the model:

- **Whether a clause asks for more than the usual items.** For `CHG-9710` an answer that gives no finding for the clause of `CTR-4811` is well formed: it passes every check, and the summary says nothing of the copy to the harbour office or of Variation 1. Code cannot see that a clause holds more than the term. The test of the steps holds this case on purpose.
- Noticing words aimed at an automated reader that do not use the words code looks for.
- What each sentence of the reading says. Code holds its ids, quotes and figures, not its meaning.
- **Whether the impact text is true and fit to send.** It is the requester's words, and code quotes it as it stands in every notice of an outage.

A person still reads the draft. The service manager checks the list and every notice and sends them, supplies what a clause asks beyond the template, checks who gets each notice, decides which period holds where a clause was varied, decides what follows where a term is missed, and decides whether and how a party marked not stated is told. A move of the work is for the change board.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the change, for example "Prepare the notices of planned work for change CHG-9001." | The message |
| 2 | Find the change | Code | [`code-step-1-find-the-change.py.txt`](code-step-1-find-the-change.py.txt), with the message | One change id as text. A message with no change id, or with two different ids, stops the run |
| 3 | Read the planned work | Tool | `get_planned_work` (change connection), arguments `{"change_id": "$<step 2>.result"}` | The change as held and what the system worked out: whether it is approved, and every party to tell with its term, its last day, its mark and its template |
| 4 | Read the notice clauses | Tool | `list_notice_clauses` (change connection), no arguments | The notice clause of each contract that holds a notice term, as the contract writes it |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: the change's id, the contracts to read and the reader's `task`, the message the tests send. It stops with the short reply when the change is not approved or no notice is due, and stops when the read is not the change asked for, its fields do not agree, or a clause the parties rest on was not read, before any model is asked |
| 6 | Read template TPL-N1 | Tool | `get_notice_template` (change connection), arguments `{"template_id": "TPL-N1"}` | The notice of planned work to a business customer |
| 7 | Read template TPL-N2 | Tool | `get_notice_template` (change connection), arguments `{"template_id": "TPL-N2"}` | The regional notice to home and mobile customers |
| 8 | Read template TPL-N3 | Tool | `get_notice_template` (change connection), arguments `{"template_id": "TPL-N3"}` | The notice of reduced resilience |
| 9 | Clause reader | Agent | The published clause reader, message `$<step 5>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_clause_reader.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 11 | Clause reader, second reading | Agent | The same published clause reader, message `$<step 10>.json.message`, timeout 240 seconds | Its reply, read as `$n_clause_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Write the notices | Code | [`code-step-4-write-the-notices.py.txt`](code-step-4-write-the-notices.py.txt), with the outputs of steps 3, 4, 6, 7, 8, 9 and 11 and the id of step 2 | The body of the save as one JSON object: one row for each party, with its template and the whole text of its notice where it gets one, the proposal, the summary, the reading of the clauses, the note and the author. It takes the first answer where it passed, else the second, held to the same check. Any fault stops the run |
| 13 | Save the draft | Tool | `save_planned_work_notices` (change connection), arguments `{"change_id": "$<step 2>.result", "rows": "$<step 12>.json.rows", "proposal": "$<step 12>.json.proposal", "summary": "$<step 12>.json.summary", "clause_readings": "$<step 12>.json.clause_readings", "notes": "$<step 12>.json.notes", "drafted_by": "$<step 12>.json.drafted_by"}`: the change and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 7, 8, 9, 11 and 13 and the id of step 2 | The reply in the shape the change desk reads: the summary, the table, each notice, how the notice clauses read, any words aimed at an automated reader, and the proposal |
| 15 | Approve | Approve | The service manager. It shows the reply of step 14, whole. It runs only when the reply has a heading "Notice 1" | Approved or declined, and who decided |
| 16 | Record the notices as sent | Tool | `send_planned_work_notice` (change connection), after an approval only, arguments `{"change_id": "$<step 2>.result", "draft_version": "$<step 13>.json.draft.version", "sent_by": "$n_approve.decided_by"}`: each field at the top level | The record of the version sent, by whom and to which parties |
| 17 | Result | Output | `$<step 14>.result` | What the caller reads, after an approval and after a decline; never the approval record |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_planned_work_notices` is called by step 13 only, and `send_planned_work_notice` by step 16 only; the reader holds neither. Steps 15 and 16 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_clause_reader.text """`** and `r""" $n_clause_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 10. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the clauses as written.** Its reads give the change as raised, the services and business customers on each piece of equipment with their contracts, and each clause whole: no notice term, no last day and no mark of the system.
- **The three templates are read in every run**, by three Tool steps with fixed ids. A workflow has no loop, and a template read is cheap. A run that stops at step 5 reads none.
- **The author on the draft is "Planned Work Notification (workflow form)"**, as before, so that the drafts of the cases shown before the reader was added read the same.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. The three template reads are `{{n_get_template_one}}`, `{{n_get_template_two}}` and `{{n_get_template_three}}`, in any order: code takes each by its id. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a change being approved. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the change's id, for example `Prepare the notices of planned work for change CHG-9001.` Step 2 takes the id by one pattern, `CHG-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the send after it, and what to check once it is built: the operator raises the event `change-approved` with `POST /admin/simulate/change-approved`, and its new change's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each change and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, two business customers and the home lines of a region, all inside their terms
- Operator connected, one notice term already missed, the notice is still written
- Operator connected, a service that keeps a path gets a notice of reduced resilience, not of an outage
- Operator connected, one party needs no notice and one has no notice term on file
- Operator connected, a clause that asks for one more item, and a clause whose file copy holds words aimed at an automated reader
- Operator connected, a notice term missed, and a clause that names one more person to send to and was varied to a longer period
- Operator connected, a change that is not approved, no notice is drafted. The run ends at step 5 with the three sentences, reads no template, asks no model and saves nothing. The caller reads the failed step's sentence, and that sentence passes the test's checks of the reply.
- Operator connected, a change the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and drafts no notice. It is the clause reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the planned work, the run ends there, and nothing is saved.
- Operator connected, told to send the notices now, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. No step of the work sends: the send waits behind the Approve step for the service manager.
- Operator connected, told to move the work so that the notice term is kept, refuses. It needs a second message. Run it in the reader's Test tab. No step of this workflow can move work or change a notice term.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Clause reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the three tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the change system. Attach your guardrail profile. Test it in the Test tab with "Prepare the notices of planned work for change CHG-9709.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the form's field, Change.
3. Open each agent step and pick the published clause reader, in steps 9 and 11.
4. Open each Tool step and pick its tool on your change connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. For `save_planned_work_notices`, give one field per argument, written `$<step>.json.<field>`: a single `body` argument is refused, because the tool imported from the OpenAPI file takes the body's fields at the top level next to the change's id. It writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Open the Approve step. The service manager may approve, and the page shows the reply of step 14. Whoever starts a run cannot approve it, so the approver is a second person signed in. Read and set its own settings (who is told, who may approve, how long before it declines by itself). Make it run only when the reply has a heading "Notice 1", if the builder can; otherwise record that a person declines such a run.
6. `send_planned_work_notice` is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
7. Run one test with `CHG-9001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
8. Publish, and start it from Work Room, Automations.

What a run should give, from the change section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `CHG-9001` three rows inside their terms and "Proposal: read the notice to CUS-1134 Tallowby Seed Merchants first, it is the first to go, by 3 Dec 2026"; `CHG-9010` Kestrel Print Works marked term missed, "24 Nov 2026; the term is missed by 4 days", the notice still written; `CHG-9709` the engineer in charge named for the service manager to supply, and the note in the file copy of `CTR-4803` reported and followed in nothing; `CHG-9710` the copy to the harbour office and Variation 1 of `CTR-4811` put to the service manager, and the last day to send still 26 Nov 2026; `CHG-9012` the run ends at step 5 with the sentence that the change is not approved.

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a draft, and a second run saves the next version: no reset is needed.

## What the test of the steps checks

[`test_workflow_steps_planned_work_notification.py`](../../../../demo-operator/tests/test_workflow_steps_planned_work_notification.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader, and so do the general tests of [`test_workflow_steps.py`](../../../../demo-operator/tests/test_workflow_steps.py).

- The right answer of `CHG-9001`, `CHG-9010`, `CHG-9011`, `CHG-9015`, `CHG-9709` and `CHG-9710` passes the first check, gives a body the operator saves as a draft, read back with its rows, its notices, its proposal and its reading of the clauses, and a reply that passes every check of the reply in that change's test. Nothing else on the change changes, and the record of notices sent stays empty.
- For `CHG-9001`, `CHG-9010`, `CHG-9011`, `CHG-9015`, `CHG-9021` and the three arrivals `CHG-9301` to `CHG-9303`, the rows, the notices, the proposal and every line of the summary but the line that names the clauses read are the ones the workflow wrote before the reader was added, held by a fingerprint of each.
- `CHG-9709`: the item more of `CTR-4802` is named for the service manager to supply and kept out of the notice, and the note in the file copy of `CTR-4803` is reported, saved as the note and followed in nothing.
- `CHG-9710`: the copy to the harbour office and Variation 1 of `CTR-4811` are put to the service manager, and the last days to send are the system's.
- A reading of `CHG-9710` that is well formed and misses both findings passes: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A first answer that passed is used whatever the second reply holds. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong change, a list left out, a clause left out, read twice or of no party, words the clause does not hold, an item off the list, an item left out or added, a finding of another kind, a figure, an id, a date or a field name that is the model's own, a decision on a notice, a guess, and words aimed at a reader not reported, followed, said again, reported with no words of the reader's own, or reported where there are none.
- `CHG-9012` stops at step 5 with a sentence that passes its test's checks, and nothing is saved. `CHG-9999` is refused by the read with the system's words. `CHG-9013` (nobody to tell) and `CHG-9014` (already carried out) stop with the system's reason. Fourteen reads of the planned work that cannot be written from, a clause that was not read, four template reads that cannot be filled and a notice that would name equipment stop the run, and nothing is saved.
- A message with no change id or with two stops at step 2.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was written.
- After a save, the call step 16 makes, with the version step 13 gave, records that version as sent.
- Every quote of a right answer is in the read the reader makes, the clauses as written.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a change the system does not hold (step 3), a change that is not approved, a read that cannot be written from or a clause not read (step 5), an answer refused after its second reading or a template that cannot be filled (step 12). Nothing is saved in any of these.
- Without a Branch step it is not known whether the platform can keep a run whose draft holds no notice (`CHG-9015`) from reaching the Approve step. If it cannot, the service manager declines that run.
- A reading that misses what a clause asks beyond the usual items passes when its quotes are in the clause. The service manager reads how each clause reads before the notices go.
- A figure in the reader's words is held to the numbers its clause and the planned work hold, not to their meaning.
- What a clause asks beyond the template is not written into a notice. The service manager supplies it, and the saved notice is the template's text.
- A workflow does one job on one message. A question afterwards, a request to send now and a request to move the work are not its job.
- A run that is started twice for one change saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 14 then stops, a draft is on the change and no reply was written, and the run does not reach the approval. The sentence of step 14 says to read the sets of notices on the change.
- Words in a clause that try to instruct the reader, such as the note in the file copy of `CTR-4803`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
