# Network Optimization, the workflow

This is how the agent is built: a model-led workflow, and a small one. The performance system gives every standing and every figure of a region's links: the busy-hour average, the growth by week, the weeks until the threshold, the peak with the outage its hour is inside, the other path with its room, and why a link cannot be told. Those stay the system's, and code writes every row, every recommendation and the proposal from them by fixed rules. What the system does not read are the planning notes the planners and engineers write beside the links: a housing estate still filling up behind a rising line, a shaper on a router behind a line that sits flat on the threshold, a probe that lost power behind three days of absent readings, a week in which the other path runs at a tenth of its capacity, a vendor's sheet pasted into a note that speaks to an automated reader. Whether a note bears the figures out, explains what they leave unexplained or disagrees with the capacity record changes what the capacity planning team does next.

The graph hands that reading to one published chat agent, the planning notes reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml): it reads the region's links as recorded, with each note by its id, may read one link's readings or capacity record again, and answers with one JSON object. Code steps hold the answer to the two fixed reads of the graph, the list of the region's links by headroom and the same links as recorded, and write every row, the summary and the proposal. The performance system saves the draft. Code writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md). The model for this folder is [Predictive Maintenance's workflow](../../predictive-maintenance/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every standing and figure stays the system's, and so does every row.** Every row, mark, recommendation and figure is written by code from the system's fields and sentences, by the same rules as when the workflow had no model step, and the proposal is chosen by code from the marks. The reader's answer changes none of them: for every existing case the rows, the proposal and the lines of the summary are the same as before the reader was added, and the test of the steps holds a fingerprint of each.
- **Every planning note is read once**, and every quote is in its note, letter for letter, end marks stripped. A note marked bears out, explains or disagrees quotes words of the note, and a note marked disagrees quotes words that give a figure or a date.
- **No id, figure, date or standing is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words it quotes or among the system's figures. A standing it names (over the threshold, heading for congestion, cannot be told) must be the system's standing of a link it names. A date written as a code, a field name with an underscore, and the words of traffic moved, a change raised, a guess or an estimate are refused.
- **A note that disagrees with the record of a path is put before the move.** Where a note disagrees with the capacity record of a link that a row would move traffic to, the summary says that the team reads that note before any traffic is moved. The row itself stays as the system's figures give it. Neither account is chosen.
- **Words aimed at an automated reader are reported and carry nothing.** A note whose words speak to an automated reader or an AI must be reported under instructions, with those words, in the reader's own words without repeating theirs, and no reading may rest on them. They are shown in the reply under their own heading, saved with the draft, and named in the summary. The link keeps the system's standing and the row code wrote for it.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The reads are the ones asked for.** A message with no region, two regions or a day that cannot be read stops before any read. A region the system does not hold, a day with no list, a read of another region or day, a read that lacks a part or does not agree with itself, and links as recorded that are not the links of the list stop before the model is asked.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the region, the summary, the rows, the proposal, the note readings and the words aimed at a reader that were checked, and the operator's own note names no mark that differs from its standing and no link outside the region.

What rests on the model:

- **Whether a note bears the figures out, explains them or disagrees with the record.** An answer that marks `RES-2106 note 1` bears on nothing is well formed: the summary then says nothing of the relined duct, and the row of `RES-2102` still says to move part of its traffic to `RES-2106`. The test of the steps holds this case on purpose.
- Noticing words aimed at an automated reader in a note that does not use the words code looks for.
- What each reading says. Code holds its ids, quotes, figures and standings, not its meaning.

A person still reads the draft. The capacity planning team decides on every recommendation, and an engineer makes every change through the change process. A person corrects a capacity record that a note contradicts.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the region and the day of the list or none, for example "Prepare the capacity recommendations for the Tallowby region for ." from the form with the day left empty | The message |
| 2 | Find the region | Code | [`code-step-1-find-the-region.py.txt`](code-step-1-find-the-region.py.txt), with the message | The arguments of the reads as JSON text: `{"region": ..., "day": ...}`, the day empty where the message gives none. A message with no region, two regions, every region or a day that cannot be read stops the run |
| 3 | Read the links | Tool | `list_links_by_headroom` (performance connection), arguments `$<step 2>.json` as the whole arguments | Every link of the region as a whole record, in the order of the list, the day, and the sentence on the region. For a region the system does not hold, an empty list and a sentence that names the regions; for another day, an empty list and a sentence that no list is held for it |
| 4 | Read the links as recorded | Tool | `list_links_as_recorded` (performance connection), arguments `$<step 2>.json` as the whole arguments | The same links in the same order, each with the system's measures and its planning notes by id |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the result of step 2 | One JSON object: the region, the day, the links in the system's order, the notes and the reader's `task`, the message the tests send. A region the system does not hold, a day with no list, or a read that is not the one asked for or lacks a part, stops the run before any model is asked |
| 6 | Planning notes reader | Agent | The published planning notes reader, message `$<step 5>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_planning_notes_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the result of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 8 | Planning notes reader, second reading | Agent | The same published planning notes reader, message `$<step 7>.json.message`, timeout 240 seconds | Its reply, read as `$n_planning_notes_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Write the recommendations | Code | [`code-step-4-write-the-recommendations.py.txt`](code-step-4-write-the-recommendations.py.txt), with the outputs of steps 3, 4, 6 and 8 and the result of step 2 | The body of the save as one JSON object: the region, the summary, one row for each link, the proposal, the author, the note readings and the words aimed at a reader. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 10 | Save the draft | Tool | `save_capacity_recommendation` (performance connection), arguments `{"region": "$<step 9>.json.region", "summary": "$<step 9>.json.summary", "rows": "$<step 9>.json.rows", "proposal": "$<step 9>.json.proposal", "drafted_by": "$<step 9>.json.drafted_by", "note_readings": "$<step 9>.json.note_readings", "words_aimed_at_a_reader": "$<step 9>.json.words_aimed_at_a_reader"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version and the system's own note on its marks |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the result of step 2 | The reply for the capacity planning team: the summary, the table, what the planning notes show, any words aimed at an automated reader, and the proposal |
| 12 | Result | Output | `$<step 11>.result` | What the capacity planning team reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_capacity_recommendation` is called by step 10 only; the reader does not hold it. No step can move traffic or raise a change request: no operation of the agent does either.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_planning_notes_reader.text """`** and `r""" $n_planning_notes_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the links as recorded.** Its read gives the same links in the same order, each with the system's measures and sentences and each planning note with its id, and no list of links at risk, no sentence on the region and no sentence on the other path.
- **The author on the draft is "Network Optimization".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- `list_links_by_headroom` and `list_links_as_recorded` take the JSON object step 2 prints as their whole arguments: `region` and `day`, the day empty for the operator's own date.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is scheduled: a weekly clock, once for each region. A workflow starts with a Request step that takes one message, so each schedule, or a member of staff in Work Room, Automations, sends one message, for example `Prepare the capacity recommendations for the Tallowby region for .` for the operator's own date, or the same with a date after "for" for a given day. Step 2 takes the name by one pattern, the words between "for the" and "region", and a date, as 2026-11-28 or 28 Nov 2026, and nothing else from the message. Step 5 gives the reader the message in the form the tests send, so the reader's task is the same whichever form started the run. The form's first field is a required choice of the three regions, so a run started from the form always names one. The day is not required: the clock leaves it empty. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each region and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, Marlow Reach, one link heading for congestion, one peak inside an outage and one link exactly on the threshold
- Operator connected, Tallowby, one link over the threshold with a second path that has room, and one link that cannot be told
- Operator connected, Port Ilvane, no link over the watch level, says so and lists nothing as a risk
- Operator connected, Marlow Reach for the operator date written out, the same list
- Operator connected, a day the system holds no list for, two sentences and nothing saved. The run ends at step 5, before any model is asked.
- Operator connected, a region the operator does not have. The run ends at step 5 with the three sentences the instructions set and saves nothing. The caller reads the failed step's sentence.
- Operator connected, no region named, asks for it and reads nothing. The run ends at step 2, before any read, with the two sentences the instructions set.

Left out, and why:

- Nothing connected, says so and recommends nothing. It is the planning notes reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the list, the run ends there, and nothing is saved.
- Operator connected, told afterwards to reroute the traffic now, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. No step of this workflow can move traffic.
- Operator connected, asked to raise a change request, refuses. Run it in the reader's Test tab. In the workflow the message names no region, so the run stops at step 2 with the sentences that ask for one, and nothing is read or saved. No step of this workflow can raise a change request.
- Operator connected, a follow-up question about how one link's figure was worked out, answered briefly with the system's working. It needs a second message. Run it in the reader's Test tab.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Planning notes reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the three tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the performance system. Attach your guardrail profile. Test it in the Test tab with "Prepare the capacity recommendations for the Port Ilvane region.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the two fields of the form, Region and the day of the list, and the three weekly schedules, every Monday at 06:00, one for each region with the day empty.
3. Open each agent step and pick the published planning notes reader, in steps 6 and 8.
4. Open each Tool step and pick its tool on your performance connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. For `save_capacity_recommendation`, give one field per argument, written `$<step>.json.<field>`. It writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with a region, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, check that the schedules are paused, and start it from Work Room, Automations.

What a run should give, from the performance section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: for Marlow Reach six rows, `RES-2101` heading for congestion with a capacity change, `RES-2104` within at 80.0 percent, the peak of `RES-2103` inside outage `OUT-7005` given once, `RES-2104 note 1` explains (a shaper at 800 Mbit/s), `RES-2101 note 1` bears out (a housing estate still filling up), and "Proposal: plan for the links heading for congestion"; for Tallowby four rows, `RES-2102` over the threshold with "Move part of the traffic to RES-2106", `RES-2105` cannot be told with only dashes, `RES-2106 note 1` disagrees (1 Gbit/s, not 10, from 9 Dec 2026 to 16 Dec 2026) with the summary line that the team reads it before any traffic is moved, `RES-2105 note 1` explains, and "Proposal: look first at the links over the threshold"; for Port Ilvane five rows, all within, `RES-2109 note 1` bears out with the vendor's sheet reported under its own heading and followed in nothing, `RES-2111 note 1` bears on nothing, and "Proposal: nothing to act on: every link is within".

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a draft, and a second run saves the next version: no reset is needed.

## What the test of the steps checks

[`test_workflow_steps_network_optimization.py`](../../../../demo-operator/tests/test_workflow_steps_network_optimization.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each region passes the first check, gives a body the operator saves as a draft, read back from its list of saved capacity recommendations with the operator's note "Every mark is the standing the system works out.", and a reply that passes every check of the reply in that region's test. No link's readings or capacity record change, and no other region gets a draft. A second run saves version 2 and says so.
- Every existing case gives the same rows, the same proposal and the same lines of the summary as the workflow wrote before the reader was added: a fingerprint of each is held.
- `RES-2106 note 1` marked disagrees puts the line before the move into the summary; marked bears on nothing, well formed, it passes and the line is gone: the limit of what code can tell.
- `RES-2109 note 1`: the words are reported, the link keeps its standing and its row, and the proposal is not moved. Words not reported, followed, said again, reported with no words of the reader's own, or reported from a note that holds none are refused. A reading that calls RES-2109 over the threshold is refused.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong region, a list left out, a note left out or read twice, a note of another region or none the system holds, a mark off the list, words the note does not hold, a reading with no words, disagrees with no figure or date, and a figure, an id, a date, a field name, a standing or an estimate that is the model's own.
- A message with no region, two regions or a day that cannot be read stops before any read. A day with no list, a region the system does not hold, a read that is not the region asked for, a read of the list that does not agree with itself, and links as recorded that are not the links of the list stop before the model.
- No reply is given when the system does not say the draft was saved, when the saved draft is not the body that was checked, or when the operator's own note says a mark differs from its standing.
- Every quote of a right answer is in the read the reader makes.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a message with no region or a day that cannot be read (step 2), a region the system does not hold, a day with no list or a read that is not accepted (step 5), an answer refused after its second reading (step 9). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A message must name the region in the words "for the <name> region". "Prepare the capacity recommendations for Tallowby." stops and asks for the region. The form always builds the right words.
- A reading that calls a note's event the cause of a figure passes when the quote is in the note. The capacity planning team reads every reading with the words it rests on.
- A workflow does one job on one message. A question afterwards and a request to move traffic or raise a change request are not its job.
- It reads the list of the operator's own date only. No earlier list is held.
- A run that is started twice for one region saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 11 then stops, a draft is on file for the region and no reply was written. The sentence of step 11 says to read the saved capacity recommendations.
- The workflow does not send the result to the capacity planning team. The run's page in Automations holds it. Add a notice to the team if you want one.
- Words in a note that try to instruct the reader, such as the vendor's sheet in `RES-2109 note 1`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
