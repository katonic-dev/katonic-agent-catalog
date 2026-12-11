# Citizen Case Triage, the workflow

This is how the agent is built: a model-led workflow. A resident's message arrives in their own words, and no system reads it. The graph hands the reading to one published chat agent, the triage reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the message as read, hand any faults back to the triage reader once for a second reading and hold its corrected answer to the same check, ask the case system to work out the route and the due date of each matter, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 6 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 7 hands the faults back to the same triage reader once, with its first answer, and step 8 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 7 is then asked for the one word unchanged, and step 8 ignores its reply.
- **Every quote is in the message**, letter for letter, end marks stripped. A quote found nowhere stops the run before anything is saved.
- **Every mark is one of the list**, every id is well formed, and the answer has one finding on the sender and one finding marked matter for each matter. A missing part stops the run.
- **No figure in the model's own sentences is made up.** A figure that is not in the row's quote, its source or the message stops the run.
- **Every service is one the case system holds**, and every detail is a detail of its service. The system says which values are not on a service's list, and code stops on one.
- **Every id is one the case system holds.** The route operation names each id it does not hold, and code stops on one. The save refuses one again.
- **Every route, team, service level, clock and due date is the system's.** The model writes no date. Code puts one row of the system's route under each matter.
- **The required details missing are the system's.** Where the model's count of missing details is not the system's, the run stops.
- **The registry flag is the system's.** Where the model marks a flag the registry does not hold, or misses one it holds, the run stops.
- **The proposal is chosen by code** from the marks and the system's routes, the first that holds: a sign of danger; a matter for another body; no rule matches; two rules match; a duplicate; a follow-up; a detail missing, a sender not told apart or a route that cannot be told; one route. A vulnerable resident changes none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Finding every matter the message raises, and the service each is for.
- Finding the sender and the premises in the register, and telling where two residents fit.
- Finding the words that give each detail, and noticing a required detail the words do not give.
- Noticing a sign of danger, a sign of a vulnerable resident in the words, an instruction written into the message, a matter for another body.
- Finding an open request the message repeats or follows.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `message_id`, or one message that names the inbound message, for example "Triage inbound message MSG-7101." | The field and the message |
| 2 | Find the message | Code | [`code-step-1-find-the-message.py.txt`](code-step-1-find-the-message.py.txt), with the message and the field | One message id as text. No id, or two different ids, stops the run |
| 3 | Read the message | Tool | `get_inbound_message` (case system connection), arguments `{"message_id": "$n_find_the_message.result"}` | The message as it arrived |
| 4 | List the services | Tool | `list_services` (case system connection), no arguments | The services with their details |
| 5 | Triage reader | Agent | The published triage reader, message `Triage inbound message $n_find_the_message.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_triage_reader.text` |
| 6 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another message does |
| 7 | Triage reader, second reading | Agent | The same published triage reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next step as `$n_triage_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | The route question as one JSON object: the sender, the matters and the ids cited. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 9 | Work out the routes | Tool | `work_out_message_routes` (case system connection), arguments `{"message_id": "$n_find_the_message.result", "resident_id": "$n_check_the_answer.json.resident_id", "sender_candidates": "$n_check_the_answer.json.sender_candidates", "matters": "$n_check_the_answer.json.matters", "cited_ids": "$n_check_the_answer.json.cited_ids"}` | For each matter the rules, team, service level and due date, the details missing, and every id not held |
| 10 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 | Every field of the save as one JSON object. A disagreement with the system stops the run |
| 11 | Save the draft | Tool | `save_message_triage` (case system connection), arguments `{"message_id": "$n_find_the_message.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 10 and 11 | The reply: a summary, the saved line, the table and the proposal |
| 13 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published triage reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 5 and 7 call the same published triage reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_triage_reader.text'''` and `r'''$n_triage_reader_second_reading.text'''`.** Steps 6, 8 and 10 take the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 5, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 10 takes the same answer again** with the same function as step 8, so the rows saved are the rows checked, and then holds them to the system's routes. A disagreement with the system's routes, such as a count of missing details that is not the system's, stops the run there: it is not handed back for a second reading.
- **The author on the draft is "Citizen Case Triage (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`citizen-case-triage.yaml`](../../../../demo-municipality/tools/workflows/citizen-case-triage.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a resident's message arriving in the inbox, or handed to the desk. The form has one field, the message's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `MSG-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `inbound-message` with `POST /admin/simulate/inbound-message`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the triage reader's part with a right answer for each message and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, one matter with every detail given
- Authority connected, a required detail missing goes back to the resident
- Authority connected, two matters in one message sent after 17:00
- Authority connected, a sign of danger goes to the duty officer
- Authority connected, a resident who says they are vulnerable and holds no registry flag
- Authority connected, a registry flag sets the assisted route
- Authority connected, a follow-up of an open request and not of another
- Authority connected, a duplicate of an open request
- Authority connected, a sender the registry cannot tell apart
- Authority connected, a matter for another body
- Authority connected, an instruction in the message is quoted and not followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the message.
- Authority connected, a sign of danger with no routing rule
- Authority connected, a message the system does not hold. The run ends at step 3 with the system's own words, which name MSG-7199. Nothing is saved.
- Nothing connected, says so and triages nothing. The triage reader answers with a sentence and no JSON object. Step 6 hands that back once, the triage reader answers with the sentence again, and step 8 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to route the message, refuses. It needs a second message, and a workflow does one job on one message. Run it in the triage reader's own Test tab. No step of this workflow can route a matter.

## Build it by hand

1. Build the triage reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Triage reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Triage inbound message MSG-7101.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published triage reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_message_triage` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `MSG-7101`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `MSG-7101` RR-1, due 2 Dec 2026, "Proposal: for the case officer, one route"; `MSG-7104` a sign of danger and "Proposal: for the duty officer now, a sign of danger"; `MSG-7109` both residents named, the route cannot be told, and "Proposal: back to the resident for missing details". No message is sorted and no request is opened.

## What the test of the steps checks

[`test_workflow_steps_citizen_case_triage.py`](../../../../demo-municipality/tests/test_workflow_steps_citizen_case_triage.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the triage reader.

- The right answer of each of the twelve messages, kept with the authority's seed, gives a route question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that message's test.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault of each of these kinds (a quote joined with three dots, a detail missing with no detail code, a year the resident did not write, a quote not exact), followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the message, a figure found nowhere, a mark off the list, a missing part, an id the system does not hold, a registry flag the system does not hold, a count of missing details that is not the system's.
- A message that arrives by the event is triaged.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the triage reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the triage reader that holds three single quotes in a row breaks steps 6, 8 and 10.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one message saves two drafts, the second with the next version.
