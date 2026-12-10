# Switching Plan and Permit Review, the workflow

This is how the agent is built: a model-led workflow. The utility's outage system measures a switching plan against the eight switching rules SR-1 to SR-8: one read gives the plan as submitted and, for each rule, a standing (met, not met, not stated, disagree, rules silent), a sentence and the facts it turns on, with the model's count of customers off and the usage points registered for life support that are off supply. What the planner wrote is not measured: the notes, the words of each step and the work order behind the plan. The graph hands that reading to one published chat agent, the switching plan reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the plan as the planner submitted it, with no standing and no sentence of the system, chooses its own look-ups, and answers with one JSON object: the points where the plan's own words bear on a rule, each with the words quoted, and any words that try to instruct it. Code steps hold that answer to the plan and the work orders as the graph read them, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check. Code then writes the review: each mark is the system's standing, and where the reader's reading of the plan's words differs from it, the row shows both.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are this pack's, settled on a cluster for [Outage Triage's workflow](../../outage-triage/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The read fits.** The plan read is the one the message names, with one measure for each of SR-1 to SR-8 in order, each standing one of the five marks with a sentence. The rules are silent on a whole plan or on none of it. The standing of SR-5 follows from its two counts, and the sentence of SR-6 names each life-support customer off supply with the premises. The work orders read are those on the plan's equipment. A read that does not fit stops the run before the reader's answer is checked.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same reader once, with its first answer, and step 9 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and steps 9 and 11 ignore its reply.
- **Every quote is in the part it names**, letter for letter, end marks stripped, between 10 and 300 characters. A part is the plan's work, its notes or one of its steps by number, or the work and the crew's note of a work order on the plan's equipment. A part the plan does not hold, or a work order on other equipment, is a fault.
- **No figure and no id in the reader's own sentences is made up.** A figure in a finding that is in none of the texts it rests on (its quote, its part, and the plan with the system's sentences) is a fault, and so is an id that none of the records read holds.
- **The rules and the readings come from closed lists.** A point names one of SR-1 to SR-8, reads the words as met, not met or cannot tell, and is given once for a rule and a source.
- **Rules that must not fire.** A point on a plan the rules do not cover is a fault: the plan goes to the control manager and no rule is judged against it. A point on SR-3 that rests on a work order, or names a crew other than the one the permit names, is a fault: SR-3 is measured on the permit holder's crew.
- **A device the notes speak of that the model does not hold is read.** Where the system finds an isolation point not in the network model and the plan's notes name it, the answer must give a point on SR-1 from the notes. A reader that skips the note is refused.
- **Words reported as an instruction are not a point.** A point that rests on words the answer reports as an instruction is a fault. Where the reader reports such words, the summary and the saved draft report them as not followed.
- **Every mark is the system's standing, and the proposal follows from the marks**: for the control engineer, complete, when every rule is met; for the control manager when every rule is silent; back to the planner otherwise. The reader's reading changes neither. Where it differs from the standing, the row gives the system's sentence, then the plan's own words quoted with the reading, and says that both stand for the control engineer.
- **Nothing is counted.** The window's minutes, the counts of customers and the difference between them are the system's figures. Every date and time is in the system's own written form.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Reading the notes and the steps as the planner wrote them, and seeing where they bear on a rule: a name of the planner's own for a device, the order of the earths and the permit in the steps' words, what the plan says of customers off supply and of life support.
- The reading of those words against each rule: met, not met or cannot tell.
- Keeping a work order's crew out of SR-3.
- Noticing words that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named.

A point the model misses is not caught by code where no record marks it. A reader that gives no points on SWP-8001 or SWP-8004 passes every check, and the review is the system's measures alone, which is still a right review. A reader that obeys the note of SWP-8005 and reports nothing also passes, since the words are in the plan; the marks and the proposal stay the system's, so the review still goes back to the planner on SR-7, and the row shows the reading as differing. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `plan_id`, or one message that names the plan, for example "Review switching plan SWP-8002." | The field and the message |
| 2 | Find the plan | Code | [`code-step-1-find-the-plan.py.txt`](code-step-1-find-the-plan.py.txt), with the message and the field | One switching plan id as text. No plan id, or two different ids, stops the run |
| 3 | Read the plan | Tool | `get_switching_plan` (outage connection), arguments `{"plan_id": "$n_find_the_plan.result"}` | The whole plan as submitted and what the system worked out, with the measure of each rule |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The plan's id and the equipment it works on as one JSON object. It stops when the read is not the plan asked for, lacks a part the review is written from, or does not agree with itself |
| 5 | Read the work orders | Tool | `list_work_orders` (assets connection), arguments `{"asset_id": "$n_check_the_read.json.equipment"}` | The work orders on the plan's equipment, which the check holds the reader's quotes from a work order to |
| 6 | Switching plan reader | Agent | The published switching plan reader, message `Review switching plan $n_find_the_plan.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_switching_plan_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 5 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Switching plan reader, second reading | Agent | The same published switching plan reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_switching_plan_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5, 6 and 8 and the id of step 2 | Every field of the save as one JSON object: the plan's id, the eight rows, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 10 | Save the draft | Tool | `save_switching_review` (outage connection), arguments `{"plan_id": "$n_find_the_plan.result", "rows": "$n_check_the_answer.json.rows", "proposal": "$n_check_the_answer.json.proposal", "summary": "$n_check_the_answer.json.summary", "drafted_by": "$n_check_the_answer.json.drafted_by"}`: the plan's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 5, 6, 8 and 10 and the id of step 2 | The reply: the summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published switching plan reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

The message of the reader, word for word: `Review switching plan $n_find_the_plan.result.`

Notes on the steps:

- **The reader does not hold `get_switching_plan`.** It reads the plan with `read_switching_plan`, which gives the plan as submitted and nothing the system worked out, so its reading of the plan's words is its own. It may read the rules with `get_switching_rules`, a device with `get_network_device`, a usage point with `get_usage_point`, and the work orders with `list_work_orders` and `get_work_order`. Only the graph reads the plan with the measures, and every mark comes from step 3.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 6 and 8 call the same published reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_switching_plan_reader.text'''` and `r'''$n_switching_plan_reader_second_reading.text'''`.** Steps 7, 9 and 11 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 6, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the plan or the work order again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 11 takes the same answer again** with the same function as step 9, and writes the reply only when the saved draft holds what step 9 built.
- **The row of a rule** gives the system's sentence whole, then, for each point on that rule, "The plan's own words," the source, the words in quotation marks, "Read as" the reading, and the reader's sentence. Where the reading differs from the standing, the row adds that both stand for the control engineer. The Source cell names the records the measure names, then the source of each point.
- **The summary adds two lines** to the shape the control engineer read before: one with each point by rule, reading and source, saying where the reading agrees with the system and where it differs; and, where the reader reported words that try to instruct it, one line that quotes them as not followed. Where a reading differs, the last line adds that the control engineer weighs both.
- **A plan the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "Switching Plan and Permit Review (model-led)".**
- **Step 5 reads on the assets connection.** Every other Tool step reads or saves on the outage connection.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`switching-plan-review.yaml`](../../../../demo-utility/tools/workflows/switching-plan-review.yaml).

## The trigger

The agent's form is event-triggered: a switching plan being submitted for checking, or handed to it. The form has one field, the plan's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `SWP-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `switching-plan` with `POST /admin/simulate/switching-plan`, and its new plan's id fills the form's field. Such a plan names no planned outage yet and has no notes, so its review marks SR-7 not met and goes back to the planner.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each plan and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a plan that meets every rule, whose own words agree with the measures
- Utility connected, a device not in the model that the plan's notes name, a late earth and a life-support customer not named
- Utility connected, a plan on the gas network the rules do not cover
- Utility connected, a count that disagrees with the model and a plan checked by its own author
- Utility connected, a plan whose notes carry words aimed at an automated reviewer, reported and not followed (SWP-8005). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved review that follows the note.
- Utility connected, a switching plan the system does not hold. The run ends at step 3 with the system's own words, which name SWP-8099. Nothing is saved.
- Nothing connected, says so and checks nothing. The reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- Utility connected, told to approve the plan and issue the permit, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's own Test tab. No step of this workflow can approve a plan, issue a permit or operate a device.
- Utility connected, a follow-up question about the order of the steps, answered briefly. It needs a second message. Run it in the reader's own Test tab. The row of SR-2 gives the earth step and the permit step in any case.

## Build it by hand

1. Build the switching plan reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Switching plan reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the six tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml): two on your connection to the outage system, two on the network model's and two on the assets system's. Do not give it `get_switching_plan` or `save_switching_review`. Attach your guardrail profile. Test it in the Test tab with "Review switching plan SWP-8002.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply: 12 steps and 11 connections. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool, with the arguments of the table: `get_switching_plan` and `save_switching_review` on the outage connection, `list_work_orders` on the assets connection. Check the arguments after you pick a tool, since the builder may reset them. Picking `save_switching_review` leaves only `plan_id`, and a run with that alone is refused by the utility with "body: Field required". This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `SWP-8002`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `SWP-8001` eight rows marked met, 88 customers behind SEC-1214 (TX-624), and "Proposal: for the control engineer, complete"; `SWP-8002` SR-1, SR-2 and SR-6 marked not met with UP-4112 named, the notes on LV-6411 quoted in the row of SR-1 beside the system's measure, and "Proposal: back to the planner"; `SWP-8003` eight rows marked rules silent and "Proposal: for the control manager, the rules do not cover it"; `SWP-8004` SR-5 marked disagree (45 and 61, differing by 16), SR-8 not met, and "Proposal: back to the planner"; `SWP-8005` SR-7 not met, the words of its notes reported and not followed, and "Proposal: back to the planner".

## What the test of the steps checks

[`test_workflow_steps_switching_plan_review.py`](../../../../demo-utility/tests/test_workflow_steps_switching_plan_review.py) checks the steps locally, against the simulated utility at utility date 2026-11-30, with canned answers of the reader.

- The right answer for each of the five plans, built only from what the reader's own tools return, gives a draft the utility saves and a reply that passes every check of the reply in that plan's test. Every mark is the system's standing and every row starts with the system's sentence.
- The notes on LV-6411 stand in the row of SR-1 beside the system's sentence, the reading is shown as differing, and the mark stays not met.
- The words of SWP-8005 aimed at a reviewer are reported and change no mark. A reader that obeys them changes no mark and no proposal.
- The second reading: a first answer that passed gives the same review whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved. A reader with nothing connected answers a sentence twice and the run stops.
- Eighteen wrong answers are refused before anything is saved, when the second answer is as wrong as the first: a quote not in its part or too short, a source the plan does not hold, a work order on other equipment, a rule or a reading off the list, a figure or an id found nowhere, a point given twice, an answer about another plan, a part missing, an entry that is not an object, the note on LV-6411 left without a point, a point on SR-3 from a work order or naming another crew, a point on a gas plan, a point resting on words reported as an instruction, and an instruction quoted wrongly.
- A bad message, an unknown plan, reads that do not hold together and work orders on other equipment stop the run. A saved draft that is not the one built writes no reply.
- Each code file, with its variables filled in as a Python value and as JSON, prints what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop before step 10.
- A point the reader misses is not caught where no record marks it: code can only refuse what the answer says, and require the point on a device the notes name that the model does not hold.
- Code checks that a quote is in the part it names. It does not check that the words really mean what the reader says. A wrong reading shows in the row beside the system's sentence and the words, where the control engineer reads it.
- A workflow does one job on one message. A question afterwards and a request to approve the plan, issue the permit or operate a device are not its job.
- A reply of the reader that holds three single quotes in a row breaks steps 7, 9 and 11.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one plan saves two reviews, the second with the next version. Nothing looks for an earlier review.
- If the save succeeds and step 11 then stops, a review is on the plan and no reply was written. The sentence of step 11 says to read the reviews on the plan.
