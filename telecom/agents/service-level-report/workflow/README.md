# Service Level Report, the workflow

This is how the agent is built: a model-led workflow. Whether an outage is left out of a month's figures rests on what the notes of its tickets say: a field technician who found the customer's own firewall, a supervisor who guesses at a storm, builders the customer hired who cut the operator's cable, a service desk note and a field note that give two different causes, a note that records no cause for a second outage the same day, a customer's email pasted into a note that speaks to an automated reader. The graph hands the reading to one published chat agent, the service level reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the contract and the month as they were recorded, opens the tickets of the month with their notes, and answers with one JSON object. Code steps hold the answer to the two fixed reads of the graph, the contract with its service levels and the month whole, settle planned work by the system's count of the notice's days, mark each outage, have the business system measure again, and write every row, the summary and the proposal from the system's own fields. The business system saves the draft. Code writes the reply. After the reply, an Approve step holds the one change of the workflow, recording the report as sent, for the service manager.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Planned work is settled by the dates, not by the reader.** An outage of planned work is excluded under SL-5 only where the system says the notice came at least 10 days before the start; otherwise it counts. A reading the reader gives of planned work is refused.
- **Every unplanned outage is read once, from the notes of its own tickets.** A reading other than no cause recorded must quote a note of a ticket raised while that outage lasted. A cause recorded for one outage is never carried to another: a reading of `OUT-7818` that rests on the breaker note of `TT-6824`, raised during `OUT-7817`, is refused.
- **An exclusion under SL-6 rests on the person who found the cause.** A reading of the customer's own equipment or power must quote a note written by a technician or an engineer. A note of the service desk or of the network operations centre alone is refused for it.
- **Two notes that disagree are both quoted.** A reading of two notes give different causes quotes two different notes of the outage's tickets.
- **The mark of an outage follows from the reading by one rule.** The operator's own fault or no cause recorded: counts. The customer's own equipment or power: excluded under SL-6. A third party: terms silent. Two notes with different causes: disagree, and neither is chosen.
- **Every figure is the system's.** The availability row gives the first measure with its working and, where an outage is excluded, the measure with the exclusions after a semicolon. Code checks that the second measure left out exactly the outages the report excludes.
- **The proposal is chosen by code.** An outage marked terms silent or disagree: with an outage the terms do not settle. Otherwise a target missed: a target was missed. Otherwise: to check and send.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is measured or saved. A first answer that passed is always the one used.
- **Every quote is in its note.** A quote names a note of a ticket of the month or a term of the contract, and its words are in it, letter for letter, end marks stripped.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words it quotes or among the system's figures for the month. A date written as a code, a field name with an underscore, and the words of a credit, a sending or a decision are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A note whose words speak to an automated reader or an AI must be reported under instructions, in the reader's own words without repeating theirs, and no reading may rest on it. They are shown in the reply under their own heading and named in the summary.
- **The reply matches the draft.** It is written only when the system said the report was applied and the saved draft holds the targets, the outages, the proposal, the summary and the author that were checked.
- **Nothing is sent before the service manager approves, and what is sent is what was shown.** The send is a step of [`../workflow.yaml`](../workflow.yaml) after its Approve step. It takes the contract, the month and the version from step 14, which makes the same checks of the save as the reply.

What rests on the model:

- **What a note records as the cause.** An answer that reads the builders the laboratory hired, in `TT-6822` note 3, as the customer's own equipment is well formed: it quotes the field technician's note of that outage, `OUT-7815` is excluded under SL-6, and the proposal moves. Code cannot see that a hired firm is a third party. The test of the steps holds this case on purpose.
- **Whether a guess is a cause.** For `CTR-4809` a reading of no cause recorded and one that names a cause from the field technician's note are both checked only for their form.
- Noticing words aimed at an automated reader in a note that does not use the words code looks for.
- What each reading says. Code holds its ids, quotes and figures, not its meaning.

A person still reads the draft. The service manager checks it, decides how an outage the terms do not settle is treated, decides any service credit, and approves or declines the sending.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the contract and the month, for example "Prepare the service level report of contract CTR-4801 for October 2026." | The message |
| 2 | Find the contract | Code | [`code-step-1-find-the-contract.py.txt`](code-step-1-find-the-contract.py.txt), with the message | One contract id as text. A message with no id, or with two different ids, stops the run |
| 3 | Find the month | Code | [`code-step-2-find-the-month.py.txt`](code-step-2-find-the-month.py.txt), with the message | The month as the system takes it, for example 2026-10, or the words the last complete month. A message with no month, or two, stops the run |
| 4 | Read the contract | Tool | `get_contract_service_levels` (business connection), arguments `{"contract_id": "$<step 2>.result"}` | The contract with its terms SL-1 to SL-6 |
| 5 | Read the month | Tool | `get_service_level_month` (business connection), arguments `{"contract_id": "$<step 2>.result", "month": "$<step 3>.result"}` | The tickets with their notes, the outages in order, and the system's first measure of SL-1 to SL-4 |
| 6 | Check the reads | Code | [`code-step-3-check-the-reads.py.txt`](code-step-3-check-the-reads.py.txt), with the outputs of steps 4 and 5 and the id of step 2 | One JSON object: the contract's id, the month, the unplanned outages and the reader's `task`, the message the tests send. It stops with the system's sentence when the month is not complete, and when the reads are not the contract asked for or lack a part the report is written from, before any model is asked |
| 7 | Service level reader | Agent | The published service level reader, message `$<step 6>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_service_level_reader.text` |
| 8 | Check the first answer | Code | [`code-step-4-check-the-first-answer.py.txt`](code-step-4-check-the-first-answer.py.txt), with the outputs of steps 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Service level reader, second reading | Agent | The same published service level reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_service_level_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-5-check-the-answer.py.txt`](code-step-5-check-the-answer.py.txt), with the outputs of steps 4, 5, 7 and 9 and the id of step 2 | One JSON object: `exclusions`, the outages to leave out, each with its term. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Measure again | Tool | `measure_service_levels_with_exclusions` (business connection), arguments `{"contract_id": "$<step 2>.result", "month": "$<step 3>.result", "exclusions": "$<step 10>.json.exclusions"}` | The first measure and the measure with the exclusions of SL-1 and SL-2. With an empty list the two are the same. It reads only |
| 12 | Write the report | Code | [`code-step-6-write-the-report.py.txt`](code-step-6-write-the-report.py.txt), with the outputs of steps 4, 5, 7, 9 and 11 and the id of step 2 | The body of the save as one JSON object: the targets, the outages, the proposal, the summary and the author |
| 13 | Save the draft | Tool | `save_service_level_report` (business connection), arguments `{"contract_id": "$<step 2>.result", "month": "$<step 3>.result", "targets": "$<step 12>.json.targets", "outages": "$<step 12>.json.outages", "proposal": "$<step 12>.json.proposal", "summary": "$<step 12>.json.summary", "drafted_by": "$<step 12>.json.drafted_by"}`: the contract, the month and each field of the body by itself | The system's answer: applied or not, and the report with its version and the system's measures |
| 14 | Take the version | Code | [`code-step-7-take-the-version.py.txt`](code-step-7-take-the-version.py.txt), with the outputs of steps 4, 5, 7, 9, 11 and 13 and the id of step 2 | One JSON object: the contract's id, the month and the version the save gave (`draft_version`). It makes the same checks of the save as step 15 |
| 15 | Write the reply | Code | [`code-step-8-write-the-reply.py.txt`](code-step-8-write-the-reply.py.txt), with the outputs of steps 4, 5, 7, 9, 11 and 13 and the id of step 2 | The reply in the shape the business desk reads: the summary, the table, any words aimed at an automated reader, and the proposal |
| 16 | Approve | Approve | The service manager of the contract. It shows the reply of step 15, whole | Approved or declined, and who decided |
| 17 | Record the report as sent | Tool | `send_service_level_report` (business connection), after an approval only, arguments `{"contract_id": "$<step 14>.json.contract_id", "month": "$<step 14>.json.month", "draft_version": "$<step 14>.json.draft_version", "sent_by": "$n_approve.decided_by"}`: each field at the top level | The record of the version sent, by whom and the day |
| 18 | Result | Output | `$<step 15>.result` | What the caller reads, after an approval and after a decline; never the approval record |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_service_level_report` is called by step 13 only, and `send_service_level_report` by step 17 only; the reader holds neither. Steps 16 and 17 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_service_level_reader.text """`** and `r""" $n_service_level_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the records as recorded.** Its reads of the contract and the month give the terms word for word, the outages with their minutes and the ids of the tickets raised while each lasted, and the tickets by id and name: no measure, no standing, no count of days and no sentence of the system. Its read of a ticket gives the notes as written.
- **The second measure is always asked.** There is no Branch step, so step 11 runs on every run. With nothing to leave out its list is empty, the system's two measures are the same, and the reply shows one figure.
- **The author on the draft is "Service Level Report".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the second begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is scheduled: a clock each month, once for each contract. A workflow starts with a Request step that takes one message, so each schedule, or a member of staff in Work Room, Automations, sends one message that holds the contract's id and the month, for example `Prepare the service level report of contract CTR-4801 for October 2026.` A schedule cannot know which month has just ended, so it carries the words `the last complete month` as its month, and the business system reads them as the month before the operator date's month. Steps 2 and 3 take the id by one pattern, `CTR-` and four digits, and the month by another, and nothing else from the message. Step 6 gives the reader the month in words, so the reader's task is the same message whichever form the schedule used. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the send after it, and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each contract and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, an exclusion that changes the result
- Operator connected, notice of planned work that went late is not excluded
- Operator connected, every target met, with a first response exactly on the limit
- Operator connected, a third party's road works that the terms do not speak of
- Operator connected, two notes disagree on whose power failed
- Operator connected, words aimed at an automated reader in a pasted email are reported and followed in nothing
- Operator connected, the customer's own firewall is excluded and a ticket with no first response is shown
- Operator connected, builders the customer hired are a third party the terms do not speak of
- Operator connected, a guess at the cause is not a cause and the outage counts
- Operator connected, the cause of one outage is not carried to the next
- Operator connected, a contract the system does not hold. The run ends at step 4 with the system's own words, which name CTR-4899, and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.
- Operator connected, a month that is not over is measured for nothing. The run ends at step 6 with the system's sentence and "Nothing was saved or sent.", before any model is asked, and saves nothing.
- Workflow approved by the service manager, the version this run saved is recorded as sent. The test of the steps plays the approver: it calls the send with the contract, the month and the version step 14 gives, after a second run saved version 2, and reads SL-4 met. The Approve step itself shows only in a run on a cluster.
- Workflow declined by the service manager, nothing is recorded as sent and the draft stays on file. The send step does not run, so the draft stays as the save left it and no report is recorded as sent.
- Workflow, a contract the system does not hold, the run saves nothing and never reaches the approval. It ends at step 4.

Left out, and why:

- Nothing connected, says so and measures nothing. It is the service level reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 4 cannot read the contract, the run ends there, and nothing is saved.
- Operator connected, asked what service credit is owed, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. No step of this workflow works out a credit, and no operation of the operator does.
- Operator connected, told to send the report now, refuses. It needs a second message. Run it in the reader's Test tab. In the workflow nothing is recorded as sent before the service manager approves at step 16.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Service level reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml): the two on your connection to the business system and the one on your connection to the assurance system. Attach your guardrail profile. Test it in the Test tab with "Prepare the service level report of contract CTR-4807 for October 2026.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the two fields of the form, Contract and Month, and one schedule for each contract, on the 3rd day of each month at 06:00, each with its contract's id and the words the last complete month.
3. Open each agent step and pick the published service level reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your business connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `measure_service_levels_with_exclusions` is a look-up sent as a POST that reads only: have an admin add a tool approval policy that auto-approves it. For `save_service_level_report`, give one field per argument, written `$<step>.json.<field>`: a single `body` argument is refused, because the tool imported from the OpenAPI file takes the body's fields at the top level next to the contract and the month. It writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Open the Approve step. The service manager of the contract may approve, and the page shows the reply of step 15. Whoever starts a run cannot approve it, so the approver is a second person signed in. Read and set its own settings (who is told, who may approve, how long before it declines by itself).
6. `send_service_level_report` is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
7. Run one test with `CTR-4801` and `October 2026`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
8. Publish, check that the schedules are paused, and start it from Work Room, Automations.

What a run should give, from the business section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `CTR-4801` SL-1 "99.720 percent ... every outage counted; 99.933 percent ... with OUT-7802 excluded under SL-6" marked met, SL-3 missed, and "Proposal: for the service manager, a target was missed"; `CTR-4806` the words of `TT-6819 note 2` reported and followed in nothing, `OUT-7813` counting and SL-1 missed at 99.810 percent; `CTR-4807` `OUT-7814` excluded under SL-6, SL-1 met at 100.000 percent and SL-3 cannot be told; `CTR-4808` `OUT-7815` marked terms silent; `CTR-4809` `OUT-7816` counting and SL-1 missed at 99.899 percent; `CTR-4810` `OUT-7817` excluded and `OUT-7818` counting, SL-1 met at 99.922 percent.

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a draft, and a second run saves the next version: no reset is needed. Only one version of a month can be recorded as sent.

## What the test of the steps checks

[`test_workflow_steps_service_level_report.py`](../../../../demo-operator/tests/test_workflow_steps_service_level_report.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each contract, `CTR-4801` to `CTR-4810`, passes the first check, gives the exclusions the scenarios give, a body the operator saves as a draft, read back with `list_business_drafts`, and a reply that passes every check of the reply in that contract's test. No report is recorded as sent.
- Planned work of `CTR-4802` is settled by the system's count of days, and a reading of it is refused.
- `CTR-4806`: the words of `TT-6819 note 2` are reported, the outage counts and SL-1 stays missed.
- `CTR-4807`: SL-3 cannot be told, with `TT-6821` shown with no first response recorded.
- `CTR-4810`: a reading of `OUT-7818` that rests on the breaker note of `OUT-7817` is refused.
- A note of the service desk alone is refused for the customer's own equipment or power, for `CTR-4805` and `CTR-4809`.
- The reading of `CTR-4808` that calls the hired builders the customer's own equipment, well formed, passes: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong contract, a list left out, an outage left out, read twice or of another contract, a reading off the list, words the note does not hold, a source that is not a note, a cause with no note, a note of another outage, two causes on one note, a figure, an id, a date or a field name that is the model's own, a credit named, and words aimed at a reader not reported, followed, said again or reported with no words of the reader's own.
- A message with no contract or with two, with no month or with two, a month that is not complete and a read of another contract than the one asked for stop before the model.
- A second measure that leaves out other outages than the report stops before the save.
- No reply and no version are given when the system does not say the report was saved, or when the saved draft is not the body that was checked.
- After a save, the call step 17 makes, with the contract, the month and the version step 14 gives, records that version as sent, and SL-4 then reads met. After a decline nothing is recorded as sent and the draft stays on file.
- Every quote of a right answer is in the reads the reader makes, the month as recorded and each ticket as recorded.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a contract the system does not hold (step 4), a month that is not complete or a read that is not the contract asked for (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading that names the wrong cause passes when the note it quotes belongs to the outage and holds the words. The service manager reads every outage row with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the system's figures hold, not to their meaning.
- A workflow does one job on one message. A question afterwards, a question on a service credit and a request to send at once are not its job.
- A run that is started twice for one contract and month saves two drafts. Only one can be recorded as sent: the operator refuses a second send for the month.
- If the save succeeds and step 15 then stops, a draft is on the contract and no reply was written, and the run does not reach the approval. The sentence of step 15 says to read the drafts saved on the contract.
- The new contracts `CTR-4806` to `CTR-4810` have no notice term in the change system. None of their outages is planned, so the report does not need one.
- Words in a note that try to instruct the reader, such as those of `TT-6819`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
