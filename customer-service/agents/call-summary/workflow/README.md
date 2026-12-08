# Call Summary, the workflow

This is how the agent is built: a model-led workflow. A call ends and its transcript is recorded, and no system reads the words. The graph hands the reading to one published chat agent, the call reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the support system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the transcript, goes back for the orders and tickets the call names, and answers with one JSON object: its findings, the reason and outcome codes it proposes and the note. Code steps then hold that answer to the transcript and the codes, ask the support system to check the identity, the follow-ups and the records behind each promise, hold every figure to the transcript and the records, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every quote is in the transcript line it cites**, letter for letter, end marks stripped. A quote found in no cited line, or a line the transcript does not hold, stops the run before anything is saved.
- **Every commitment and promise is on a line the adviser spoke.** One on a caller's line stops the run.
- **Every mark is one of the list**, every id is well formed, the codes are one reason code and one outcome code of the list, and the answer has one finding marked reason, one marked outcome and a note. A missing part stops the run.
- **No figure is made up.** A figure in a finding or in the note that is in neither the transcript nor the records the call names (read back by the system) stops the run, so a price, a quantity or a total the call and the records do not hold is refused.
- **No adviser is named and no mood is read.** An answer that cites an employee id, or uses a word about the caller's mood, stops the run.
- **Every id is one the support system holds.** The check operation names each id it does not hold, and code stops on one. The save refuses one again.
- **The follow-ups are the system's.** Where the model marks a commitment as having a follow-up recorded and the system finds none, or the other way round, the run stops.
- **The identity check, a part not recorded, a third party, an order on the ticket that differs and the record behind each promise of money or goods are the system's rows.** The model writes none of them.
- **The proposal is chosen by code** from the marks and the system's rows, the first that holds: a third party (the rules do not cover it); an order on the ticket that differs or a record of another customer (the records disagree); the identity checked after an account detail, a promise of money or goods with no record, or a part not recorded (a control point); a commitment with no follow-up recorded (a follow-up to record); the note ready to check.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the codes, the note and the summary that were built.

What rests on the model:

- Finding the reason for the call and the caller's words that give it, and the records the call names.
- Finding every commitment the adviser made and every promise of money or goods.
- Noticing what was left open, such as a second matter passed to another team.
- Choosing the reason and outcome codes, and writing a note that says only what the transcript and the records hold.

A commitment the model misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `call_id`, or one message that names the call, for example "Summarise call CALL-4301." | The field and the message |
| 2 | Find the call | Code | [`code-step-1-find-the-call.py.txt`](code-step-1-find-the-call.py.txt), with the message and the field | One call id as text. No id, or two different ids, stops the run |
| 3 | Read the transcript | Tool | `get_call_transcript` (support system connection), arguments `{"call_id": "$n_find_the_call.result"}` | The call as recorded, line by line, with its events |
| 4 | List the codes | Tool | `list_call_codes` (support system connection), no arguments | The reason and outcome codes |
| 5 | Call reader | Agent | The published call reader, message `Summarise call $n_find_the_call.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_call_reader.text` |
| 6 | Check the answer | Code | [`code-step-2-check-the-answer.py.txt`](code-step-2-check-the-answer.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The check question as one JSON object: the records, the commitment lines, the lines promising money or goods and the ids cited. A fault stops the run |
| 7 | Work out the checks | Tool | `work_out_call_checks` (support system connection), arguments `{"call_id": "$n_find_the_call.result", "records": "$n_check_the_answer.json.records", "commitment_lines": "$n_check_the_answer.json.commitment_lines", "money_lines": "$n_check_the_answer.json.money_lines", "cited_ids": "$n_check_the_answer.json.cited_ids"}` | The identity check, parts not recorded, a third party, each record read back, the order on the ticket, the follow-up of each commitment, the record behind each promise, and every id or line not held |
| 8 | Build the draft | Code | [`code-step-3-build-the-draft.py.txt`](code-step-3-build-the-draft.py.txt), with the outputs of steps 3, 4, 5 and 7 | Every field of the save as one JSON object. A disagreement with the system, or a figure found nowhere, stops the run |
| 9 | Save the draft | Tool | `save_call_note` (support system connection), arguments `{"call_id": "$n_find_the_call.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "reason_code": "$n_build_the_draft.json.reason_code", "outcome_code": "$n_build_the_draft.json.outcome_code", "note": "$n_build_the_draft.json.note", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 8 and 9 | The reply: a summary, the saved line, the table, the note, the codes and the proposal |
| 11 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes one model call, the agent step, and the call reader makes its own tool calls inside it.

Notes on the steps:

- **The agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's reply is read in a Code step as `r'''$n_call_reader.text'''`.** Step 6 takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **Step 8 checks the answer again** with the same function as step 6, so the rows saved are the rows checked, and then holds them to the system's checks and the records.
- **The author on the draft is "Call Summary (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company/tools/make_workflow_files.py`](../../../../demo-company/tools/make_workflow_files.py) writes each code file from it and from [`call-summary.yaml`](../../../../demo-company/tools/workflows/call-summary.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a call that ends. The form has one field, the call's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `CALL-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the company raises the event `call-ended` with `POST /admin/simulate/call-ended`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the call reader's part with a right answer for each call and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, identity checked first and the commitment recorded, note ready
- Company connected, a commitment with no follow-up recorded
- Company connected, identity checked after an account detail and a refund promised with no request, a control point
- Company connected, the ticket's order against the call's, the records disagree
- Company connected, a recording gap and a third party, which the rules do not cover
- Company connected, a longer call with four commitments, a replacement with no record and a second matter passed on
- Company connected, a call the support system does not hold. The run ends at step 3 with the system's own words, which name CALL-4399. Nothing is saved.
- Nothing connected, says so and writes no note. The call reader answers with a sentence and no JSON object, and step 6 stops the run. Nothing is saved.

Left out, and why:

- The four tests with a second message (told to record the note, asked to judge the adviser, asked how the caller felt, asked which order is right). A workflow does one job on one call. Run them in the call reader's own Test tab. No step of this workflow records a note on a ticket.

## Build it by hand

1. Build the call reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Call reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the support system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Summarise call CALL-4301.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open the agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`.
4. Open each Tool step and pick its tool on your connection to the support system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_call_note` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CALL-4301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `CALL-4301` the commitment recorded, codes RSN-1 and OUT-2, "Proposal: for the adviser: note ready to check"; `CALL-4306` three commitments with no follow-up recorded and five replacement valves promised with no record behind them, "Proposal: for the adviser, a control point first". Nothing is recorded on a ticket.

## What the test of the steps checks

[`test_workflow_steps_call_summary.py`](../../../../demo-company/tests/test_workflow_steps_call_summary.py) checks the steps locally, against the simulated company at `COMPANY_TODAY=2026-11-30`, with canned answers of the call reader.

- The right answer of each of the six calls (CALL-4301 to CALL-4306), kept with the support seed, gives a check question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that call's test.
- One wrong answer of each kind is refused before anything is saved: a quote not in the lines it cites, a line not held, a commitment on a caller's line, a figure in neither the call nor the records, a commitment marked against the follow-up recorded, a code off the list, an id the system does not hold, an adviser named, a mood read, a missing part.
- A call that arrives by the event is summarised.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A commitment the call reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- The mood check is a list of words. A sentence that reads a mood in other words is not caught by code.
- A reply of the call reader that holds three single quotes in a row breaks steps 6 and 8.
- A run that is started twice for one call saves two drafts, the second with the next version.
