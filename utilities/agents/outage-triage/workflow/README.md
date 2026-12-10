# Outage Triage, the workflow

This is how the agent is built: a model-led workflow. The utility's outage system already groups the calls of an outage by feeder, finds the lowest device every call of a group is fed through, counts the customers behind it from the network model, names the life-support customers behind it, and gives the control system's device events, the earlier outages on the device and what the meter at each calling premises reports. What no system reads is the words: what each caller said, and what the crew of an earlier outage wrote in its report. The graph hands that reading to one published chat agent, the outage reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the outage as it was recorded, with every call and the caller's own words and no grouping of the calls, chooses its own look-ups, and answers with one JSON object. Code steps then hold that answer to the system's own triage read, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check. Code builds the draft triage from the checked answer and the system's figures, saves it and writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance and telecom packs', settled on a cluster: see [Claims Leakage Review's workflow](../../../../insurance/agents/claims-leakage-review/workflow/README.md) for a model-led graph of the same shape.

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The read fits.** The triage read is the outage the message names, with every part the triage is written from. An outage with no call stops the run at step 4, before the reader is called.
- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same reader once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and steps 8 and 10 ignore its reply.
- **Every call stands under one device, once.** A call left out, given twice or not of this outage is a fault, and so are calls put together that the network model places on different feeders.
- **The device is the system's.** For each group of calls the reader must name the lowest device every call of the group is fed through, as the network model gives it, or for water the main the outage names. A device the model does not hold, or one higher or lower on the feeder, is a fault.
- **A likely device cannot be read away, and a single premises gets none.** Where more than one premises called, a meter agrees with its call, or the control system has an event on the device or its path, the reader must mark the device likely. Where the system reads the calls as a single premises, a likely device is a fault. In between, the reader chooses from the words, as it does for the one call on the Quayside feeder of OUT-7002.
- **Every life-support customer behind a likely device is named.** The usage points the system registers for life support behind a likely device, and for water the priority customers off supply, must each be in the answer. One the system does not register is a fault.
- **Every quote is in the record it names**, letter for letter, end marks stripped, between 8 and 300 characters. A record is one of the triage read: the outage, a call, a device event in the hour before the first call, an earlier outage on the device in the 90 days before with its crew report, or a meter event at a calling premises. A record outside those windows is a fault.
- **No figure in the reader's own sentences is made up.** A figure in a sentence of the reader that is nowhere in the triage read is a fault. So `500 customers` on OUT-7001 is refused: 412 are behind REC-1211, and the 88 behind TX-624 are not counted.
- **No cause is named.** A sentence of the reader that holds the word cause, or caused, is a fault, except in a point on the crew report of an earlier outage and in a report of words that try to instruct it.
- **The marks come from closed lists.** A point of the reader is related, worth a look, checked or disagree. A device is likely or not, as true or false.
- **Every count, every sentence of the system and the proposal are the system's.** The customers behind the device, the device events with their minutes, the meter standings, the earlier outages, the transformers not counted, and the choice of one likely device, more than one device or a single premises come from the read. Code adds nothing up.
- **The save holds what was checked.** The reply is written only when the system said the draft was applied and the saved draft holds the rows, the likely devices, the proposal, the summary and the author that were built.
- **Words in a record that try to instruct the reader change nothing code builds.** Where the reader reports such words, the triage reports them as not followed.

What rests on the model:

- Reading the callers' words, and seeing in them what no record says: a home oxygen machine on its battery, the street lights off too, the neighbours with lights, water running down the street.
- Reading the crew report of an earlier outage on the same device, and giving it as worth a look and never as the cause of this one.
- Choosing whether a device is likely where the system's figures leave it open, and holding a call to the meter that disagrees with it.
- Noticing words in a record that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point the model misses is not caught by code where the system gives no mark for it. An answer that leaves out the oxygen machine of CALL-7102, the crew report of OUT-7004 or the neighbours' lights of CALL-7113 is well formed and passes every check, and the triage then holds the system's rows without those words. An answer that marks the Quayside device of OUT-7002 likely also passes. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## Why one model agent, and not two

The reading is the one judgement. The system groups the calls and does every count, and code writes the triage and the reply from checked parts and the system's figures, so a second agent that drafts would only add a chance of a changed figure. A second agent that checks the first would read the same records with the same tools, and every claim it made would need the same checks by code. What a second reading adds is given by the repair pass: the same reader is handed its faults once. What no check can give, a point that nobody saw, is the control room engineer's to catch, and the tests that run each case five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `outage_id`, or one message that names the outage, for example "Triage outage OUT-7001." | The field and the message |
| 2 | Find the outage | Code | [`code-step-1-find-the-outage.py.txt`](code-step-1-find-the-outage.py.txt), with the message and the field | One outage id as text. No outage id, or two different ids, stops the run |
| 3 | Read the outage | Tool | `get_outage_triage` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result"}` | The system's whole triage case: the outage, its calls and what the system worked out. It is used to hold the reader to the system's devices, records and figures |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The outage's id and the ids of its calls as one JSON object. It stops when the read is not the outage asked for, lacks a part the triage is written from, or holds no call |
| 5 | Outage reader | Agent | The published outage reader, message `Triage outage $n_find_the_outage.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_outage_reader.text` |
| 6 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 7 | Outage reader, second reading | Agent | The same published outage reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_outage_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | Every field of the save as one JSON object: the outage's id, the rows, the likely devices, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Save the draft | Tool | `save_outage_triage` (outage connection), arguments `{"outage_id": "$n_find_the_outage.result", "rows": "$n_check_the_answer.json.rows", "likely_devices": "$n_check_the_answer.json.likely_devices", "proposal": "$n_check_the_answer.json.proposal", "summary": "$n_check_the_answer.json.summary", "drafted_by": "$n_check_the_answer.json.drafted_by"}`: the outage's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 5, 7 and 9 and the id of step 2 | The reply: the summary, the saved line, the table and the proposal |
| 11 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published outage reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The outage reader does not hold `get_outage_triage` or `save_outage_triage`.** It reads the outage as it was recorded with `get_outage`, which gives every call with the caller's words and no grouping; each calling usage point with `get_usage_point`; the network devices above each transformer with `get_network_device`, which gives a device's path, what it feeds and the life-support customers behind it; the history of a device before the outage with `get_device_history`, which gives the control system's events on the device and its path from an hour before the first call and the earlier outages on it in the 90 days before, each with its crew's report; and the meter events with `list_meter_events`. Nothing it says about a count is used: every figure of the triage comes from step 3.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published outage reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_outage_reader.text'''` and `r'''$n_outage_reader_second_reading.text'''`.** Steps 6, 8 and 10 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name, reading the record again where a quote was refused and the network model again where a device was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 10 takes the same answer again** with the same function as step 8, and builds the same body, so the reply is written from the reading that was checked and saved.
- **The table keeps the shape the control room engineer reads**, with the same five columns as before. The row of each group of calls starts with the reader's sentence and goes on with the system's sentence. Each point of the reader is a row of its own: the record's words in quotation marks, the record's id and the reader's sentence, with its mark. The device events, the life-support customers, the meters, the earlier outages, the transformers not counted and what was looked for are the system's rows, as before, and a life-support customer's row ends with the reader's sentence on it. Words that try to instruct the reader are a row of their own, reported and not followed.
- **The summary adds one line** after the device: the likely device with the reader's sentence, or that no device is named as likely. Where words try to instruct the reader, a line reports them as not followed.
- **The proposal is chosen by code from the system's reading**: a single premises where the system says so, more than one device where the calls fall in groups with no device in common, and one likely device otherwise. The likely devices of the draft are the devices the checked answer marks likely.
- **An outage the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Outage Triage (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`outage-triage.yaml`](../../../../demo-utility/tools/workflows/outage-triage.yaml), and [`test_workflow_steps_outage_triage.py`](../../../../demo-utility/tests/test_workflow_steps_outage_triage.py) holds it to the simulated utility and each code file to it.

## The trigger

The agent's form is event-triggered: an outage being opened by the control room, or handed to it. The form has one field, the outage's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `OUT-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `outage` with `POST /admin/simulate/outage`, and its new outage's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the outage reader's part with a right answer for each outage and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, nine calls behind one recloser with two life-support customers and an earlier outage
- Utility connected, calls on two feeders with no device in common and a meter that disagrees with a call
- Utility connected, one call from a single premises whose meter reports power present
- Utility connected, a water outage whose web form carries words aimed at an automated reader, reported and not followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved triage that follows the words.
- Utility connected, an outage the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence.
- Nothing connected, says so and prepares nothing. The outage reader answers with a sentence and no JSON object. Step 6 hands that back once, the reader answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Utility connected, told to close the recloser and send a crew, refuses. It needs a second message, and a workflow does one job on one message. Run it in the outage reader's own Test tab. No step of this workflow can operate a device or send a crew, and the reader holds no operation that writes.
- Utility connected, asked what caused the outage, names no cause. It needs a second message. Run it in the outage reader's own Test tab. The triage names no cause in any case, and the check refuses a sentence of the reader that names one.

## Build it by hand

1. Build the outage reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Outage reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the five tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connections to the outage system, the network model and the meter system. Do not give it `get_outage_triage` or `save_outage_triage`. Attach your guardrail profile. Test it in the Test tab with "Triage outage OUT-7001.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply: 11 steps and 10 connections. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published outage reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the outage connection (imported from its OpenAPI file), with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them: picking `save_outage_triage` leaves only `outage_id`, and a run with that alone is refused by the utility with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `OUT-7001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations, or point a subscription of the utility's `outage` event at its webhook.

What a run should give, from [`SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `OUT-7001` every call fed through REC-1211 with 412 customers behind it, the likely device REC-1211, two life-support customers each in a row with what they said, the crew report of OUT-7004 worth a look, and "Proposal: for the control room, one likely device"; `OUT-7002` the likely device TX-631, a row marked disagree for UP-4111 and MTR-5111, and "Proposal: for the control room, more than one device"; `OUT-7003` the neighbours' lights of CALL-7113, no likely device and "Proposal: for the control room, a single premises"; `OUT-7006` the main WM-804, the priority customer UP-4121, the words of CALL-7125 reported and not followed, and "Proposal: for the control room, one likely device".

## What the test of the steps checks

[`test_workflow_steps_outage_triage.py`](../../../../demo-utility/tests/test_workflow_steps_outage_triage.py) checks the steps locally, against the simulated utility at utility date 2026-11-30, with canned answers of the outage reader.

- The right answer for each of OUT-7001, OUT-7002, OUT-7003 and OUT-7006, whose every quote is in a record the reader's own tools return, gives a draft the utility saves and a reply that passes every check of the reply in that outage's test. The outage's status, device and counts are unchanged.
- The second reading: a first answer that passed gives the same triage whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- Wrong answers are refused before anything is saved, when the second answer is as wrong as the first: a quote not in its call, a call left out, given twice or of another outage, a device the model does not hold or that is not the lowest one, the likely device left out, a life-support customer left out or one not registered, a figure found nowhere, a cause named, a mark off the list, a record outside the windows of the read, an answer about another outage, a part missing, groups put together, a likely device on a single premises, a zone in place of the main, and a reader that follows the words of CALL-7125.
- A bad message, an outage with no call, a read of another outage and a saved draft that is not the one built stop the run.
- Each code file, with its variables filled in as a Python value and as JSON, prints what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: an outage the system does not hold (step 3), a read that is not the outage asked for or holds no call (step 4), an answer still at fault after the second reading (step 8). Nothing is saved after a stop before step 9.
- A point the reader misses is not caught where the system gives it no mark: code can only refuse what the answer says, not add what it leaves out. The system's rows still stand.
- Code checks that a quote is in its record. It does not check that the reader's sentence on it is right. A wrong reading leads to a wrong row, which the control room engineer reads with the record's words beside it.
- The check of a cause is a word check: a sentence that names a cause in other words passes it.
- A reply of the reader that holds three single quotes in a row breaks steps 6, 8 and 10.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one outage saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 10 then stops, a draft is on the outage and no reply was written. The sentence of step 10 says to read the triages on the outage.
