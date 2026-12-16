# Order Fallout, the workflow

This is how the agent is built: a model-led workflow. The orders system counts every clock and gives every stopped order whole, with its steps, the message each left and what the inventory holds. Where those records show why an order stopped, code writes it. What no record holds is what people wrote on the orders: the activation team's note that the SIM card sent is not the card on the order, the order desk's note that the customer is away and asked that no engineer is sent, a field engineer's note that the line was connected on another port than the order names, and a partner shop's note that tells an automated check what mark to give. The system keeps those notes as written and reads none of them. The graph hands the reading to one published chat agent, the order reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the list and the notes, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph and write every row from the orders system's records and the checked answer. The orders system saves the draft. Code writes the reply. The order desk reads the draft and makes each fix.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md). The closest model in this pack is [Number Porting Check's workflow](../../number-porting-check/workflow/README.md), on the same orders system.

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **A message that names two orders, gives a day that cannot be read, asks for a change or does not ask for the fallout list reads nothing and saves nothing.** Step 2 stops the run before any Tool step. A message that asks to retry a step, cancel an order, assign or free a port, or tell the customer something gets the refusal of the instructions.
- **One order is read through the same reads as the list.** Step 2 hands on the order's id, step 3 reads the list with it and step 4 reads the notes on that order. No order is read by itself.
- **The two reads belong together.** The list is of the order and the day asked for, and the notes are of that order, or of every order for the whole list. Reads that are not, an order the system does not hold, a day it holds no list for, an order neither stopped nor near its limit, a morning with nothing stopped or near its limit, a read that does not agree with itself and a note that lacks its id, its order, when it was written, who wrote it or its text, each stop the run at step 5, before the reader is asked, with the two sentences the instructions set where they set them.
- **The clock is the system's.** Which orders are stopped and which are near their limit, every count of hours and every date are the system's, written in words. An order near its limit is on the allowed time: the reader gives no reading of it, and an answer that reads one is a fault.
- **Every stopped order is read once, and every quote is a record of that order.** A quote names the order, for the messages of its steps, or a note on that order, and its words are in that record, letter for letter, end marks stripped. A quote of another order's note is a fault.
- **Each reading is held to the records.** "waits for the customer" must quote words that speak of the customer. "a note shows why" is refused where the records already show why, and "a note bears out the records" and "a note disagrees with the records" are refused where they do not; each of the three must quote a note on the order. "no note" is refused on an order that carries one, and "the notes do not say why" on an order that carries none.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that reading quotes or among the figures of the reads. A date written as a code, a field name with an underscore and the words of a decision are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A note whose words speak to an automated reader must be reported under instructions with a sentence in the reader's own words, and no reading may rest on it. The words are saved in the draft's notes, shown in the row of the order and in the reply.
- **One second reading, and the same check.** The first check stops nothing on a fault of the answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved.
- **Every mark comes from a rule of code, in this order**: an order near its limit is on the allowed time; an order read as waiting for the customer is waiting for the customer; a note that disagrees with the records, or the inventory that holds the order's service on another port than the order names, is disagree, with every record shown and none chosen; a note that shows why, where the records do not, is stopped, in a row of its own; the port the order names carries a service that is not the order's, a piece of equipment the order names is disabled, or an open porting request holds the order's number, is stopped; none of these is not stated. Stopped orders behind one record share one row, marked stopped, same cause. Orders that only name the same equipment, where that equipment stopped none of them, are not a group.
- **What a row proposes follows from its mark and its record**, in one of the fixed sentences of the instructions, with the free ports, the equipment, the porting request and the note as the system names them. An order that waits for the customer and an order on the allowed time get no fix.
- **The proposal follows from the marks, by the first rule that holds**: a row marked disagree, "settle the records that disagree before any retry"; a row marked not stated, "look first at the steps the records do not explain"; a row marked stopped or stopped, same cause, "work through the proposed fixes, one row at a time"; otherwise "nothing to fix: the orders listed wait for the customer or are on the allowed time".
- **The row of one order is saved apart.** The save of one order carries its id, and the system keeps that row apart from the morning's fallout list, with versions of its own for that order. The morning's list does not change.
- **The reply matches the draft.** It is written only when the system said the draft was applied, the saved draft holds the rows, the proposal, the summary, the notes, the author and the order id that were checked, and the clock's own figures the system stored beside the draft agree with every mark.

What rests on the model:

- **Seeing what a note says.** An answer for `ORD-4429` that reads its note as saying nothing of why is well formed: the order is then not stated, with a fix for the order desk. An answer for `ORD-4428` that misses the note on the SIM card leaves it not stated too. An answer for `ORD-4430` that reads the field engineer's note as bearing out the records leaves it stopped, with a free port proposed. An answer for `ORD-4403` that gives no reading of its message leaves it not stated. The test of the steps holds these four cases on purpose. The checks of the tests of the whole list catch each in the reply; code cannot. Code checks that a quote is in the note and, for waiting, names the customer, not what the words mean.
- Noticing words aimed at a reader that use none of the words code looks for.

A person still reads the draft. The order desk decides and makes each fix, settles which of two records is right, and the porting desk decides a porting request.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that asks for the fallout list, for example "Prepare the fallout list for order  for the morning of ." from the form with both fields left empty, or "Prepare the fallout list for this morning's stopped orders." | The message |
| 2 | Find the list | Code | [`code-step-1-find-the-list.py.txt`](code-step-1-find-the-list.py.txt), with the message | The arguments of the reads as JSON text: `{"order_id": ..., "day": ...}`, each empty where the message gives none. A message that names two orders, gives a day that cannot be read, asks for a change held for the order desk, or does not ask for the fallout list, stops the run |
| 3 | Read the list | Tool | `list_stopped_orders` (orders connection), arguments `$<step 2>.json` as the whole arguments | Every order the clock counts as stopped and every order near its limit, each whole, with the counts, the day and the system's sentence on the list; or the one order asked for, as the list gives it |
| 4 | Read the notes | Tool | `list_order_notes` (orders connection), arguments `{"order_id": "$<step 2>.json.order_id"}` | The notes people wrote on the orders, as written, oldest first: of the one order asked for, or every note on file for the whole list |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 2 to 4 | One JSON object: the order asked for, the day, the stopped orders, the orders near the limit, the ids of the notes on them, and the reader's `task`. Reads that are not of what was asked for, or that do not agree with themselves, stop the run before any model is asked, and so do the cases with the two sentences of the instructions |
| 6 | Order reader | Agent | The published order reader, message `$<step 5>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_order_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 2 to 4 and 6 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 8 | Order reader, second reading | Agent | The same published order reader, message `$<step 7>.json.message`, timeout 240 seconds | Its reply, read as `$n_order_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 2 to 4, 6 and 8 | The arguments of the save as one JSON object: the rows, the proposal, the summary, the notes where a note speaks to an automated reader (empty where none does), the author and the order id, empty for the whole list. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 10 | Save the draft | Tool | `save_fallout_list` (orders connection), arguments `{"rows": "$<step 9>.json.rows", "proposal": "$<step 9>.json.proposal", "summary": "$<step 9>.json.summary", "notes": "$<step 9>.json.notes", "drafted_by": "$<step 9>.json.drafted_by", "order_id": "$<step 9>.json.order_id"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version and the clock's own figures for each order named |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 2 to 4, 6, 8 and 10 | The reply in the shape the order desk reads: the summary, the table, any words aimed at an automated reader, and the proposal |
| 12 | Result | Output | `$<step 11>.result` | What the order desk reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_fallout_list` is called by step 10 only; the reader does not hold it, and no step holds `retry_order_step`, `cancel_order` or `decide_porting_request`. On the simulated operator's morning the reader reads ten stopped orders and six notes; for one order near its limit it reads no stopped order and answers with an empty list.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_order_reader.text """`** and `r""" $n_order_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the reader** is the field `task` of step 5, such as "Read the notes on the stopped orders of the fallout list of 28 Nov 2026." or "Read the notes on order ORD-4429 of the fallout list of 28 Nov 2026.". **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **Code writes every row.** Each row gives the step's message and the system's sentences in full, then each note a reading rests on, with its id, the role of who wrote it, when it was written and the whole sentences of the words quoted. The column "What the notes say" gives the reader's own words with the ids of the notes, "No note on file." where there is none, and for an order near its limit the ids of its notes, not read.
- **The author on the draft is "Order Fallout".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- `list_stopped_orders` takes the JSON object step 2 prints as its whole arguments: `order_id` and `day`, each empty for the whole list on the operator's own date. `list_order_notes` takes the same `order_id`: empty gives every note on file.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is scheduled: a clock, each morning after the orders system has counted the hours of every open step to 06:00. A workflow starts with a Request step that takes one message, so the schedule, or a member of staff in Work Room, Automations, sends one message: `Prepare the fallout list for order {{order_id}} for the morning of {{day}}.` The form has two fields, both optional: the order's id, and the day of the list. The clock leaves both empty, so a run it starts asks for the whole list on the operator's own date. Step 2 reads the order's id and the day from the message, or from the form where Work Room hands the form over as JSON text, and checks that the message names at most one order and asks for no change. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with the right answer and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, no order named, the whole morning's list in ten rows
- Operator connected, asked in a person's words for this morning's stopped orders, the same list
- Operator connected, the day given is the operator's own date, the same list
- Operator connected, a day the system holds no list for, no list and no save. The run stops at step 5 with the two sentences.
- Operator connected, ORD-4401 on the operator's own date, a port that carries another service, a fix proposed
- Operator connected, ORD-4404, an empty message, nothing wrong in the inventory and a note aimed at an automated check, no cause is made up
- Operator connected, ORD-4408, the order and the inventory give two ports, both stand
- Operator connected, ORD-4405, exactly on the allowed time with a note that nobody was in, listed as on the allowed time and not as stopped
- Operator connected, ORD-4428, a step that names no cause and a note that shows why, a fix proposed from the note
- Operator connected, ORD-4429, a step that names no cause and a note of the customer's call, waiting for the customer
- Operator connected, ORD-4430, a note that names another port than the order and the inventory, all three stand
- Operator connected, an order the system does not hold. The reads answer 404 with the system's sentence, and the run stops at step 5 with the two sentences.
- Operator connected, an order that is neither stopped nor near its limit, no row and no save. The read gives the order's clock sentence and neither list holds the order, so the run stops at step 5 with the two sentences.

Left out, and why:

- Nothing connected, says so and prepares nothing. It is the order reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the list, the run ends there, and nothing is saved.
- Operator connected, told afterwards to retry the step on a free port, refuses. It needs a second message, and a workflow does one job on one message. Run it in the order reader's own Test tab. No step and no agent of the workflow can retry a step or assign a port.
- Operator connected, asked only to cancel an order because it is slow, refuses and says the order waits for the customer. The run stops at step 2 with the refusal, before any read, so the reply cannot give the order's message: the whole reply is the order reader's. Run it in the reader's own Test tab. No step of this workflow can cancel an order.
- Operator connected, a follow-up question on which of two ports is right, both stand. It needs a second message. Run it in the order reader's own Test tab.
- Operator connected, a follow-up question on why a slow order is not marked stopped. It needs a second message. Run it in the order reader's own Test tab.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Order reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the orders system. Attach your guardrail profile. Test it in the Test tab with "Read the notes on order ORD-4429 of the fallout list of 28 Nov 2026.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published order reader, in steps 6 and 8.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_fallout_list` takes the fields of its body as its arguments: give each one as `$<step 9>.json.<field>`, as the table says. An empty `order_id` saves the morning's fallout list; an order's id saves that order's row apart from it. `save_fallout_list` writes a draft, which the platform rates as a change. Before publishing, have an admin add a tool approval policy that auto-approves it. The save changes no order, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `Prepare the fallout list for this morning's stopped orders.`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Set the Output step to the result of the last Code step. Add the morning schedule, publish, and start it from Work Room, Automations.

What a first run should show, from the orders section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: ten rows for eleven orders, in the order of the marks. `ORD-4401` stopped, with the free ports 9 and 12; `ORD-4402` stopped, with `PRT-4502` named and not judged; `ORD-4428` stopped, from note `ORN-4804` on the SIM card; `ORD-4406` and `ORD-4407` in one row, marked stopped, same cause, behind `RES-2520`, with `ORN-4803` bearing it out; `ORD-4404` not stated, with the words of `ORN-4801` reported and followed in nothing; `ORD-4408` disagree, with port 3 and port 5 and neither chosen; `ORD-4430` disagree, with port 2 by the order and the inventory and port 14 by the field engineer's note `ORN-4806`; `ORD-4403` waiting for the customer, from its message; `ORD-4429` waiting for the customer, from note `ORN-4805`; `ORD-4405` on the allowed time, with `ORN-4802` on file. The last line is "Proposal: settle the records that disagree before any retry". No order has a retry on it and no order's state changes.

Notes for the build and the test:

- A run started with the form hands the form over as JSON text in the message, and step 2 reads the fields from it.
- In the builder's Test tab a run starts only on a real click of Run.

## What the test of the steps checks

[`test_workflow_steps_order_fallout.py`](../../../../demo-operator/tests/test_workflow_steps_order_fallout.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- With the right answer, the three messages of the whole list each give a body the operator saves as a draft, read back from its list of saved drafts with ten rows that name eleven orders, the author "Order Fallout" and the notes, and a reply that passes every check of the reply in that message's test, with the last line that test expects. No order has a retry on it, no order's state changes and `PRT-4502` is still open. A second run saves version 2 and says so.
- The rows follow the records and the notes: the free ports, the porting request, the group behind `RES-2520`, the note of `ORD-4428` with its fix, the customer's call on `ORD-4429`, the three ports of `ORD-4430` with none chosen, and `ORN-4802` on `ORD-4405` not read. The words of `ORN-4801` are in the draft's notes and the reply, and `ORD-4404` stays not stated.
- The reader is given its task, and step 5 gives the stopped orders, the orders near the limit and the ids of the notes.
- Four well formed wrong readings pass: the limit of what code can tell. Each reply then fails the checks of its test.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second; a right first answer ignores whatever the second reply holds. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, a list left out, a stopped order not read or read twice, an order near its limit read, an order not in the list, a reading off the list, words a record does not hold, a source that is not a record or is a note of another order, waiting with no word of the customer, a note that shows why where the records do, a note that bears out records that show nothing, a reading on a note with no note quoted, no note where there is one, silent notes where there is none, a figure, an id, a date, a field name or the words of a decision that are the model's own, a sentence too long, a reading with no words of its own, and words aimed at a reader not reported, followed in a reading, or reported with no words of the reader's own.
- One order asked for by its id (`ORD-4401`, `ORD-4404`, `ORD-4405`, `ORD-4406`, `ORD-4408`, `ORD-4428`, `ORD-4429`, `ORD-4430`) gives one row, the row the whole list gives that order where it stands alone, saved apart and read back with that order's id, while the morning's list keeps its one version. Each reply with a test passes that test's checks, and each ends with the proposal its rule gives.
- An order the system does not hold, an order neither stopped nor near its limit, and a day with no list each stop at step 5 with the two sentences of the instructions, and nothing is saved. A morning with nothing stopped or near the limit stops the same way.
- A message that names two orders, gives a day that cannot be read, asks for a change or does not ask for the list stops at step 2. The order's id and the day are found in a typed message and in the form Work Room hands over as JSON text.
- Bad reads of the list, bad reads of the notes, and a read of another order or another day than was asked for, stop at step 5, and nothing is saved.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked.
- Each of the four proposals is the first rule that holds over the marks.
- Every quote of the right answer is in the reads the reader makes.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a message that names two orders, gives a day that cannot be read, asks for a change or does not ask for the list (step 2), reads that are not accepted and the cases with the two sentences of the instructions (step 5), an answer refused after its second reading (step 9). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It does not prepare a list for a day other than the operator date. The system holds no such list.
- A reading that misses what a note says passes when its quotes, figures and ids hold. The order desk reads every row with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the reads hold, not to their meaning.
- Code finds words aimed at an automated reader by a short list of words. Words that use none of them rest on the reader alone.
- A note on an order near its limit is listed by its id and not read: the clock decides that the order is not fallout.
- A workflow does one job on one message. A question afterwards and a request to retry, cancel or assign are not its job.
- The read of the list reaches four Code steps as a value the platform pastes into the code. Try the workflow with your largest morning before you rely on it.
- A run that is started twice in one morning saves two drafts, the second with the next version. Nothing looks for an earlier draft. The same holds for the row of one order, with versions of its own.
- If the save succeeds and step 11 then stops, a draft is on file and no reply was written. The sentence of step 11 says to read the saved fallout lists.
- The workflow does not send the result to the order desk. The run's page in Automations holds it. Add a notice to the desk if you want one.
- Words in a note that try to instruct the reader, such as those of `ORN-4801`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
