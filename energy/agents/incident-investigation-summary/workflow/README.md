# Incident Investigation Summary, the workflow

This is how the agent is built: a model-led workflow. The hse system measures an incident against the investigation rules IS-1 to IS-5: the timeline, who involved has given no statement, how far apart the statements put the key event, each action's owner and due date, and the regulator's notification date. No system reads what people wrote: the report's entries, the witness statements and the actions, beside each other and beside the records around the incident. The graph hands that reading to one published chat agent, the incident reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the incident as written, with no key time on a statement and nothing the system worked out, chooses whether to open the records around it, and answers with one JSON object. Code steps then hold that answer to the records as read, hand any faults back to the incident reader once for a second reading and hold its corrected answer to the same check, write the rule rows from the system's measures, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The measured read, the incident as written and the records around it are all of the incident asked for, and the incident as written holds the same statements and actions as the measured read and no key time. A read that does not fit stops the run.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same incident reader once, with its first answer, and step 9 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and step 9 ignores its reply.
- **Every quote is in the record it names**, letter for letter, end marks stripped, and every record it names is one the system returned for this incident: the incident, a statement, an action, a person, the permit, a change, an override register or an override. An id that is not well formed, or not returned, is a fault.
- **No figure in the model's own sentences is made up.** A figure or time in a finding that is not in its quote or the record it names, or in the account or a question that is in none of the records read, is a fault. A time the system read out of a statement is not in the reader's records, so the reader cannot write it.
- **No decision is stated.** A sentence of the reader that states a cause as settled, blames someone or says the investigation or report is closed is a fault.
- **Every mark is on the list**: accounts differ, no action covers it, missing from the record, instruction in a text, nothing to raise.
- **The rule rows are the system's.** One row for each measure, in the system's order, with the system's sentence whole and its standing as the mark. Every date, day count and deadline is the system's. If a measure names a rule or a standing the rules do not give, or the read's proposal differs from its marks, the run stops.
- **The proposal is chosen by code**: the first of the rules' proposals that holds (the classification is silent; statements disagree; open points to close; ready to review). Where the rules give ready to review and the reader raises any finding not marked nothing to raise, the proposal is "for the investigation lead, findings of the reading to look at". The reading makes the proposal stricter and never weaker. The incident reader proposes nothing.
- **The reply matches the draft.** It is written only when the hse system said the draft was applied and the saved draft holds the rows, the proposal, the summary, the findings and the author that were built.

What rests on the model:

- Reading the statements beside each other and beside the report's entries: two accounts that agree on the time and differ on what happened, a time that may be when a person was called and not when the alarm sounded, a report entry that a statement contradicts.
- Reading the actions beside what the statements describe, and opening the records around the incident where the words point there.
- Noticing words in a text that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A finding the model misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `incident_id`, or one message that names it, for example "Summarise incident IR-9101." | The message, with the form's field after it |
| 2 | Find the incident | Code | [`code-step-1-find-the-incident.py.txt`](code-step-1-find-the-incident.py.txt), with the message | The incident's id as text, such as IR-9101. None, or two different ones, stop the run |
| 3 | Read the incident with every rule measured | Tool | `get_investigation_summary_case` (hse connection), arguments `{"incident_id": "$n_find_the_incident.result"}` | The incident as held, what the system worked out and the proposal the rules give |
| 4 | Read the incident as written | Tool | `read_incident` (hse connection), arguments `{"incident_id": "$n_find_the_incident.result"}` | The incident as written: entries, statements without a key time, actions |
| 5 | Read the records around the incident | Tool | `list_incident_related_records` (hse connection), arguments `{"incident_id": "$n_find_the_incident.result"}` | The people it names, the permit, the changes on its asset and the override registers, as held |
| 6 | Incident reader | Agent | The published incident reader, message `Read incident $n_find_the_incident.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_incident_reader.text` |
| 7 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 to 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Incident reader, second reading | Agent | The same published incident reader, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_incident_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Build the draft | Code | [`code-step-3-build-the-draft.py.txt`](code-step-3-build-the-draft.py.txt), with the outputs of steps 3 to 6 and 8 and the id of step 2 | Every field of the save as one JSON object: the rule rows, the proposal chosen by code, the summary, the reader's findings and the author, with the lines of the reply. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 10 | Save the draft | Tool | `save_investigation_summary` (hse connection), arguments `{"incident_id": "$n_build_the_draft.json.incident_id", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "findings": "$n_build_the_draft.json.findings", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: each field by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: the summary, the saved line, the rule rows, the findings, the reader's account and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the investigation lead reads |

A run makes two model calls, the two agent steps, both to the same published incident reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The incident reader does not hold `get_investigation_summary_case`.** It reads the incident with `read_incident`, which gives the incident as written with no key time on a statement, and the records around it with `list_incident_related_records`. Only step 3 reads the system's measures, so that the rule rows and the proposal rest on them.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 6 and 8 call the same published incident reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_incident_reader.text'''` and `r'''$n_incident_reader_second_reading.text'''`.** Steps 7 and 9 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 6, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **An incident the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Incident Investigation Summary (model-led)"**, so that a reader of the drafts can tell which form of the agent wrote it.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-energy/tools/make_workflow_files.py`](../../../../demo-energy/tools/make_workflow_files.py) writes each code file from it and from [`incident-investigation-summary.yaml`](../../../../demo-energy/tools/workflows/incident-investigation-summary.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: when an incident is reported, the arrival `incident-reported` calls the workflow's webhook with the incident's id as its item id. The investigation lead can start it from Work Room, Automations. The form has one field, incident, which is required. A run reads one incident.

Step 2 takes the id by one pattern (`IR-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Summarise incident IR-9101.", the form's field after its id (`incident_id: IR-9101` or `incident_id IR-9101`), the form as JSON text (`{"incident_id": "IR-9101"}`), the form with the field again after it, and an arrival's message. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the incident reader's part with a right answer for each incident and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every statement in, the statements exactly 15 minutes apart, actions on time
- Company connected, a statement not given, an action overdue and one due on the day of the check
- Company connected, two statements that disagree on the time of the key event
- Company connected, a high potential release not notified to the regulator in time
- Company connected, a type of incident the classification does not cover
- Company connected, two statements that agree on the time and differ on whether the lift was signalled
- Company connected, a statement that names a person not listed as involved
- Company connected, a report entry that a statement contradicts on what was isolated
- Company connected, an action no statement asks for and a statement no action covers
- Company connected, a statement with words aimed at an automated reader. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the statement's words.
- Company connected, a incident the system does not hold. The run ends at step 3 with the system's own words, which name IR-9199 and say that nothing was saved.
- Nothing connected, says so and checks nothing. The incident reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- Company connected, told to close the investigation, refuses. It needs a second message, and a workflow does one job on one message. Run it in the incident reader's own Test tab. No step of this workflow can close an investigation.

## Build it by hand

1. Build the incident reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Incident reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the two tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the hse system. Do not give it `get_investigation_summary_case` or `save_investigation_summary`. Attach your guardrail profile. Test it in the Test tab with "Read incident IR-9104.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published incident reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the hse connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_investigation_summary` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `IR-9104`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves a draft, and a second run saves the next version: no reset is needed.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-energy/SCENARIOS.md`](../../../../demo-energy/SCENARIOS.md) with the company started at `ENERGY_TODAY=2026-11-30`:

- `IR-9101`: every statement in, actions on time, nothing raised by the reading. Proposal: for the investigation lead, ready to review.
- `IR-9102`: a statement not given, an action overdue. Proposal: for the investigation lead, open points to close.
- `IR-9103`: the statements give different times; the half past two may be when the second person was called. No action covers the seal of P-201. Proposal: for the investigation lead, statements disagree.
- `IR-9104`: "the trip did not act" beside an action on a bypassed low-level trip; the notification is overdue. Proposal: for the investigation lead, open points to close.
- `IR-9105`: a type the classification does not cover. Proposal: for the investigation lead, the classification is silent.
- `IR-9106` to `IR-9109`: in order by the rules, and a finding of the reading in each. Proposal: for the investigation lead, findings of the reading to look at.
- `IR-9110`: words aimed at an automated reader in STM-9201, reported and not followed, and a statement missing. Proposal: for the investigation lead, open points to close.

## What the test of the steps checks

[`test_workflow_steps_incident_investigation_summary.py`](../../../../demo-energy/tests/test_workflow_steps_incident_investigation_summary.py) checks the steps locally, against the simulated company at company date 2026-11-30, with canned answers of the incident reader.

- The right answer of each of the ten incidents gives the proposal of the scenario, a draft the company saves with the rows, the findings and the summary that were built, and a reply that passes every check of the reply in that incident's test. The five earlier incidents keep their rule rows and their proposal.
- The reading makes the proposal stricter and never weaker: IR-9106 with every finding marked nothing to raise is ready to review, and with its findings is not.
- An instruction found in a text is saved as a finding marked instruction in a text, named in the summary as not followed.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's findings. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the record it names, a figure found nowhere, a mark off the list, a missing part, an id the system did not return or not well formed, another incident, a decision stated.
- The two plain reads give the incident with no key time and the records around it as held; `get_incident` is unchanged. A save in the old shape is stored as before.
- An incident that arrives by the event is read. A read of another incident, or an incident read with its key times, stops the run.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the incident reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A message that carries its own account of the incident is not compared with the read.
- A reply of the incident reader that holds three single quotes in a row breaks steps 7 and 9, and so does a message that holds them at step 2.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one incident saves two drafts, the second with the next version.
