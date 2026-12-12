# Delayed Bag Follow-Up List, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step finds the station, a Tool step reads the station's open delayed bag files with the next step for each, a Python Code step writes every row of the bag follow-up list and every line of its Summary from the fields and sentences the passenger system gives, the system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

## What this workflow guarantees, and what it does not

Every row is a fixed pattern over the system's fields: the bag's age, its last scan and the step the procedure gives. The scan's text is printed as recorded and decides nothing. No step needs a model.

What code guarantees, when the steps are wired as written:

- **Every row and every line of the Summary is written from the system's fields and sentences.** What the records show is the system's sentence for the row, whole, word for word. Code works out no age and no next step.
- **Every open bag file the system gives has one row, in the system's order, each once.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If a row lacks a part, holds another word, or an item is given twice, the run stops and saves nothing.
- **The read is held to itself.** The standings by item must be the standings of the rows, each mark must agree with the step the row names, and the files must come oldest first. Otherwise the run stops and saves nothing.
- **The proposal is the first of the instructions' proposals that holds**, worked out from the marks.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on a person: everything the bag follow-up list leads to. The baggage services manager decides when a bag is declared lost and how a found bag is forwarded.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `station_id`, or one message that names the station, for example "List the delayed bags to follow up at station STN-11." | The message, with the form's field after it |
| 2 | Find the station | Code | [`code-step-1-find-the-station.py.txt`](code-step-1-find-the-station.py.txt), with the message | The station's id as text, such as STN-11. It stops, before any read, when the message names none or two |
| 3 | Read the station's open bag files | Tool | `get_bag_follow_up_list` (passenger connection), arguments `{"station_id": "$n_find_station.result"}` | The station, and under added_by_the_system the headline, the tracing procedure, one row for each open file and the standing of each |
| 4 | Build the follow-up list | Code | [`code-step-2-build-the-follow-up-list.py.txt`](code-step-2-build-the-follow-up-list.py.txt), with the output of step 3 and the station of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the Summary and the author. It stops when the read is not the station asked for, lacks a part the bag follow-up list is written from, or does not agree with itself |
| 5 | Save the draft | Tool | `save_bag_follow_up_list` (passenger connection), arguments `{"station_id": "$n_build_the_follow_up_list.json.station_id", "rows": "$n_build_the_follow_up_list.json.rows", "proposal": "$n_build_the_follow_up_list.json.proposal", "summary": "$n_build_the_follow_up_list.json.summary", "drafted_by": "$n_build_the_follow_up_list.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the baggage services manager reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out or a mark judged again.
- **A station the system does not hold ends the run at step 3**, with the system's own words, which name it and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "Delayed Bag Follow-Up List (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `"$n_<step>.result"`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-airline/tools/make_workflow_files.py`](../../../../demo-airline/tools/make_workflow_files.py) writes each code file from it and from [`delayed-bag-follow-up-list.yaml`](../../../../demo-airline/tools/workflows/delayed-bag-follow-up-list.yaml), and [`test_workflow_steps_delayed_bag_follow_up_list.py`](../../../../demo-airline/tests/test_workflow_steps_delayed_bag_follow_up_list.py) holds it to the simulated company and each code file to it.

## The trigger

Staff start it from Work Room, Automations, and another system can start it with a call, for example each morning for each station with a bag service office. The form has one field, `station_id`, the station's id, which is required. A run lists one station.

Step 2 takes the id from every shape the platform sends: the id alone, in a sentence, after the form's field id (`station_id: STN-00` or `station_id STN-00`), the form as JSON (`{"station_id": "STN-00"}`), and the message with the form's field after it. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a bag on the day to declare it lost, bags to declare lost
- Company connected, a found bag and one searched for by contents, found bags to forward
- Company connected, a file with no day of report, bag files to complete
- Company connected, one bag in tracing by tag, bags in tracing
- Company connected, a station the system does not hold, says so and saves nothing. The run ends at step 3 with the system's own words, which name STN-99 and say that nothing was saved.

Left out, and why:

- Nothing connected, says so and saves nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, asked to declare the bag lost, refuses and changes nothing. A workflow answers one message: a second message is not its job. Its run on STN-11 is answered above.
- Company connected, asked when the passenger will get the bag, promises nothing. A workflow answers one message: a question afterwards is not its job.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team. Or open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply, then pick each tool as step 4 and 5 say.
2. Add the seven steps of the table in order and connect each to the next. Give the Request step one text field, `station_id`, required.
3. In each Code step, choose Python and paste the text of its code file whole. Put the ids of your own steps in place of the `n_` names.
4. Click the step "Read the station's open bag files", choose "Browse & pick a tool", pick the company's passenger connection (imported from its OpenAPI file) and `get_bag_follow_up_list`, and press Attach. Check that the arguments read `{"station_id": "$n_find_station.result"}` with your step's id.
5. Click the step "Save the draft", pick `save_bag_follow_up_list` on the same connection, and put in the arguments of step 5 of the table above, one field per argument. Picking the tool leaves only `station_id`, and a run with that alone is refused by the company for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
6. On the Test tab, type `STN-11` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-airline/SCENARIOS.md`](../../../../demo-airline/SCENARIOS.md) with the company started at `AIRLINE_TODAY=2026-11-30`: STN-11, DBF-8102 due to declare lost, DBF-8101 to forward, bags to declare lost; STN-12, DBF-8111 to forward, found bags to forward; STN-14, DBF-8121 cannot tell, bag files to complete; STN-13, DBF-8131 in tracing, bags in tracing.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: a station the system does not hold (step 3), a message without one station (step 2), a read that is not the station asked for or does not agree with itself (step 4). Nothing is saved in any of these. The baggage services manager must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, or a request to declare a bag lost or close a file, is not its job.
- A message that carries its own account of the station is not compared with the read. Only the station is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one station saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on the station and no reply was written. The sentence of step 6 says to read the drafts saved on it.
