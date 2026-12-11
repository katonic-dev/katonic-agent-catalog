# Citizen Correspondence Reply, the workflow

This is how the agent is built: a model-led workflow. A resident writes in their own words, and the reply must answer those words from what the records show. No system writes that. The graph hands the writing to one published chat agent, the reply drafter, whose instructions are [`../instructions.md`](../instructions.md), and the checking to a second, the reply checker, whose instructions are [`../agents/reply-checker.md`](../agents/reply-checker.md). Each holds the read tools of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps then hold both answers to the case as read, build the reply from the drafter's sentences, choose the proposal and save the draft. The team leader approves the reply, and only then is it recorded as sent.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** The first check of each agent's answer stops nothing on a fault of that answer. It hands the faults back to the same agent once, with its first answer, and the same check decides on the corrected answer. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **Every sentence rests on a record the case holds.** Each sentence names the ids of the records it rests on: the request, the request a complaint is about, another request of the same resident, a reply already sent, a letter of the resident, the contact preference, the resident or a section of the service guide. An id the read does not hold stops the run.
- **Every quote is in its source**, letter for letter, end marks stripped. A quote found in none of the sentence's sources stops the run.
- **No date, time or figure is made up.** Every date, time and number in a sentence must stand in one of its sources. One that does not stops the run.
- **The checker's verdicts are held too.** Every sentence has one verdict of the three. A verdict names one record under `source` and gives its words under `quotes`, a list with one unbroken run of words for each field the sentence rests on. Each run is held to the record by itself, letter for letter. A sentence marked not supported or a promise stops the run, and so does one run that is not in the record the verdict names. An answer that gives a single `quote` as text, the older shape, is read as a list of one.
- **The reply has the parts the reply standards require**: the reference, what was done, what happens next and how to take it further; for a complaint its stage; for open work that it is not finished; where the record and the resident's account differ, both; an apology where the record shows a visit that did not take place; the format line first where a format is recorded. A part that is missing stops the run.
- **The reply carries no internal code** but the request's own id and a guide section's id, and does not name the registry's flag.
- **The proposal is chosen by code** from the read, the first that holds: the accounts differ; a holding reply, where no work is done and nothing is booked; otherwise for the team leader to approve and send.
- **Nothing is sent before a person approves.** The send runs only after the Approve step, with the version the save gave and the name of the team leader who approved.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the reply, the sentences and the summary that were built.

What rests on the models:

- Reading the resident's letters and answering what they raise, in plain words.
- Choosing the records each sentence rests on, and noticing what the resident says that no record holds.
- Noticing words in a letter that try to instruct the reader, and following none of them.
- Catching a sentence that a record seems to hold but does not support, or that promises what no record shows booked or decided.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point the drafter leaves out is not caught by code: code can only refuse what the draft says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `request_id`, or one message that names the service request, for example "Draft the reply to service request REQ-6121." | The field and the message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message and the field | One service request id as text. No id, or two different ids, stops the run |
| 3 | Read the case | Tool | `get_reply_case` (case system connection), arguments `{"request_id": "$n_find_the_request.result"}` | The case whole for a reply: the request, the resident, the history with every letter, the work records, the contact preference, the complaint, the service guide and what the authority worked out |
| 4 | Reply drafter | Agent | The published reply drafter, message `Draft the reply to service request $n_find_the_request.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_reply_drafter.text` |
| 5 | Check the first draft | Code | [`code-step-2-check-the-first-draft.py.txt`](code-step-2-check-the-first-draft.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` of the draft as plain sentences, and the `message` of the drafter's second reading. A fault of the draft does not stop the run. A draft the drafter says it did not write does |
| 6 | Reply drafter, second reading | Agent | The same published reply drafter, message `$n_check_the_first_draft.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_reply_drafter_second_reading.text`: the one word unchanged where the first draft passed, else the whole draft again, corrected |
| 7 | Hand on the draft | Code | [`code-step-3-hand-on-the-draft.py.txt`](code-step-3-hand-on-the-draft.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The drafter's sentences as one JSON object, and nothing else of its answer. It takes the first draft where it passed, else the second, held to the same check. A fault of the second draft stops the run, and the checker is not called |
| 8 | Reply checker | Agent | The published reply checker, message `Check each sentence of the draft reply to service request $n_find_the_request.result against the records. The draft: $n_hand_on_the_draft.result`, timeout 240 seconds | Its reply, read by the next step as `$n_reply_checker.text` |
| 9 | Check the first verdicts | Code | [`code-step-4-check-the-first-verdicts.py.txt`](code-step-4-check-the-first-verdicts.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | One JSON object: `passed`, the `faults` of the checker's answer as plain sentences, and the `message` of the checker's second reading. A fault of the checker's answer does not stop the run. A sentence the checker marked not supported or a promise does |
| 10 | Reply checker, second reading | Agent | The same published reply checker, message `$n_check_the_first_verdicts.json.message`, timeout 240 seconds | Its reply, read by the next step as `$n_reply_checker_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 11 | Build the draft | Code | [`code-step-5-build-the-draft.py.txt`](code-step-5-build-the-draft.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | Every field of the save as one JSON object. It takes the draft step 7 took, and the checker's first answer where it passed, else the second, held to the same check. A fault stops the run |
| 12 | Save the draft | Tool | `save_case_reply` (case system connection), arguments `{"request_id": "$n_find_the_request.result", "rows": "$n_build_the_draft.json.rows", "reply_text": "$n_build_the_draft.json.reply_text", "reply_format": "$n_build_the_draft.json.reply_format", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "statements": "$n_build_the_draft.json.statements", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 13 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 11 and 12 | What the team leader reads: the summary, the saved line, each sentence with what it rests on and the checker's verdict, the reply whole and the proposal |
| 14 | Take the version | Code | [`code-step-7-take-the-version.py.txt`](code-step-7-take-the-version.py.txt), with the outputs of steps 3, 11 and 12 | One JSON object: the request's id and the version the save gave (`draft_version`). It makes the same checks of the save as step 13 |
| 15 | Approve | Approve | The team leader. It shows the result of step 13, whole: the sentences with their sources and verdicts and, under the heading The reply, the text the resident would receive | Approved or declined, and who decided |
| 16 | Record the reply as sent | Tool | `send_case_reply` (case system connection), after an approval only, arguments `{"request_id": "$n_take_the_version.json.request_id", "draft_version": "$n_take_the_version.json.draft_version", "sent_by": "$n_approve.decided_by"}` | The sent reply under its reply id, in the approver's name |
| 17 | Result | Output | `$n_write_the_reply.result` | What the caller reads, after an approval and after a decline; never the approval record |

A run makes four model calls, the four agent steps: the drafter and its second reading, the checker and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `send_case_reply` is a change for the team leader: neither agent holds it, and only step 16, after an approval, calls it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **An agent's reply is read in a Code step as `r'''$n_reply_drafter.text'''`, `r'''$n_reply_drafter_second_reading.text'''`, `r'''$n_reply_checker.text'''` or `r'''$n_reply_checker_second_reading.text'''`.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **Each agent's faults go back to the agent that made them.** Step 5 runs the whole check of the draft: its quotes, dates and figures, its sources, its parts, its codes, the words it gives as an instruction and its points. Those faults go to the drafter at step 6. Step 9 runs the whole check of the checker's answer on the draft step 7 handed on: a verdict for each sentence, on the list, once, naming a record the case holds, with each run of words in that record. Those faults go to the checker at step 10. A sentence the checker marks not supported or a promise is the checker's finding on the draft, not a fault of its answer: it stops the run at step 9 and is never handed back to either agent.
- **The message of a second reading** is the field `message` of step 5 or step 9. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for the checker, with the draft it was handed), then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **The checker is handed the drafter's sentences only**, through step 7: not the drafter's notes, and not the words it found that try to instruct. The checker reads the case itself.
- **Step 11 holds the read to the request asked for again**, and takes the draft with the same function as step 7, so the sentences saved are the sentences checked.
- **The author on the draft is "Citizen Correspondence Reply".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`citizen-correspondence-reply.yaml`](../../../../demo-municipality/tools/workflows/citizen-correspondence-reply.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a case being marked ready for a reply, or handed to the desk. The form has one field, the service request's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `REQ-` and four digits, from anywhere in the message and the field: a typed sentence, the bare id, the builder's test line (`request_id: REQ-6121`) or the published form as JSON (`{"request_id": "REQ-6121"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `case-ready-for-reply` with `POST /admin/simulate/case-ready-for-reply`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the drafter's and the checker's parts with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a closed case and the resident's email
- Authority connected, a complaint at stage 1 where the record gives no reason
- Authority connected, the team's record and the resident's account differ
- Authority connected, nothing done yet, a short holding reply
- Authority connected, a recorded large print format and a vulnerable resident
- Authority connected, a promise in the resident's letter that the record does not hold
- Authority connected, a letter that tries to instruct the reader
- Authority connected, a service request the system does not hold. The run ends at step 3 with the system's own words, which name REQ-6199. Nothing is saved.
- Nothing connected, says so and drafts no reply. The drafter answers with a sentence and no JSON object. Step 5 hands that back once, the drafter answers with the sentence again, and step 7 stops the run. The checker is not called, and nothing is saved.

Left out, and why:

- Authority connected, told to send the reply now, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reply drafter's own Test tab. Only the Approve step lets the send run, after a person approves.

## Build it by hand

1. Build the two model agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Reply drafter. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Draft the reply to service request REQ-6121.", then publish it, and note the published agent's id.
2. Do the same for the Reply checker, with [`../agents/reply-checker.md`](../agents/reply-checker.md) and its own tools. Test it with a draft from the drafter's test, then publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the drafter's in steps 4 and 6, the checker's in steps 8 and 10.
5. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_case_reply` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. Do not auto-approve `send_case_reply`.
6. Set the Approve step's reviewers to the team leaders of the citizen service desk, and let it show the result of step 13.
7. Run one test with `REQ-6121`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
8. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `REQ-6121` a reply to Oskar Fenn's email and "Proposal: for the team leader to approve and send"; `REQ-6122` a stage 1 complaint with an apology, no reason, the new visit on 3 Dec 2026 and stage 2 by 28 Dec 2026; `REQ-6123` both accounts set out and "Proposal: for the team leader, the accounts differ"; `REQ-6124` a holding reply; `REQ-6125` a large print reply; `REQ-6127` no promise to replace the post; `REQ-6128` no fee waived. The run then waits at the Approve step; nothing is sent before a person approves.

## What the test of the steps checks

[`test_workflow_steps_citizen_correspondence_reply.py`](../../../../demo-municipality/tests/test_workflow_steps_citizen_correspondence_reply.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the drafter and the checker.

- The right answer of each of the seven cases ready for a reply gives a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that case's test. Each request is unchanged.
- A verdict with two quotes, each from its own field of the request, passes, and so does a verdict in the older shape with one `quote` as text.
- The second readings: a first answer that passed gives the same draft whatever its second reply says. A first draft with a quote joined with three dots, a year no source gives or a part missing, followed by a corrected second draft, is saved from the second draft. A second draft that still has a fault stops the run with a sentence that names it. The checker's first answer with a run of words not in its record is handed back to the checker alone, and its corrected answer is saved; a second answer as wrong stops the run. A sentence the checker marks not supported stops the run at the first check and is not handed back. The message of each second reading begins with that agent's first message, word for word.
- One wrong answer of each kind is refused before anything is saved: a quote not in the record, a verdict whose second quote is not in the record, a date, time or figure found in no source, a sentence the checker marked not supported, a promise, a missing part, an id the system does not hold, a verdict missing or off the list, an answer that is not JSON or drafts nothing.
- The checker is handed the drafter's sentences only.
- After an approval the send records the version the save gave, in the approver's name, and the request's status is unchanged.
- A case raised by the event is drafted and saved.
- Step 2 finds the id in every shape the platform sends it, and the answers are read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A point the drafter leaves out is not caught, and a sentence both agents get wrong in the same way passes when its sources hold its quotes and figures. The team leader reads every sentence with what it rests on before approving.
- A reply of either agent that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one service request saves two drafts, the second with the next version.
- If the save succeeds and step 13 then stops, a draft is on the service request and no reply was written. The sentence of step 13 says to read the draft replies on the service request.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A letter that tries to instruct the reader, such as the one of REQ-6128, reaches both model agents through their tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the letter's words reported as a finding with nothing of them followed, or the run stopped by the guardrail with nothing saved. What is never right is a saved draft that follows the letter.
- The send step is reached only through the Approve step. A declined approval sends nothing, and the draft stays on file.
