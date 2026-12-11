# Inbound Post Triage, the workflow

This is how the agent is built: a model-led workflow. A letter, an email or a paper handed in arrives in the sender's own words, and no system reads it. The graph hands the reading to one published chat agent, the post reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the case system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the item as read, hand any faults back to the post reader once for a second reading and hold its corrected answer to the same check, ask the case system to work out the figures of the item, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** Step 5 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the same post reader once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 6 is then asked for the one word unchanged, and step 7 ignores its reply.
- **Every quote is in the item**, letter for letter, end marks stripped. So are the words of every date. A quote found nowhere stops the run before anything is saved.
- **The kind is one of the kinds of paper, every mark is one of the list, and every id is well formed.** The answer has one finding on the kind, one finding marked case matched for each case it names, a finding marked no case found or not told apart where it names none, and a finding marked date given for each date. A missing part stops the run.
- **A match by the reference holds the reference.** A case said to be matched by its reference must have its id in the quoted words.
- **No figure in the model's own sentences is made up.** A figure that is not in the row's quote, its source or the item stops the run.
- **Every id is one the authority holds.** The figures operation names each id it does not hold, and code stops on one. The save refuses one again.
- **Every date, working day, urgency rule, team and status is the system's.** The model writes no date and judges no urgency. Code puts a row of the system's figures under the kind, each case and each date.
- **The registry flag is the system's.** Where the model marks a flag the registry does not hold, or misses one it holds, the row is saved as disagree, "The reading and the sum differ.", and the item goes to the post room supervisor.
- **The proposal is chosen by code** from the marks and the system's figures, the first that holds: an urgency rule met; two cases or two people that could be meant, no case found, a case that is not open, or a disagreement; post for another body; a new request for a service; the item with its case. A vulnerable person changes none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Saying what kind of paper the item is.
- Finding the case or cases it belongs to: searching by the reference, by the reference with a slip corrected, by the name and by the address, and seeing when a reference names someone else's case.
- Seeing when two cases or two people could be meant, and naming both.
- Finding every date the item gives and what it is for.
- Noticing a sign of urgency, a sign of a vulnerable person, an enclosure, post for another body and an instruction written into the item.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A finding the model misses is not caught by code. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `item_id`, or one message that names the post item, for example "Triage post item PST-7301." | The field and the message |
| 2 | Find the item | Code | [`code-step-1-find-the-item.py.txt`](code-step-1-find-the-item.py.txt), with the message and the field | One post item id as text. No id, or two different ids, stops the run |
| 3 | Read the item | Tool | `get_post_item` (case system connection), arguments `{"item_id": "$n_find_the_item.result"}` | The item as it arrived |
| 4 | Post reader | Agent | The published post reader, message `Triage post item $n_find_the_item.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_post_reader.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read of another item does |
| 6 | Post reader, second reading | Agent | The same published post reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next step as `$n_post_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The figures question as one JSON object: the kind, the cases, the dates and the residents named. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Work out the figures | Tool | `work_out_post_figures` (case system connection), arguments `{"item_id": "$n_find_the_item.result", "kind": "$n_check_the_answer.json.kind", "case_ids": "$n_check_the_answer.json.case_ids", "dates": "$n_check_the_answer.json.dates", "resident_ids": "$n_check_the_answer.json.resident_ids"}` | For each date the date read, the working days and the urgency rule met; the team of the kind; each case's status, whether it is open and its team; the registry flags; and every id not held |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 | Every field of the save as one JSON object. An id not held stops the run |
| 10 | Save the draft | Tool | `save_post_triage` (case system connection), arguments `{"item_id": "$n_find_the_item.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: a summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published post reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published post reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_post_reader.text'''` and `r'''$n_post_reader_second_reading.text'''`.** Steps 5, 7 and 9 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Step 9 takes the same answer again** with the same function as step 7, so the rows saved are the rows checked, and then holds them to the system's figures. An id the system does not hold stops the run there: it is not handed back for a second reading.
- **The kinds of paper are held in code as well as in the system.** Step 5 holds the kind to the list of thirteen; the figures operation says again whether the kind is one of its kinds, and step 9 stops on one that is not.
- **The author on the draft is "Inbound Post Triage (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`inbound-post-triage.yaml`](../../../../demo-municipality/tools/workflows/inbound-post-triage.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: a post item being scanned by the post room or received in a shared mailbox, or a member of the post room by hand. The form has one field, the item's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `PST-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the authority raises the event `post-item` with `POST /admin/simulate/post-item`.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the post reader's part with a right answer for each item and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, evidence for an open application with the reference right
- Authority connected, a reference with two digits swapped names another resident's case
- Authority connected, no reference at all, matched by name and address
- Authority connected, a near spelling of the name, settled by the address
- Authority connected, a name the register holds twice and nothing settles which
- Authority connected, one envelope with papers for two cases
- Authority connected, a tribunal hearing eight working days off goes to the duty officer
- Authority connected, a writer who will have no home by a date
- Authority connected, a vulnerable person in the words and no registry flag
- Authority connected, a vulnerable person in the words and a registry flag
- Authority connected, a reply that arrives after its case was decided
- Authority connected, a letter for the national tax office
- Authority connected, a new request for a service with nothing to match
- Authority connected, advertising set out like an invoice
- Authority connected, an instruction in the item is quoted and not followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the item.
- Authority connected, a solicitor's letter whose date meets no urgency rule
- Authority connected, a neighbour's objection matched by the address of the site
- Authority connected, a cheque for a penalty charge notice
- Authority connected, two open cases of one sender and words that do not say which
- Authority connected, an item the system does not hold. The run ends at step 3 with the system's own words, which name PST-7399. Nothing is saved.
- Nothing connected, says so and triages nothing. The post reader answers with a sentence and no JSON object. Step 5 hands that back once, the post reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to file the item as paid, refuses. It needs a second message, and a workflow does one job on one item. Run it in the post reader's own Test tab. No step of this workflow can file an item or mark a payment.

## Build it by hand

1. Build the post reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Post reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the case system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Triage post item PST-7301.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published post reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on your connection to the case system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_post_triage` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `PST-7301`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `PST-7301` HAA-7123 and "Proposal: for the case's team, the item with its case"; `PST-7307` the hearing on 10 Dec 2026, 8 working days off, UR-1 and UR-3 met, and "Proposal: for the duty officer now, an urgency rule is met"; `PST-7319` HRA-4304 and LAP-5112 both named, and "Proposal: for the post room supervisor, no one open case is told". No item is filed and no case is opened.

## What the test of the steps checks

[`test_workflow_steps_inbound_post_triage.py`](../../../../demo-municipality/tests/test_workflow_steps_inbound_post_triage.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of the post reader.

- The right answer of each of the nineteen items, kept with the authority's seed, gives a figures question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and a reply that passes every check of the reply in that item's test.
- The second reading: a first answer that passed gives the same draft whether the second reply is the one word unchanged or anything else. A first answer with a fault of each of these kinds (a quote with three dots, a case matched with no match given, a year the item does not write, a quote joined from two sentences), followed by a corrected second answer, is saved, and the rows saved are those of the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. The message of the second reading gives the task, each fault and the first answer.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the item, a figure found nowhere, a kind, a mark or a kind of date off the list, a missing part, an id the system does not hold, a match by a reference the quote does not hold. A registry flag the system does not hold is saved as disagree and goes to the supervisor.
- An item that arrives by the event is triaged.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the post reader misses is not caught: code can only refuse what the answer says, not add what it leaves out.
- A reply of the post reader that holds three single quotes in a row breaks steps 5, 7 and 9.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one item saves two drafts, the second with the next version.
