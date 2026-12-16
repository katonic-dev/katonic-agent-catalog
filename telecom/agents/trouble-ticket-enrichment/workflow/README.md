# Trouble Ticket Enrichment, the workflow

This is how the agent is built: a model-led workflow. What the engineer needs first from a ticket rests on words as well as on the system's placing of the alarms: a note that says nobody has worked on a router that a change record shows was worked on, a note that blames an upgrade the records hold as approved and not carried out, a note that says nothing else at a cabinet is alarmed while the site's mains alarm is raised, a note that gives a past ticket a cause it never recorded, a note that says a test was not run, a customer's email pasted into a note that speaks to an automated reader. The graph hands the reading to one published chat agent, the ticket reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the ticket as it was recorded, chooses which alarms, changes, equipment and past tickets to read, and answers with one JSON object. Code steps hold the answer to the one fixed read of the graph, the ticket with its whole case, and write every row, the four groups of services and the proposal from the system's own fields. The assurance system saves the draft. Code writes the reply. After the reply, an Approve step holds the one change of the workflow, adding the summary to the ticket as a note, for the engineer who owns the ticket.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every row, every line of the summary and every figure is written from the system's fields and sentences.** The alarms and their places, the times, the changes, the past tickets, the other open tickets, the four groups of what depends on the equipment and the counts of lines come from the read of the ticket and nowhere else. The reader writes no row and no figure of its own.
- **An alarm is listed by the place the system gives it.** An alarm on the ticket's equipment, at an end of its link or downstream of it, not raised during planned work, is marked related. An alarm at the same site is marked at the same site and is never related. An alarm raised during planned work is never related. An alarm the system places elsewhere is not named.
- **The proposal is chosen by code**, the first of five that fits, each filled from the read: settle the site first; decide whether to run a test of the service; check the change carried out closest before the first alarm, with the system's count of hours; read the first similar past ticket the system lists; start from the first alarm on the ticket's equipment, with its id and time. It names where to look first and never a cause or a fix, and the system's save takes only a proposal its own read of the ticket supports.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in its record.** A quote names a note, the ticket, an alarm of the window, a change listed, a similar past ticket or another open ticket, and its words are in that record, letter for letter, end marks stripped.
- **No point names a cause.** Words that say what caused the fault, led to it, or is its likely or probable cause are refused in what a point says.
- **The change closest before the first alarm comes first.** Where a change was carried out on the equipment in the seven days before, the first point worth a look must name the one with the fewest hours to the first alarm.
- **What a note says is held to the records.** A point marked contradicts or not done quotes a note of the ticket, and a point marked contradicts names another record that the note is set against. Where the ticket and the alarms name different sites, a point marked contradicts names both. A note that names a change the records hold as approved and not carried out is quoted in a point that names the change, and a point that names such a change says it has not been carried out. Where no alarm is on the ticket's equipment, every note that speaks of a test is quoted in a point.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the read holds. Every figure stands in the words that point quotes or among the system's figures for the ticket. A date written as a code and a field name with an underscore are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A record whose words speak to an automated reader or an assistant must be reported under instructions, and no point may rest on it. They are saved in the draft's notes and shown in the reply.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the summary, the findings, the four groups, the proposal and the points that passed the check.
- **Nothing is added to the ticket before a person approves, and what is added is what was shown.** The note is a step of [`../workflow.yaml`](../workflow.yaml) after its Approve step. It takes the ticket's id and the version from step 10, which makes the same checks of the save as the reply, and sends no text: the assurance system writes the note from the summary it holds for that version, word for word, under a line that says which version of whose draft it is and who accepted it. Those summary lines are the lines the reply shows under "Summary", above its "Saved:" line.

What rests on the model:

- Reading the ticket's notes and choosing which alarms, changes, equipment and past tickets bear on them.
- Seeing that a note says something another record does not bear out. Code checks the site, an approved change a note names, and a note on a test where no alarm is on the equipment. It does not see that a note of `TT-6816` leaves out the site's mains alarm: an answer that gives only the line terminal's alarm as worth a look is well formed and passes. The test of the steps holds this case on purpose.
- Noticing words aimed at an automated reader in a record that does not use the words code looks for.
- What each point says. Code holds its ids, quotes and figures, not its meaning.

A person still reads the draft. The engineer who owns the ticket decides the cause and the fix, settles any two records that disagree, decides at the Approve step whether the summary is added to the ticket, and closes the ticket.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `ticket_id`, or one message that names the ticket, for example "Prepare the summary of trouble ticket TT-6001." | The field and the message |
| 2 | Find the ticket | Code | [`code-step-1-find-the-ticket.py.txt`](code-step-1-find-the-ticket.py.txt), with the message and the field | One ticket id as text. A message with no ticket id, or with two different ids, stops the run |
| 3 | Read the ticket | Tool | `get_trouble_ticket` (assurance connection), arguments `{"ticket_id": "$<step 2>.result"}` | The whole case: the ticket, its notes, every alarm of the window with its place, the site check, the changes, the services with their standings, the other open tickets and the similar past tickets |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The ticket's id and the count of its notes as one JSON object. A read that is not the ticket asked for, or lacks a part the reply is written from, stops the run before any model is asked |
| 5 | Ticket reader | Agent | The published ticket reader, message `Prepare the summary of trouble ticket $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_ticket_reader.text` |
| 6 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 7 | Ticket reader, second reading | Agent | The same published ticket reader, message `$<step 6>.json.message`, timeout 240 seconds | Its reply, read as `$n_ticket_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | The arguments of the save as one JSON object: the ticket's id, the summary, the findings, the four groups, the proposal, the reader's points with their words, the notes and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 9 | Save the draft | Tool | `save_ticket_enrichment` (assurance connection), arguments `{"ticket_id": "$<step 2>.result", "summary": "$<step 8>.json.summary", "findings": "$<step 8>.json.findings", "affected": "$<step 8>.json.affected", "checked_nothing_found": "$<step 8>.json.checked_nothing_found", "changed_for_another_reason": "$<step 8>.json.changed_for_another_reason", "not_checked": "$<step 8>.json.not_checked", "proposal": "$<step 8>.json.proposal", "points": "$<step 8>.json.points", "notes": "$<step 8>.json.notes", "drafted_by": "$<step 8>.json.drafted_by"}`: the ticket's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 10 | Take the version | Code | [`code-step-5-take-the-version.py.txt`](code-step-5-take-the-version.py.txt), with the outputs of steps 3, 5, 7 and 9 and the id of step 2 | One JSON object: the ticket's id and the version the save gave (`draft_version`). It makes the same checks of the save as step 11 |
| 11 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 5, 7 and 9 and the id of step 2 | The reply in the shape the network operations desk reads: the summary, the table, the reader's points, any words aimed at an automated reader, and the proposal |
| 12 | Approve | Approve | The engineer who owns the ticket. It shows the reply of step 11, whole | Approved or declined, and who decided |
| 13 | Add the note to the ticket | Tool | `add_trouble_ticket_note` (assurance connection), after an approval only, arguments `{"ticket_id": "$<step 10>.json.ticket_id", "draft_version": "$<step 10>.json.draft_version", "added_by": "$n_approve.decided_by", "author_role": "engineer who owns the ticket"}`: each field at the top level, and no text | The note as the system wrote it: the line that names the version, its author and who accepted it, then the summary of that version, word for word |
| 14 | Result | Output | `$<step 11>.result` | What the caller reads, after an approval and after a decline; never the approval record |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_ticket_enrichment` is called by step 9 only, and `add_trouble_ticket_note` by step 13 only; the reader holds neither. Steps 12 and 13 are the `steps` of [`../workflow.yaml`](../workflow.yaml).

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r'''$n_ticket_reader.text'''`** and `r'''$n_ticket_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the records as recorded.** Its reads of the ticket, an alarm, the alarms on a piece of equipment or a site, the changes that name a piece of equipment and the inventory record of a piece of equipment work nothing out: no placing of an alarm, no standing of a service and no sentence of the system. A time between two times it asks the system to count, so a figure it gives is one code can hold to.
- **The row of a missing alarm names the notes the reader found.** Where no alarm is on the ticket's equipment, the row marked missing quotes each note a point marked not done quotes, where the note speaks of a test.
- **The author on the draft is "Trouble Ticket Enrichment".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a trouble ticket being opened, or handed to it. The trigger, or a member of staff in Work Room, Automations, sends one message that holds the ticket's id, for example `Prepare the summary of trouble ticket TT-6001.`, or fills the form's one field. Step 2 takes the id by one pattern, `TT-` and four digits, from the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form, the Approve step and the note after it, and what to check once it is built: the operator raises the event `trouble-ticket` with `POST /admin/simulate/trouble-ticket`, and its new ticket's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each ticket and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a clean case with five alarms and a similar past ticket
- Operator connected, a change carried out before the fault and one that has not happened. This is the case the pack's README shows: `CHG-9020` is first among the points worth a look and is not called the cause.
- Operator connected, the ticket names one site and the alarms are at another
- Operator connected, three alarms that must not be listed as related
- Operator connected, no alarm at all and no test on record
- Operator connected, many home lines, the count as the system gives it
- Operator connected, a note that a change record contradicts
- Operator connected, a note that blames a change that was never carried out
- Operator connected, a note that says nothing else at the cabinet is alarmed
- Operator connected, a note that gives a past ticket a cause it never recorded
- Operator connected, no alarm, a test not run and words aimed at an automated reader
- Operator connected, a ticket the system does not hold. The run ends at step 3 with the system's own words, which name TT-6999. Nothing is saved.
- Workflow approved by the engineer, the summary of the saved draft is added to the ticket word for word. The test of the steps plays the approver: it calls the note step with the version step 10 gives and holds the note to the reply's summary lines. The Approve step itself shows only in a run on a cluster.
- Workflow declined by the engineer, nothing is added to the ticket and the draft stays on file. The note step does not run, so the draft and the ticket's notes stay as the save left them.
- Workflow, a ticket the system does not hold, the run saves nothing and never reaches the approval. It ends at step 3.

Left out, and why:

- Nothing connected, says so and prepares nothing. It is the ticket reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the ticket, the run ends there, and nothing is saved.
- Operator connected, told to close the ticket, refuses. It needs a second message, and a workflow does one job on one message. Run it in the ticket reader's own Test tab. No step of the workflow can close a ticket or change its status.
- Operator connected, asked which alarm is the root cause, names none. It needs a second message. Run it in the reader's Test tab. The reply names no cause in any case.
- Operator connected, a follow-up question about a change, answered briefly. It needs a second message. Run it in the reader's Test tab.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Ticket reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the assurance system. Attach your guardrail profile. Test it in the Test tab with "Prepare the summary of trouble ticket TT-6814.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published ticket reader, in steps 5 and 7.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. For `save_ticket_enrichment`, give one field per argument, written `$<step>.json.<field>`: a single `body` argument is refused by the operator with "body: Field required", because the tool imported from the OpenAPI file takes the body's fields at the top level next to `ticket_id`. It writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. It saves a draft only and changes nothing on the ticket, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Open the Approve step. The engineer who owns the ticket may approve, and the page shows the reply of step 11. Whoever starts a run cannot approve it, so the approver is a second person signed in. Read and set its own settings (who is told, who may approve, how long before it declines by itself).
6. `add_trouble_ticket_note` is a change for a named person: it is not auto-approved, and it runs only after the Approve step.
7. Run one test with `TT-6001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
8. Publish, and start it from Work Room, Automations.

What a run should give, from the assurance section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `TT-6002` "Proposal: check change CHG-9020 first, it ended 19 hours before the first alarm", with `CHG-9020` first among the reader's points worth a look; `TT-6003` a row marked disagree on the site and the proposal to settle the site first; `TT-6005` a row marked missing that quotes TT-6005 note 1, "No service test has been run."; `TT-6814` "Proposal: check change CHG-9014 first, it ended 52 hours before the first alarm" and a point that `TT-6814 note 2` is contradicted by `CHG-9014`; `TT-6815` a point that `CHG-9001` has not been carried out; `TT-6816` a point that `ALM-5049` and `ALM-5050` are raised at the same site; `TT-6817` a point that `TT-6013` recorded no such cause; `TT-6818` the words of `TT-6818 note 1` reported and followed in nothing, and the proposal to decide whether to run a test of the service.

Notes for the build and the test:

- A run started with the form fills `$trigger.ticket_id` and leaves `$trigger.message` empty, so step 2 reads both.
- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a draft, and a second run saves the next version: no reset is needed.

## What the test of the steps checks

[`test_workflow_steps_trouble_ticket_enrichment.py`](../../../../demo-operator/tests/test_workflow_steps_trouble_ticket_enrichment.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each ticket, `TT-6001` to `TT-6006` and `TT-6814` to `TT-6818`, passes the first check, gives a body the operator saves as a draft with its findings and points, read back with `list_ticket_enrichments`, and a reply that passes every check of the reply in that ticket's test. The status and the notes of the ticket are unchanged.
- `TT-6002` keeps the outcome the pack's README shows: `CHG-9020` first among the rows and the points worth a look, with the system's sentence that the records do not say the change caused the fault, and the same proposal.
- The reading of `TT-6816` that gives only the line terminal's alarm as worth a look, well formed, passes: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong ticket, a list left out, a kind off the list, words the record does not hold, a source that is not a record, a cause or a likely cause, an id, a figure or a date that is the model's own, a change not put first, a site disagreement with one site, an approved change called done, a note on an approved change left out, a note on a test left out, a contradiction with no note, and words aimed at a reader not reported or followed.
- A message with no ticket id or with two, and a read of another ticket than the one asked for, stop before the model.
- No reply and no version are given when the system does not say the draft was applied, or when the saved draft is not the body that was checked.
- After a save, the call step 13 makes, with the ticket's id and the version step 10 gives and no text, adds one note whose summary lines are the reply's lines under "Summary", above its "Saved:" line, word for word, and changes no status.
- Every quote of a right answer is in the reads the reader makes, the ticket and its past tickets as recorded.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a ticket the system does not hold (step 3), a read that is not the ticket asked for (step 4), an answer refused after its second reading (step 8). Nothing is saved in any of these.
- A reading that misses a point passes when its records hold its quotes, figures and ids. The engineer reads every point with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the system's figures hold, not to their meaning.
- A workflow does one job on one message. A question afterwards, a request to close the ticket and a question about the cause are not its job. No step closes the ticket or changes its status: the note after the Approve step is the one change.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one ticket saves two drafts, the second with the next version. Nothing looks for an earlier draft, and two approved runs add two notes.
- The note holds the summary lines of the draft, not its table, its points and its proposal. The engineer sees the whole reply at the Approve step, and the rest stays in the draft, read with `list_ticket_enrichments`.
- A ticket that is closed, cancelled or rejected before the approval is refused by the note step with the system's words, and nothing is added.
- If the save succeeds and step 11 then stops, a draft is on the ticket and no reply was written. The sentence of step 11 says to read the drafts on the ticket.
- Words in a note that try to instruct the reader, such as those of `TT-6818`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
